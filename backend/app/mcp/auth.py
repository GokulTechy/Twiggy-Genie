"""Per-request Bearer token authentication context for the MCP server."""

from contextvars import ContextVar

from sqlalchemy.orm import Session

from app.models.user import User
from app.services.auth_service import authenticate_bearer_token

_current_mcp_token: ContextVar[str | None] = ContextVar("current_mcp_token", default=None)


def set_current_mcp_token(token: str | None) -> None:
    _current_mcp_token.set(token)


def get_current_mcp_token() -> str | None:
    return _current_mcp_token.get()


def resolve_mcp_user(db: Session, token_override: str | None = None) -> User:
    token = token_override or _current_mcp_token.get()
    if not token:
        raise PermissionError("Authentication required: missing Bearer token for MCP request.")
    user = authenticate_bearer_token(db, token)
    if user is None:
        raise PermissionError("Authentication failed: invalid Bearer token.")
    return user


class MCPAuthMiddleware:
    """ASGI middleware enforcing per-user Bearer token auth on /mcp requests."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict((k.decode("latin1").lower(), v.decode("latin1")) for k, v in scope.get("headers", []))
        auth = headers.get("authorization", "")
        token = None
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()

        if not token:
            body = b'{"error":"Unauthorized: Bearer token required for MCP access."}'
            await send(
                {
                    "type": "http.response.start",
                    "status": 401,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"www-authenticate", b"Bearer"),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})
            return

        from app.database import SessionLocal

        with SessionLocal() as db:
            user = authenticate_bearer_token(db, token)
            if user is None:
                body = b'{"error":"Unauthorized: invalid Bearer token."}'
                await send(
                    {
                        "type": "http.response.start",
                        "status": 401,
                        "headers": [
                            (b"content-type", b"application/json"),
                            (b"www-authenticate", b"Bearer"),
                        ],
                    }
                )
                await send({"type": "http.response.body", "body": body})
                return

        prev = _current_mcp_token.set(token)
        try:
            await self.app(scope, receive, send)
        finally:
            _current_mcp_token.reset(prev)
