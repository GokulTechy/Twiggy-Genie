"""Adapter converting canonical MCP tool schemas to Gemini function declarations."""

from __future__ import annotations

from typing import Any

from app.mcp.tools import MCP_TOOL_DEFINITIONS


def to_gemini_tool_declarations() -> list[dict[str, Any]]:
    """Return Gemini-compatible function declarations derived directly from MCP schemas."""
    declarations: list[dict[str, Any]] = []
    for tool in MCP_TOOL_DEFINITIONS:
        declarations.append(
            {
                "name": tool["name"],
                "description": tool["description"],
                "parameters": tool["parameters"],
            }
        )
    return declarations
