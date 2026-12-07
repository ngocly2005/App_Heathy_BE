"""Container startup only. Importing this module never starts the API or touches DB."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.core.config import get_settings


def prepare_media_directory(directory: str) -> None:
    root = Path(directory).resolve()
    mount = os.environ.get("RAILWAY_VOLUME_MOUNT_PATH")
    if os.environ.get("RAILWAY_PROJECT_ID") and (not mount or not root.is_relative_to(Path(mount).resolve())):
        raise RuntimeError("Attach a Railway persistent volume containing FOOD_MEDIA_DIR before startup")
    try:
        root.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(prefix=".apphealth-write-check-", dir=root):
            pass
    except OSError:
        raise RuntimeError("FOOD_MEDIA_DIR is not writable; check Railway volume mount and UID") from None


def container_port(value: str) -> int:
    try:
        port = int(value)
        if not 1 <= port <= 65535:
            raise ValueError
        return port
    except ValueError:
        raise RuntimeError("PORT must be an integer between 1 and 65535") from None


def main():
    import uvicorn
    settings = get_settings()
    port = container_port(os.environ.get("PORT", "8000"))
    prepare_media_directory(settings.food_media_dir)
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, workers=1,
                limit_concurrency=settings.api_concurrency_limit,
                timeout_graceful_shutdown=40, proxy_headers=True,
                forwarded_allow_ips=os.environ.get("FORWARDED_ALLOW_IPS", "127.0.0.1"))


if __name__ == "__main__":
    main()
