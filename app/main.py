from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse

from app.auth import router as auth_router
from app.core.config import get_settings
from app.core.limits import limit_ai, limit_auth
from app.dependencies import DbSession
from app.profile import router as profile_router
from app.tracking import router as tracking_router
from app.weight import router as weight_router
from app.diary import router as diary_router
from app.saved_meals import router as saved_meals_router
from app.ai import router as ai_router
from app.settings import router as settings_router
from app.log_updates import router as log_updates_router
from app.admin import router as admin_router
from app.custom_foods import router as custom_foods_router
from app.food_media import router as food_media_router
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Backend",
)


@app.middleware("http")
async def maintenance(request, call_next):
    if get_settings().maintenance_mode and request.url.path not in {"/health", "/ready"}:
        return JSONResponse(status_code=503, content={"detail": "Demo maintenance; try again later"},
                            headers={"Retry-After": "60"})
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    if request.url.path.startswith(settings.api_v1_prefix + "/auth/"):
        # Default validation echoes rejected input; never echo credentials.
        return JSONResponse(status_code=422, content={"detail": [
            {"type": item["type"], "loc": list(item["loc"]), "msg": item["msg"]}
            for item in exc.errors()]})
    return await request_validation_exception_handler(request, exc)


app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])
app.include_router(auth_router, prefix=settings.api_v1_prefix, dependencies=[Depends(limit_auth)])
app.include_router(profile_router, prefix=settings.api_v1_prefix)
app.include_router(tracking_router, prefix=settings.api_v1_prefix)
app.include_router(weight_router, prefix=settings.api_v1_prefix)
app.include_router(diary_router, prefix=settings.api_v1_prefix)
app.include_router(saved_meals_router, prefix=settings.api_v1_prefix)
app.include_router(ai_router, prefix=settings.api_v1_prefix, dependencies=[Depends(limit_ai)])
app.include_router(settings_router, prefix=settings.api_v1_prefix)
app.include_router(log_updates_router, prefix=settings.api_v1_prefix)
app.include_router(admin_router, prefix=settings.api_v1_prefix)
app.include_router(custom_foods_router, prefix=settings.api_v1_prefix)
app.include_router(food_media_router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "app_name": settings.app_name,
        "environment": settings.environment,
    }


@app.get("/ready", tags=["system"])
def readiness(db: DbSession) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable") from None
    return {"status": "ok"}
