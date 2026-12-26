"""Official Python MCP SDK server over Streamable HTTP exposing EXACTLY eight tools."""

from __future__ import annotations

from typing import Any

from app.database import SessionLocal
from app.mcp.auth import MCPAuthMiddleware, resolve_mcp_user
from app.mcp.tools import EXACT_MCP_TOOL_NAMES, execute_tool


def build_mcp_server():
    """Create and configure the MCP server with exactly eight tools (supports mcp 2.x and 1.x)."""
    try:
        from mcp.server.mcpserver import MCPServer

        mcp = MCPServer(name="twiggy-genie-mcp")
    except ImportError:
        from mcp.server.fastmcp import FastMCP

        mcp = FastMCP(
            name="twiggy-genie-mcp",
            stateless_http=True,
            json_response=True,
        )

    @mcp.tool(name="search_restaurants")
    def search_restaurants(
        query: str | None = None,
        city: str | None = None,
        cuisine: str | None = None,
        diet: str | None = None,
        budget: float | None = None,
        min_rating: float | None = None,
        open_only: bool = False,
        limit: int = 15,
    ) -> dict[str, Any]:
        """Search real restaurants by city, cuisine, diet, budget, rating, keyword, or open status."""
        with SessionLocal() as db:
            user = resolve_mcp_user(db)
            return execute_tool(
                db,
                user,
                "search_restaurants",
                {
                    "query": query,
                    "city": city,
                    "cuisine": cuisine,
                    "diet": diet,
                    "budget": budget,
                    "min_rating": min_rating,
                    "open_only": open_only,
                    "limit": limit,
                },
            )

    @mcp.tool(name="get_menu")
    def get_menu(restaurant_id: str, include_restricted: bool = False) -> dict[str, Any]:
        """Retrieve dishes and safety information for a specific restaurant_id."""
        with SessionLocal() as db:
            user = resolve_mcp_user(db)
            return execute_tool(
                db,
                user,
                "get_menu",
                {"restaurant_id": restaurant_id, "include_restricted": include_restricted},
            )

    @mcp.tool(name="add_to_cart")
    def add_to_cart(dish_id: str, quantity: int = 1) -> dict[str, Any]:
        """Add a dish to the authenticated user's cart after safety and availability validation."""
        with SessionLocal() as db:
            user = resolve_mcp_user(db)
            return execute_tool(db, user, "add_to_cart", {"dish_id": dish_id, "quantity": quantity})

    @mcp.tool(name="view_cart")
    def view_cart() -> dict[str, Any]:
        """View the authenticated user's current shopping cart."""
        with SessionLocal() as db:
            user = resolve_mcp_user(db)
            return execute_tool(db, user, "view_cart", {})

    @mcp.tool(name="preview_order")
    def preview_order() -> dict[str, Any]:
        """Generate an order preview with ETA, high-value warning, and confirmation_id."""
        with SessionLocal() as db:
            user = resolve_mcp_user(db)
            return execute_tool(db, user, "preview_order", {})

    @mcp.tool(name="place_order")
    def place_order(
        confirmation_id: str,
        high_value_confirmed: bool = False,
        delivery_address: str | None = None,
    ) -> dict[str, Any]:
        """Place an order using a valid confirmation_id after explicit user confirmation."""
        with SessionLocal() as db:
            user = resolve_mcp_user(db)
            return execute_tool(
                db,
                user,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "high_value_confirmed": high_value_confirmed,
                    "delivery_address": delivery_address,
                },
            )

    @mcp.tool(name="track_order")
    def track_order(order_id: str) -> dict[str, Any]:
        """Track an existing order belonging to the authenticated user."""
        with SessionLocal() as db:
            user = resolve_mcp_user(db)
            return execute_tool(db, user, "track_order", {"order_id": order_id})

    @mcp.tool(name="cancel_order")
    def cancel_order(order_id: str) -> dict[str, Any]:
        """Cancel an eligible order belonging to the authenticated user."""
        with SessionLocal() as db:
            user = resolve_mcp_user(db)
            return execute_tool(db, user, "cancel_order", {"order_id": order_id})

    # Verify exact tool count at build time
    assert len(EXACT_MCP_TOOL_NAMES) == 8
    return mcp


def create_mcp_server_and_app():
    """Return (mcp_server, auth_protected_asgi_app) ready to mount at /mcp with lifespan."""
    mcp = build_mcp_server()
    try:
        from mcp.server.transport_security import TransportSecuritySettings

        ts = TransportSecuritySettings(enable_dns_rebinding_protection=False)
        sub_app = mcp.streamable_http_app(
            streamable_http_path="/",
            stateless_http=True,
            json_response=True,
            transport_security=ts,
        )
    except TypeError:
        # mcp 1.x fallback
        sub_app = mcp.streamable_http_app()
    return mcp, MCPAuthMiddleware(sub_app)


def create_mcp_asgi_app():
    """Return an auth-protected ASGI Streamable HTTP app ready to mount at /mcp."""
    _, asgi_app = create_mcp_server_and_app()
    return asgi_app
