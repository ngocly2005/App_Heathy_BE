"""Bounded per-process demo limits. Run a single worker; not a distributed quota."""
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request

from app.core.config import get_settings
from app.dependencies import CurrentUser


class WindowLimiter:
    def __init__(self, max_keys: int = 4096):
        self.max_keys = max_keys
        self.entries: dict[str, tuple[float, int]] = {}
        self.lock = Lock()

    def allow(self, key: str, limit: int, now: float | None = None) -> bool:
        now = monotonic() if now is None else now
        with self.lock:
            expires, count = self.entries.get(key, (now + 60, 0))
            if expires <= now:
                expires, count = now + 60, 0
            if key not in self.entries and len(self.entries) >= self.max_keys:
                self.entries = {k: v for k, v in self.entries.items() if v[0] > now}
                if len(self.entries) >= self.max_keys:
                    return False
            if count >= limit:
                return False
            self.entries[key] = (expires, count + 1)
            return True


auth_limiter = WindowLimiter()
ai_limiter = WindowLimiter()


def reject():
    raise HTTPException(429, "Too many requests; try again in one minute", headers={"Retry-After": "60"})


def limit_auth(request: Request):
    settings = get_settings()
    guarded = {"login", "register", "google", "forgot", "reset"}
    if (settings.environment in {"production", "staging"} and request.method == "POST"
            and request.url.path.rsplit("/", 1)[-1] in guarded):
        host = request.client.host if request.client else "unknown"
        if not auth_limiter.allow(host, settings.auth_requests_per_minute):
            reject()


def limit_ai(current_user: CurrentUser, request: Request):
    settings = get_settings()
    if (settings.environment in {"production", "staging"} and request.method == "POST"
            and request.url.path.endswith(("/chat", "/photo/analyze"))):
        if not ai_limiter.allow(str(current_user.id), settings.ai_requests_per_minute):
            reject()
