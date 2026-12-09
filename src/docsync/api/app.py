"""FastAPI application entry point."""

from collections.abc import Sequence

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from docsync.config.settings import ApplicationSettings, load_settings


def create_app(
    *,
    settings: ApplicationSettings | None = None,
    required_environment_names: Sequence[str] = (),
) -> FastAPI:
    """Create the application after validating configuration."""

    app_settings = settings or load_settings(
        required_environment_names=required_environment_names
    )
    application = FastAPI(
        title="Automated Documentation Sync",
        version="0.1.0",
    )
    application.state.settings = app_settings

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/ready")
    def ready() -> dict[str, str]:
        if application.state.settings is None:
            return JSONResponse(
                status_code=503,
                content={
                    "error": {
                        "code": "not_ready",
                        "message": "Application configuration is not ready.",
                        "details": {},
                    }
                },
            )
        return {
            "status": "ready",
            "environment": application.state.settings.environment,
        }

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        _request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        code = "http_error"
        if exc.status_code == 404:
            code = "not_found"
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": code,
                    "message": str(exc.detail),
                    "details": {},
                }
            },
        )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        del exc
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "invalid_request",
                    "message": "The request is invalid.",
                    "details": {},
                }
            },
        )

    return application


app = create_app()
