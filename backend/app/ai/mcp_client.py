"""MCP client facade invoking the exact same eight tool functions as remote /mcp."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.mcp.tools import MCP_TOOL_DEFINITIONS, execute_tool
from app.models.user import User


class TwiggyMCPClient:
    """Unified tool execution client sharing the exact 8 MCP tool schemas and backend logic."""

    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user

    def list_tools(self) -> list[dict[str, Any]]:
        return list(MCP_TOOL_DEFINITIONS)

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        return execute_tool(self.db, self.user, name, arguments or {})
