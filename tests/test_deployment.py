from unittest.mock import Mock

import httpx
import pytest
from alembic.config import Config
from pydantic import ValidationError
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from app.core.config import Settings, normalize_database_url
from app.core.database_url import set_alembic_database_url
from app.core.limits import WindowLimiter
from app.core.mail import reset_mail_configured, send_password_reset_mail
from app.deploy import container_port, prepare_media_directory
from test_integration import api, body


@pytest.mark.parametrize("scheme", ["postgres://", "postgresql://", "postgresql+psycopg://"])
def test_railway_url_preserves_encoded_credentials_and_ssl_for_runtime_and_alembic(scheme):
    source = scheme + "demo:p%40ss%25%2F%3Aword@db.railway.internal:5432/health?sslmode=require"
    settings = Settings(_env_file=None, database_url=source)
    assert settings.database_url == normalize_database_url(source)
    url = make_url(settings.database_url)
    assert url.drivername == "postgresql+psycopg"
    assert url.password == "p@ss%/:word" and url.query["sslmode"] == "require"
    config = Config()
    set_alembic_database_url(config, source)
    assert config.get_main_option("sqlalchemy.url") == settings.database_url
    assert make_url(config.get_section(config.config_ini_section)["sqlalchemy.url"]) == url


def production(tmp_path, **changes):
    return Settings(_env_file=None, **{
        "environment": "production", "secret_key": "test-only-secret-" + "z" * 40,
        "database_url": "postgres://demo:synthetic@db.railway.internal/demo",
        "food_media_dir": str(tmp_path), "cors_origins": ["https://admin.up.railway.app"],
        **changes})


@pytest.mark.parametrize("changes", [
    {"secret_key": "development-only-secret-change-before-deployment"}, {"secret_key": "short"},
    {"database_url": "sqlite://"}, {"food_media_dir": "./ephemeral"},
    {"cors_origins": ["*"]}, {"cors_origins": ["http://admin.example.com"]},
    {"cors_origins": ["https://admin.example.com/api"]},
    {"cors_origins": ["https://admin.example.com/"]},
])
def test_production_rejects_unsafe_configuration(tmp_path, changes):
    with pytest.raises(ValidationError):
        production(tmp_path, **changes)


def test_production_accepts_api_only_and_hides_secret_representations(tmp_path):
    settings = production(tmp_path, cors_origins=[])
    assert "synthetic" not in repr(settings) and settings.secret_key not in repr(settings)
    assert Settings(_env_file=None, environment="development", secret_key="local").secret_key == "local"


def test_media_probe_writes_and_cleans_up(tmp_path):
    root = tmp_path / "mounted" / "food"
    prepare_media_directory(str(root))
    assert root.is_dir() and list(root.iterdir()) == []
    blocked = tmp_path / "a-file"
    blocked.write_text("not a directory")
    with pytest.raises(RuntimeError, match="not writable"):
        prepare_media_directory(str(blocked))


def test_railway_startup_refuses_missing_or_unrelated_media_volume(monkeypatch, tmp_path):
    monkeypatch.setenv("RAILWAY_PROJECT_ID", "synthetic-project")
    monkeypatch.delenv("RAILWAY_VOLUME_MOUNT_PATH", raising=False)
    with pytest.raises(RuntimeError, match="persistent volume"):
        prepare_media_directory(str(tmp_path / "ephemeral"))
    monkeypatch.setenv("RAILWAY_VOLUME_MOUNT_PATH", str(tmp_path / "mounted"))
    with pytest.raises(RuntimeError, match="persistent volume"):
        prepare_media_directory(str(tmp_path / "other"))
    prepare_media_directory(str(tmp_path / "mounted" / "food"))
    assert list((tmp_path / "mounted" / "food").iterdir()) == []


@pytest.mark.parametrize("value", ["0", "65536", "not-a-port", ""])
def test_bad_port_fails_before_server_start(value):
    with pytest.raises(RuntimeError):
        container_port(value)


@pytest.mark.parametrize("concurrency", [32, 64])
def test_startup_uses_injected_port_without_starting_server(monkeypatch, tmp_path, concurrency):
    from app import deploy
    import uvicorn
    monkeypatch.setenv("PORT", "9123")
    monkeypatch.setenv("API_CONCURRENCY_LIMIT", str(concurrency))
    monkeypatch.setattr(deploy, "get_settings", lambda: Settings(_env_file=None, food_media_dir=str(tmp_path)))
    run = Mock()
    monkeypatch.setattr(uvicorn, "run", run)
    deploy.main()
    assert run.call_args.args == ("app.main:app",)
    assert run.call_args.kwargs["port"] == 9123
    assert run.call_args.kwargs["workers"] == 1 and run.call_args.kwargs["host"] == "0.0.0.0"
    assert run.call_args.kwargs["limit_concurrency"] == concurrency


@pytest.mark.parametrize("value", ["0", "-1", "129", "unlimited"])
def test_invalid_concurrency_cannot_remove_the_resource_guard(monkeypatch, value):
    monkeypatch.setenv("API_CONCURRENCY_LIMIT", value)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_ready_queries_isolated_db_and_sanitizes_outage(api):
    from app.core.database import get_db
    from app.main import app
    assert body(api.get("/ready")) == {"status": "ok"}
    failed = Mock()
    failed.execute.side_effect = OperationalError("secret connection URL", {}, Exception("private DB error"))
    app.dependency_overrides[get_db] = lambda: failed
    response = api.get("/ready")
    assert response.status_code == 503 and response.json() == {"detail": "Database unavailable"}
    assert "secret" not in response.text
    assert body(api.get("/health"))["status"] == "ok"


def test_bounded_limiter_limits_users_independently_and_expires():
    limiter = WindowLimiter(max_keys=2)
    assert limiter.allow("user1", 1, now=0)
    assert not limiter.allow("user1", 1, now=1)
    assert limiter.allow("user2", 1, now=1)
    assert not limiter.allow("new-user", 1, now=2)
    assert limiter.allow("new-user", 1, now=62)
    assert len(limiter.entries) <= 2


def test_production_auth_limits_leave_reads_and_logout_available(api, monkeypatch):
    import app.core.limits as limits
    settings = limits.get_settings().model_copy(update={"environment": "production", "auth_requests_per_minute": 1})
    monkeypatch.setattr(limits, "get_settings", lambda: settings)
    monkeypatch.setattr(limits, "auth_limiter", WindowLimiter())
    payload = {"email": "missing@example.com", "password": "wrong password"}
    assert api.post("/api/v1/auth/login", json=payload).status_code == 401
    response = api.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 429 and response.headers["retry-after"] == "60"
    assert api.get("/api/v1/auth/me").status_code == 200
    assert api.post("/api/v1/auth/logout", json={"refresh_token": "bad"}).status_code != 429


def test_maintenance_blocks_api_but_keeps_readiness_for_volume_backup(api, monkeypatch):
    import app.main as main
    settings = main.get_settings().model_copy(update={"maintenance_mode": True})
    monkeypatch.setattr(main, "get_settings", lambda: settings)
    for response in (api.get("/api/v1/profile"), api.post("/api/v1/water-logs", json={"amount_ml": 200})):
        assert response.status_code == 503 and response.headers["retry-after"] == "60"
    assert api.get("/ready").status_code == 200 and api.get("/health").status_code == 200


def test_ai_limit_is_per_user_and_leaves_history_available(api, monkeypatch):
    import app.core.limits as limits
    settings = limits.get_settings().model_copy(update={"environment": "production", "ai_requests_per_minute": 1})
    monkeypatch.setattr(limits, "get_settings", lambda: settings)
    monkeypatch.setattr(limits, "ai_limiter", WindowLimiter())
    payload = {"question": "Gợi ý bữa tối", "date": "2026-12-02"}
    # No profile: handler rejects before any provider call, but the expensive-route quota is consumed.
    assert api.post("/api/v1/ai/chat", json=payload).status_code == 409
    assert api.post("/api/v1/ai/chat", json=payload).status_code == 429
    assert api.post("/api/v1/ai/chat", headers=api.user_headers(2), json=payload).status_code == 409
    assert api.get("/api/v1/ai/chat/history").status_code == 200


def resend_settings(**changes):
    return Settings(_env_file=None, mail_provider="resend", mail_from_email="demo@example.com",
                    resend_api_key="synthetic-provider-key", **changes)


def test_resend_configuration_does_not_require_smtp():
    assert reset_mail_configured(resend_settings())
    assert not reset_mail_configured(Settings(_env_file=None, mail_provider="resend"))


def test_resend_delivers_code_over_https_without_smtp(monkeypatch):
    import app.core.mail as mail
    client = Mock()
    client.post.return_value = httpx.Response(200, json={"id": "mock-message"})
    factory = Mock()
    factory.return_value.__enter__ = Mock(return_value=client)
    factory.return_value.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(mail.httpx, "Client", factory)
    monkeypatch.setattr(mail.smtplib, "SMTP", Mock(side_effect=AssertionError("SMTP must not run")))
    send_password_reset_mail("student@example.com", "00123456", resend_settings())
    assert client.post.call_count == 1
    assert client.post.call_args.args[0] == "https://api.resend.com/emails"
    payload = client.post.call_args.kwargs["json"]
    assert payload["to"] == ["student@example.com"]
    assert "00123456" in payload["text"] and "15" in payload["text"]
    assert factory.call_args.kwargs == {"timeout": 10.0, "follow_redirects": False, "trust_env": False}


@pytest.mark.parametrize("status", [302, 403, 429, 503])
def test_resend_rejection_does_not_expose_provider_body(monkeypatch, status):
    import app.core.mail as mail
    response = httpx.Response(status, text="synthetic-provider-key 00123456 student@example.com")
    client = Mock(post=Mock(return_value=response))
    factory = Mock()
    factory.return_value.__enter__ = Mock(return_value=client)
    factory.return_value.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(mail.httpx, "Client", factory)
    with pytest.raises(RuntimeError) as error:
        send_password_reset_mail("student@example.com", "00123456", resend_settings())
    assert "00123456" not in str(error.value) and "student@" not in str(error.value)
    assert error.value.status_code == status


def test_resend_timeout_is_sanitized_and_not_retried(monkeypatch):
    import app.core.mail as mail
    client = Mock(post=Mock(side_effect=httpx.ReadTimeout("synthetic-provider-key 00123456")))
    factory = Mock()
    factory.return_value.__enter__ = Mock(return_value=client)
    factory.return_value.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(mail.httpx, "Client", factory)
    with pytest.raises(mail.MailDeliveryError) as error:
        send_password_reset_mail("student@example.com", "00123456", resend_settings())
    assert "00123456" not in str(error.value) and client.post.call_count == 1


def test_smtp_local_transport_still_uses_starttls_and_hidden_credentials(monkeypatch):
    import app.core.mail as mail
    factory = Mock()
    smtp = Mock()
    factory.return_value.__enter__ = Mock(return_value=smtp)
    factory.return_value.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(mail.smtplib, "SMTP", factory)
    settings = Settings(_env_file=None, smtp_host="smtp.example.com", smtp_from_email="demo@example.com",
                        smtp_username="demo-user", smtp_password="synthetic-smtp-password")
    send_password_reset_mail("student@example.com", "00123456", settings)
    assert factory.call_args.args == ("smtp.example.com", 587)
    smtp.starttls.assert_called_once()
    smtp.login.assert_called_once_with("demo-user", "synthetic-smtp-password")
    assert "00123456" in smtp.send_message.call_args.args[0].get_content()
