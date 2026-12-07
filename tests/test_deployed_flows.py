"""Deployment regressions: real SDK wire, isolated DB, no external provider calls."""

import io
import json
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from PIL import Image
from pydantic import SecretStr
from sqlalchemy import event, select
from sqlalchemy.orm import Session

import app.core.groq_client as adapter
from app.core.ai_errors import AIProviderError
from app.core.config import Settings
from app.diagnostics import deployment_report
from app.models import ActivityLog, Food, User, UserFood
from app.schemas import MealChatResponse
from test_integration import PROFILE, TODAY, api, body


@pytest.fixture
def groq_wire(monkeypatch):
    real_client = adapter.Groq
    def install(handler):
        monkeypatch.setattr(adapter, "Groq", lambda **kwargs: real_client(**kwargs,
            http_client=httpx.Client(transport=httpx.MockTransport(handler))))
        monkeypatch.setattr(adapter, "get_settings", lambda: SimpleNamespace(
            groq_api_key=SecretStr("CANARY-provider-key"), groq_model="chat-model", groq_vision_model="vision-model"))
    return install


@pytest.mark.parametrize("upstream,kind,status", [
    (400, "request_rejected", 502), (401, "authentication", 503), (403, "authentication", 503),
    (404, "model_unavailable", 503), (413, "request_rejected", 502),
    (422, "request_rejected", 502), (429, "rate_limited", 503), (500, "provider_unavailable", 502),
])
def test_groq_failure_is_actionable_without_echoing_provider_body(groq_wire, caplog, upstream, kind, status):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(upstream, json={"error": {"message": "CANARY private request and key"}})
    groq_wire(handler)
    with pytest.raises(AIProviderError) as raised:
        adapter.ask_groq(system_instruction="Private context", prompt="Private question", response_schema=MealChatResponse)
    assert len(calls) == 1  # no automatic retry of AI POSTs
    assert raised.value.kind == kind and raised.value.status_code == status
    assert "CANARY" not in raised.value.detail + caplog.text
    assert "Private question" not in caplog.text and "Private context" not in caplog.text
    assert f"upstream_status_code={upstream}" in caplog.text


@pytest.mark.parametrize("failure,kind,status", [(httpx.ReadTimeout, "timeout", 504), (httpx.ConnectError, "connection", 502)])
def test_groq_transport_failure_is_not_a_bad_key(groq_wire, failure, kind, status):
    def handler(request):
        raise failure("CANARY network details", request=request)
    groq_wire(handler)
    with pytest.raises(AIProviderError) as raised:
        adapter.ask_groq(system_instruction="Test", prompt="Test", response_schema=MealChatResponse)
    assert (raised.value.kind, raised.value.status_code) == (kind, status)
    assert "CANARY" not in raised.value.detail


@pytest.mark.parametrize("content,finish,kind", [
    ("not JSON CANARY", "stop", "invalid_response"), ("{}", "stop", "invalid_response"),
    ("", "stop", "empty_response"), ("{", "length", "truncated_response"),
])
def test_unusable_model_output_has_safe_diagnostic(groq_wire, caplog, content, finish, kind):
    groq_wire(lambda request: httpx.Response(200, json={"id": "offline", "object": "chat.completion",
        "created": 1, "model": "chat-model", "choices": [{"index": 0, "finish_reason": finish,
        "message": {"role": "assistant", "content": content}}]}))
    with pytest.raises(AIProviderError) as raised:
        adapter.ask_groq(system_instruction="Test", prompt="Test", response_schema=MealChatResponse)
    assert raised.value.kind == kind and "CANARY" not in caplog.text + raised.value.detail


def test_ai_errors_survive_history_reconciliation_without_becoming_answers(api, monkeypatch):
    body(api.put("/api/v1/profile", json=PROFILE))
    def fail(**kwargs):
        raise AIProviderError("rate_limited")
    monkeypatch.setattr("app.ai.ask_groq", fail)
    response = api.post("/api/v1/ai/chat", json={"question": "Bữa tối", "date": TODAY})
    assert response.status_code == 503
    history = body(api.get("/api/v1/ai/chat/history"))
    assert history[0]["response"] is None
    assert history[0]["error_message"] == response.json()["detail"]
    assert body(api.get("/api/v1/ai/chat/history", headers=api.user_headers(2))) == []
    image = io.BytesIO()
    Image.new("RGB", (12, 12), "red").save(image, format="JPEG")
    marker = str(uuid4())
    response = api.post("/api/v1/ai/photo/analyze", params={"date": TODAY, "request_id": marker},
                        files={"image": ("offline.jpg", image.getvalue(), "image/jpeg")})
    assert response.status_code == 503
    latest = body(api.get("/api/v1/ai/photo/latest", params={"date": TODAY, "request_id": marker}))
    assert latest["analysis"] is None and latest["status"] == "error"
    assert latest["error_message"] == response.json()["detail"]


def test_registration_food_and_manual_activity_persist_across_db_sessions(api):
    tokens = body(api.post("/api/v1/auth/register", json={"email": "persist@example.com",
        "password": "a strong passphrase 123", "full_name": "Kiểm tra lưu dữ liệu"}), 201)
    headers = {"Authorization": "Bearer " + tokens["access_token"]}
    me = body(api.get("/api/v1/auth/me", headers=headers))
    body(api.put("/api/v1/profile", json=PROFILE, headers=headers))
    food = body(api.post("/api/v1/custom-foods", headers=headers, json={"name": "Món kiểm tra",
        "calories_per_100g": 100, "protein_per_100g": 8, "carb_per_100g": 10, "fat_per_100g": 3}), 201)
    activity = body(api.post("/api/v1/activity-logs", headers=headers, json={"manual_name": "Bài tập kiểm tra",
        "manual_met": 3, "duration_minutes": 20, "log_date": TODAY}), 201)
    # A new SQLAlchemy session reads committed rows, not an API response or in-memory UI state.
    with Session(api.test_engine) as db:
        assert db.get(User, me["id"]).email == "persist@example.com"
        assert db.get(UserFood, food["id"]).user_id == me["id"]
        row = db.get(ActivityLog, activity["id"])
        assert row.user_id == me["id"] and row.activity_name == "Bài tập kiểm tra"
        assert row.activity_type_id is None
        assert list(db.scalars(select(Food.name))) == ["Rice"]  # catalog is a different table
    assert body(api.get("/api/v1/custom-foods", headers=headers))[0]["id"] == food["id"]
    assert body(api.get("/api/v1/activity-logs", headers=headers))[0]["id"] == activity["id"]


def test_deployment_report_is_read_only_and_never_prints_secrets(api, tmp_path):
    settings = Settings(_env_file=None, database_url="sqlite://", environment="test",
                        secret_key="CANARY signing secret", groq_api_key=SecretStr("CANARY AI key"),
                        resend_api_key=SecretStr("CANARY mail key"), food_media_dir=str(tmp_path))
    statements = []
    def capture(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    event.listen(api.test_engine, "before_cursor_execute", capture)
    try:
        report = deployment_report(settings, api.test_engine)
    finally:
        event.remove(api.test_engine, "before_cursor_execute", capture)
    assert report["database"]["connected"] is True
    assert report["database"]["counts"]["users"] == 3
    assert report["database"]["counts"]["foods"] == 1
    assert report["ai"]["key_present"] is True
    assert "CANARY" not in json.dumps(report)
    assert not any(statement.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE", "CREATE", "DROP", "ALTER"))
                   for statement in statements)
