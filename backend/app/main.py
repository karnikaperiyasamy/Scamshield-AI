"""FastAPI application entrypoint for ScamShield AI Module 01."""

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from app.api.routes import (
    analyzers,
    auth,
    ecosystem,
    extensions,
    intelligence,
    message_intelligence,
    safety,
    scam_journey,
    users,
)
from app.core.config import get_settings
from app.core.logging_utils import configure_logging
from app.utils.exceptions import AppError

settings = get_settings()
logger = configure_logging()


def create_app() -> FastAPI:
    """Application factory for ScamShield AI Module 01."""
    app = FastAPI(
        title="ScamShield AI — Module 01 API",
        description=(
            "AI Message & Communication Intelligence backend with Guest Mode, "
            "JWT + HttpOnly Refresh Session authentication, hybrid scam detection, "
            "and PostgreSQL persistence."
        ),
        version="1.0.0",
        docs_url="/docs" if settings.APP_ENV != "production" else None,
        redoc_url="/redoc" if settings.APP_ENV != "production" else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
            headers=exc.headers,
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(_request: Request, exc: SQLAlchemyError):
        logger.error("Database operation failed: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "A database service error occurred. Please try again shortly."},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError):
        safe_errors = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": err.get("msg", "Invalid input"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": "Validation failed", "errors": safe_errors},
        )

    @app.get("/health", tags=["Health"])
    async def health_check() -> dict[str, str]:
        return {
            "status": "ok",
            "service": "scamshield-ai-module-01",
            "environment": settings.APP_ENV,
        }

    app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
    app.include_router(users.router, prefix=settings.API_V1_PREFIX)
    app.include_router(message_intelligence.router, prefix=settings.API_V1_PREFIX)
    app.include_router(safety.before_you_act_router, prefix=settings.API_V1_PREFIX)
    app.include_router(safety.url_router, prefix=settings.API_V1_PREFIX)
    app.include_router(scam_journey.router, prefix=settings.API_V1_PREFIX)
    app.include_router(analyzers.qr_router, prefix=settings.API_V1_PREFIX)
    app.include_router(analyzers.screenshot_router, prefix=settings.API_V1_PREFIX)
    app.include_router(analyzers.job_router, prefix=settings.API_V1_PREFIX)
    app.include_router(analyzers.loan_router, prefix=settings.API_V1_PREFIX)
    app.include_router(analyzers.apk_router, prefix=settings.API_V1_PREFIX)
    app.include_router(analyzers.audio_router, prefix=settings.API_V1_PREFIX)
    app.include_router(analyzers.emergency_router, prefix=settings.API_V1_PREFIX)
    app.include_router(ecosystem.family_router, prefix=settings.API_V1_PREFIX)
    app.include_router(ecosystem.learn_router, prefix=settings.API_V1_PREFIX)
    app.include_router(ecosystem.health_router, prefix=settings.API_V1_PREFIX)
    app.include_router(ecosystem.community_router, prefix=settings.API_V1_PREFIX)
    app.include_router(ecosystem.notifications_router, prefix=settings.API_V1_PREFIX)
    app.include_router(ecosystem.admin_router, prefix=settings.API_V1_PREFIX)
    app.include_router(intelligence.intelligence_router, prefix=settings.API_V1_PREFIX)
    app.include_router(intelligence.system_router, prefix=settings.API_V1_PREFIX)
    app.include_router(intelligence.assistant_router, prefix=settings.API_V1_PREFIX)
    app.include_router(extensions.router, prefix=settings.API_V1_PREFIX)

    # Serve built React SPA from ../frontend/dist when present so running the backend alone serves the full app
    frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    index_html = frontend_dist / "index.html"
    assets_dir = frontend_dist / "assets"

    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    if index_html.is_file():
        @app.get("/", include_in_schema=False)
        async def serve_spa_root():
            return FileResponse(str(index_html))

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa_routes(full_path: str):
            if full_path.startswith("api/") or full_path == "api":
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API endpoint not found")
            candidate = (frontend_dist / full_path).resolve()
            if (
                full_path
                and candidate.is_file()
                and str(candidate).startswith(str(frontend_dist.resolve()))
            ):
                return FileResponse(str(candidate))
            return FileResponse(str(index_html))

    return app


app = create_app()
