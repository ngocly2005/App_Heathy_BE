"""One Alembic URL path, preserving percent-encoded credentials through ConfigParser."""
from alembic.config import Config

from app.core.config import normalize_database_url


def set_alembic_database_url(config: Config, value: str) -> None:
    config.set_main_option("sqlalchemy.url", normalize_database_url(value).replace("%", "%%"))
