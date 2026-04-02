from __future__ import annotations

from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from mimetypes import guess_type
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from loguru import logger

from app.api.router import root_router
from app.auth.api_tokens import ApiTokenIssuerUnavailable, validate_api_token_issuer_config
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import setup_logging
from app.core.observability import increment
from app.db.session import get_sessionmaker


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()
    get_sessionmaker()
    if settings.allow_impersonate or settings.google_client_id:
        try:
            validate_api_token_issuer_config(settings)
        except ApiTokenIssuerUnavailable as exc:
            raise RuntimeError(
                f"API token issuer config is invalid for enabled auth flows. {exc}"
            ) from exc
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    expose_docs = settings.env in {"development", "test"}
    openapi_url = "/openapi.json" if expose_docs else None
    docs_url = "/docs" if expose_docs else None

    app = FastAPI(openapi_url=openapi_url, docs_url=docs_url, lifespan=lifespan)

    setup_logging()

    # Add security headers middleware
    if settings.enable_security_headers:
        from app.core.middleware import SecurityHeadersMiddleware

        app.add_middleware(SecurityHeadersMiddleware)

    def _correlation_id_from_request(request: Request) -> str:
        request_id = getattr(request.state, "correlation_id", None) or request.headers.get(
            "X-Correlation-Id"
        )
        if request_id is None or not request_id.strip():
            return str(uuid4())
        return request_id.strip()

    @app.middleware("http")
    async def request_observability_middleware(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        correlation_id = _correlation_id_from_request(request)
        request.state.correlation_id = correlation_id
        start = perf_counter()
        response = await call_next(request)
        duration_ms = (perf_counter() - start) * 1000
        response.headers["X-Correlation-Id"] = correlation_id

        tenant_id = request.headers.get("X-Tenant-Id")
        subject = getattr(getattr(request.state, "user", None), "email", None)
        path = request.url.path
        path_parts = path.split("/")
        domain = "public"
        if path.startswith("/api/v1/") and len(path_parts) > 3:
            domain = path_parts[3]
        operation = f"{request.method} {path}"

        logger.bind(
            tenant_id=tenant_id,
            subject=subject,
            domain=domain,
            operation=operation,
            correlation_id=correlation_id,
            status_code=response.status_code,
            latency_ms=round(duration_ms, 2),
        ).info("request.completed")
        increment("api_requests_total")
        if response.status_code >= 500:
            increment("api_errors_5xx_total")
        return response

    def _problem_response(
        *,
        status_code: int,
        title: str,
        detail: str,
        code: str,
        correlation_id: str,
        remediation_hint: str,
        errors: list[dict[str, object]] | None = None,
    ) -> JSONResponse:
        body: dict[str, object] = {
            "type": "about:blank",
            "title": title,
            "status": status_code,
            "detail": detail,
            "code": code,
            "correlation_id": correlation_id,
            "remediation_hint": remediation_hint,
        }
        if errors is not None:
            body["errors"] = errors
            # Keep compatibility for existing tests/clients while RFC7807 transition completes.
            body["detail"] = errors

        response = JSONResponse(status_code=status_code, content=body)
        response.headers["X-Correlation-Id"] = correlation_id
        return response

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return _problem_response(
            status_code=exc.status_code,
            title="Application Error",
            detail=exc.message,
            code=exc.code,
            correlation_id=_correlation_id_from_request(request),
            remediation_hint="Review the error code and retry with corrected input.",
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        encoded_errors = jsonable_encoder(exc.errors())
        return _problem_response(
            status_code=422,
            title="Validation Error",
            detail="Request validation failed.",
            code="validation_failed",
            correlation_id=_correlation_id_from_request(request),
            remediation_hint="Fix the invalid fields and retry.",
            errors=encoded_errors,
        )

    app.include_router(root_router)

    # Serve SPA assets when bundled with the API (production image)
    dist_dir: Path | None = settings.resolved_frontend_dist
    if dist_dir is not None:
        index_file = dist_dir / "index.html"
        assets_dir = dist_dir / "assets"

        if assets_dir.exists():
            from fastapi.staticfiles import StaticFiles

            app.mount(
                "/assets",
                StaticFiles(directory=assets_dir),
                name="assets",
            )

        if index_file.exists():

            @app.get("/{full_path:path}", include_in_schema=False, response_model=None)
            async def spa_catchall(full_path: str) -> Response:
                """
                Serve built SPA with client-side routing fallback.
                """

                candidate = (dist_dir / full_path).resolve()
                try:
                    candidate.relative_to(dist_dir)
                except ValueError:
                    candidate = index_file

                if candidate.is_file():
                    if candidate.suffix == ".html":
                        return HTMLResponse(candidate.read_text(encoding="utf-8"))
                    media_type = guess_type(candidate.name)[0] or "application/octet-stream"
                    return FileResponse(candidate, media_type=media_type)

                return HTMLResponse(index_file.read_text(encoding="utf-8"))

    return app


app = create_app()
