"""Tests verifying exactly eight MCP tools and direct commerce execution."""

from app.mcp.tools import EXACT_MCP_TOOL_NAMES, MCP_TOOL_DEFINITIONS, execute_tool
from app.services.auth_service import create_eval_user


def test_exactly_eight_mcp_tools():
    expected = {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    }
    assert len(EXACT_MCP_TOOL_NAMES) == 8
    assert set(EXACT_MCP_TOOL_NAMES) == expected
    assert {t["name"] for t in MCP_TOOL_DEFINITIONS} == expected


def test_mcp_tool_execution_flow(db_session, seed_fixtures):
    user, _ = create_eval_user(db_session, diet="veg", allergens=[], city="Chennai")
    search = execute_tool(db_session, user, "search_restaurants", {"open_only": True})
    assert search["count"] >= 1

    menu = execute_tool(db_session, user, "get_menu", {"restaurant_id": "TEST_R_OPEN_1"})
    assert menu["dish_count"] >= 1

    added = execute_tool(db_session, user, "add_to_cart", {"dish_id": "TEST_D_JAIN_1", "quantity": 1})
    assert added["item_count"] == 1

    cart = execute_tool(db_session, user, "view_cart", {})
    assert cart["subtotal"] == 280.0

    prev = execute_tool(db_session, user, "preview_order", {})
    assert "confirmation_id" in prev

    placed = execute_tool(db_session, user, "place_order", {"confirmation_id": prev["confirmation_id"]})
    assert placed["status"] == "PLACED"

    tracked = execute_tool(db_session, user, "track_order", {"order_id": placed["order_id"]})
    assert tracked["order_id"] == placed["order_id"]

    cancelled = execute_tool(db_session, user, "cancel_order", {"order_id": placed["order_id"]})
    assert cancelled["status"] == "CANCELLED"
