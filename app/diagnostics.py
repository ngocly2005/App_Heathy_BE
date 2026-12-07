"""Read-only deployment report. Run inside the API container, not the DB container.

No secrets, tokens, reset codes, questions or personal records are printed.
--probe-ai explicitly makes two synthetic provider calls; it never writes app data.
"""

import argparse
import io
import json
import os
from pathlib import Path

from PIL import Image
from sqlalchemy import inspect, text

from app.core.ai_errors import AIProviderError, stored_ai_error
from app.core.config import get_settings
from app.core.mail import reset_mail_configured

COUNT_TABLES = ("users", "foods", "user_foods", "food_logs", "activity_types",
                "activity_logs", "ai_interactions", "password_reset_codes")


def deployment_report(settings=None, db_engine=None) -> dict:
    settings = settings or get_settings()
    if db_engine is None:
        from app.core.database import engine
        db_engine = engine
    url = db_engine.url
    media = Path(settings.food_media_dir)
    report = {
        "service": os.getenv("RAILWAY_SERVICE_NAME"),
        "commit": os.getenv("RAILWAY_GIT_COMMIT_SHA"),
        "environment": settings.environment,
        "maintenance_mode": settings.maintenance_mode,
        "api_concurrency_limit": settings.api_concurrency_limit,
        "google_web_client_id": settings.google_web_client_id or None,  # public OAuth ID
        "ai": {"provider": "groq", "key_present": bool(settings.groq_api_key and
                   settings.groq_api_key.get_secret_value().strip()),
               "chat_model": settings.groq_model,
               "vision_model": settings.groq_vision_model or settings.groq_model},
        "mail": {"provider": settings.mail_provider, "configured": reset_mail_configured(settings),
                 "smtp_on_railway": bool(os.getenv("RAILWAY_PROJECT_ID") and settings.mail_provider == "smtp")},
        "media": {"path": str(media), "directory_exists": media.is_dir(),
                  "writable": media.is_dir() and os.access(media, os.W_OK)},
        "database": {"configured_host": url.host, "configured_database": url.database},
    }
    try:
        with db_engine.connect() as connection:
            if connection.dialect.name == "postgresql":
                connection.execute(text("SET TRANSACTION READ ONLY"))
                report["database"]["current_database"] = connection.scalar(text("SELECT current_database()"))
                report["database"]["current_schema"] = connection.scalar(text("SELECT current_schema()"))
            tables = set(inspect(connection).get_table_names())
            report["database"]["counts"] = {
                table: connection.scalar(text(f'SELECT COUNT(*) FROM "{table}"')) if table in tables else None
                for table in COUNT_TABLES  # fixed identifiers, never CLI/user input
            }
            report["database"]["missing_tables"] = sorted(set(COUNT_TABLES) - tables)
            report["database"]["migration"] = list(connection.scalars(text(
                "SELECT version_num FROM alembic_version"))) if "alembic_version" in tables else None
            if "ai_interactions" in tables:
                rows = connection.execute(text(
                    "SELECT id, kind, error_code, response FROM ai_interactions "
                    "WHERE status = 'error' ORDER BY id DESC LIMIT 5")).mappings()
                report["recent_ai_errors"] = [{"id": row["id"], "kind": row["kind"],
                    "http_status": row["error_code"], "message": stored_ai_error(
                        row["response"] if isinstance(row["response"], dict) else None)} for row in rows]
            report["database"]["connected"] = True
    except Exception as error:
        # DB exceptions can embed connection credentials and SQL parameter values.
        report["database"].update(connected=False, error_type=type(error).__name__)
    return report


def probe_ai() -> dict:
    from app.core.groq_client import ask_groq
    from app.schemas import MealChatResponse, PhotoAnalysisResponse

    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), "white").save(buffer, format="JPEG")
    probes = {
        "chat": dict(system_instruction="Trả lời ngắn bằng tiếng Việt, đúng JSON schema.",
                     prompt="Kiểm tra kết nối hệ thống; answer là 'Kết nối thành công', suggestions rỗng, disclaimer là 'Kiểm tra'.",
                     response_schema=MealChatResponse),
        "photo": dict(system_instruction="Kiểm tra ảnh trắng; trả items rỗng, notes và disclaimer bằng tiếng Việt, đúng JSON schema.",
                      prompt="Đây là ảnh trắng để kiểm tra kết nối, không có thực phẩm.",
                      response_schema=PhotoAnalysisResponse, image_data=buffer.getvalue(), image_mime_type="image/jpeg"),
    }
    result = {}
    for name, kwargs in probes.items():
        try:
            ask_groq(**kwargs)
            result[name] = {"ok": True}
        except AIProviderError as error:
            result[name] = {"ok": False, "kind": error.kind, "http_status": error.status_code, "message": error.detail}
        except Exception as error:
            result[name] = {"ok": False, "error_type": type(error).__name__}
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe-ai", action="store_true", help="Make two synthetic AI calls (uses provider quota; no DB writes)")
    args = parser.parse_args()
    try:
        report = deployment_report()
        if args.probe_ai:
            report["ai_probes"] = probe_ai()
    except Exception as error:
        report = {"configuration_error": type(error).__name__,
                  "message": "Cannot load server configuration; inspect variable names, never paste secret values."}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int("configuration_error" in report or not report.get("database", {}).get("connected") or
               bool(report.get("database", {}).get("missing_tables")) or
               any(not item["ok"] for item in report.get("ai_probes", {}).values()))


if __name__ == "__main__":
    raise SystemExit(main())
