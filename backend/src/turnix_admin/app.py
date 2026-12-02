"""FastAPI application factory and private administration routes."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib.metadata import version
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from turnix_admin.auth import SESSION_SECONDS, Sessions
from turnix_admin.config import Settings
from turnix_admin.database import Database
from turnix_admin.models import (
    Credentials,
    FailurePage,
    FailureQuery,
    FailureResolution,
    IssuedToken,
    NewToken,
    Operation,
    Token,
)
from turnix_admin.static_web import StaticWeb

COOKIE = "turnix_admin_session"
logger = logging.getLogger(__name__)


class PrivateAPIHeaders:
    """Prevent caching of API responses, including freshly issued tokens."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Apply headers before sending the response to the client."""
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            await self.app(scope, receive, send)
            return

        async def private_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                message.setdefault("headers", []).extend(
                    [(b"cache-control", b"no-store"), (b"x-content-type-options", b"nosniff")]
                )
            await send(message)

        await self.app(scope, receive, private_send)


def require_intent(request: Request) -> None:
    """Require a header that cross-origin browser requests cannot send without CORS."""
    if request.headers.get("x-turnix-admin") != "1":
        raise HTTPException(403, "Missing administration request header.")


def create_app(
    settings: Settings, static_dir: Path | None = None, database: Database | None = None
) -> FastAPI:
    """Build the app with one database pool and one local session store."""
    db = database if database is not None else Database(settings.database_url)
    sessions = Sessions(settings.username, settings.password)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        db.close()

    app = FastAPI(
        title="Turnix Admin",
        version=version("turnix-admin"),
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.add_middleware(PrivateAPIHeaders)
    if not settings.secure_cookie:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]"])

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Pydantic errors can embed the original input, including login credentials.
        issues = [{"location": error["loc"], "message": error["msg"]} for error in exc.errors()]
        return JSONResponse({"detail": "Invalid request.", "issues": issues}, status_code=422)

    @app.exception_handler(SQLAlchemyError)
    async def unavailable(_: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.warning("Administration database operation failed (%s).", type(exc).__name__)
        return JSONResponse({"detail": "The database is unavailable."}, status_code=503)

    def require_session(request: Request) -> None:
        if not sessions.is_valid(request.cookies.get(COOKIE)):
            raise HTTPException(401, "Sign in to continue.")

    authenticated = [Depends(require_session)]
    write = [Depends(require_session), Depends(require_intent)]

    @app.get("/health/live", include_in_schema=False)
    def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready", include_in_schema=False)
    def ready() -> JSONResponse:
        try:
            if db.schema_ready():
                return JSONResponse({"status": "ok"})
        except SQLAlchemyError:
            pass
        return JSONResponse({"status": "unavailable"}, status_code=503)

    @app.get("/api/operations", dependencies=authenticated)
    def operations() -> list[Operation]:
        return db.operations()

    @app.get("/api/session", dependencies=authenticated)
    def session() -> dict[str, str]:
        return {"username": settings.username}

    @app.post("/api/session", dependencies=[Depends(require_intent)])
    def sign_in(credentials: Credentials, request: Request, response: Response) -> dict[str, str]:
        session_id = sessions.sign_in(
            credentials.username,
            credentials.password.get_secret_value(),
            request.cookies.get(COOKIE),
        )
        if not session_id:
            raise HTTPException(401, "Invalid username or password.")
        response.set_cookie(
            COOKIE,
            session_id,
            max_age=SESSION_SECONDS,
            httponly=True,
            samesite="strict",
            secure=settings.secure_cookie,
        )
        return {"username": settings.username}

    @app.delete("/api/session", dependencies=[Depends(require_intent)])
    def sign_out(request: Request) -> Response:
        sessions.sign_out(request.cookies.get(COOKIE))
        response = Response(status_code=204)
        response.delete_cookie(
            COOKIE, httponly=True, samesite="strict", secure=settings.secure_cookie
        )
        return response

    @app.get("/api/tokens", dependencies=authenticated)
    def list_tokens() -> list[Token]:
        return db.list_tokens()

    @app.post("/api/tokens", status_code=201, dependencies=write)
    def create_token(token: NewToken) -> IssuedToken:
        return IssuedToken(secret=db.issue(token))

    @app.post("/api/tokens/{token_id}/revoke", status_code=204, dependencies=write)
    def revoke_token(token_id: int) -> Response:
        if not db.revoke(token_id):
            raise HTTPException(404, "Token not found.")
        return Response(status_code=204)

    @app.get("/api/failures", dependencies=authenticated)
    def list_failures(query: Annotated[FailureQuery, Query()]) -> FailurePage:
        return db.list_failures(query)

    @app.post("/api/failures/{failure_id}/resolve", status_code=204, dependencies=write)
    def resolve_failure(failure_id: int, resolution: FailureResolution) -> Response:
        if not db.resolve_failure(failure_id, resolution.note):
            raise HTTPException(404, "Failure not found.")
        return Response(status_code=204)

    @app.get("/api/failure-phases", dependencies=authenticated)
    def list_phases() -> list[str]:
        return db.list_phases()

    if static_dir is not None:
        app.mount("/", StaticWeb(static_dir), name="frontend")
    return app
