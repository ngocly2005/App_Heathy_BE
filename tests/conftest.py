"""Force test configuration before collection; never inherit a developer's DB/provider keys."""
import os

os.environ.update(DATABASE_URL="sqlite://", ENVIRONMENT="test",
                  SECRET_KEY="isolated-test-secret-not-for-deployment-20261105",
                  MAIL_PROVIDER="smtp", FOOD_MEDIA_DIR="./media/food", CORS_ORIGINS="[]", MAINTENANCE_MODE="false",
                  API_CONCURRENCY_LIMIT="32")
for key in ("GROQ_API_KEY", "GEMINI_API_KEY", "RESEND_API_KEY", "SMTP_PASSWORD", "SMTP_HOST",
            "SMTP_USERNAME", "SMTP_FROM_EMAIL", "MAIL_FROM_EMAIL", "GOOGLE_WEB_CLIENT_ID",
            "RAILWAY_PROJECT_ID", "RAILWAY_VOLUME_MOUNT_PATH"):
    os.environ[key] = ""
