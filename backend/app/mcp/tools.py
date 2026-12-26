"""Exact eight Twiggy Genie MCP tools backed directly by real commerce services."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models.user import User
from app.services import cart_service, menu_service, order_service, restaurant_service

# Single source of truth for the exact eight permitted MCP tool names
EXACT_MCP_TOOL_NAMES = (
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
)

# Canonical JSON schemas shared between MCP Server and Gemini Tool Adapter
MCP_TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "search_restaurants",
        "description": "Search real restaurants using city, cuisine, diet, budget, rating, name/query, or open status.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Optional restaurant name, cuisine, or keyword."},
                "city": {"type": "string", "description": "City name to search in."},
                "cuisine": {"type": "string", "description": "Cuisine filter."},
                "diet": {"type": "string", "enum": ["veg", "jain", "eggetarian", "nonveg"], "description": "Dietary preference filter."},
                "budget": {"type": "number", "description": "Maximum budget in INR."},
                "min_rating": {"type": "number", "description": "Minimum rating between 0 and 5."},
                "open_only": {"type": "boolean", "description": "If true, return only currently open restaurants."},
                "limit": {"type": "integer", "description": "Maximum restaurants to return (1-50)."},
            },
        },
    },
    {
        "name": "get_menu",
        "description": "Retrieve the menu for a restaurant with prices, ingredients, dietary type, allergen info, and safety evaluation.",
        "parameters": {
            "type": "object",
            "properties": {
                "restaurant_id": {"type": "string", "description": "Exact restaurant ID from search_restaurants."},
                "include_restricted": {"type": "boolean", "description": "Include restricted/unverified items annotated with safety warnings."},
            },
            "required": ["restaurant_id"],
        },
    },
    {
        "name": "add_to_cart",
        "description": "Add a dish to the authenticated user's cart after validating restaurant availability, single-restaurant rule, diet, and allergens. NOTE: quantity is INCREMENTAL (added on top of any existing quantity in cart — e.g. if 1 is in cart and user says 'make it two', pass quantity=1).",
        "parameters": {
            "type": "object",
            "properties": {
                "dish_id": {"type": "string", "description": "Exact dish ID from get_menu."},
                "quantity": {"type": "integer", "description": "Number of units to add (1-50)."},
            },
            "required": ["dish_id", "quantity"],
        },
    },
    {
        "name": "view_cart",
        "description": "View the authenticated user's current shopping cart with items, prices, subtotal, delivery fee, and total.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "preview_order",
        "description": "Validate the cart and generate a temporary order preview with ETA, high-value warning (> INR 2000), and confirmation_id. Does NOT place the order.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "place_order",
        "description": "Place an order ONLY after explicit user confirmation using the confirmation_id from preview_order. Orders above INR 2000 require high_value_confirmed=true.",
        "parameters": {
            "type": "object",
            "properties": {
                "confirmation_id": {"type": "string", "description": "Valid confirmation_id returned by preview_order."},
                "high_value_confirmed": {"type": "boolean", "description": "Must be true when user explicitly confirms an order exceeding INR 2000."},
                "delivery_address": {"type": "string", "description": "Optional delivery address."},
            },
            "required": ["confirmation_id"],
        },
    },
    {
        "name": "track_order",
        "description": "Track the current status and details of an order belonging to the authenticated user.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "Order ID to track."},
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "cancel_order",
        "description": "Cancel an eligible order (PLACED or ACCEPTED) belonging to the authenticated user.",
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "Order ID to cancel."},
            },
            "required": ["order_id"],
        },
    },
]


def execute_tool(db: Session, user: User, tool_name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute one of the exact eight MCP tools against real commerce services."""
    args = arguments or {}

    if tool_name == "search_restaurants":
        res = restaurant_service.search_restaurants(
            db,
            user=user,
            query=args.get("query"),
            city=args.get("city"),
            cuisine=args.get("cuisine"),
            diet=args.get("diet"),
            budget=args.get("budget"),
            min_rating=args.get("min_rating"),
            open_only=bool(args.get("open_only", False)),
            limit=int(args.get("limit", 15)),
        )
        return res.model_dump(mode="json")

    if tool_name == "get_menu":
        rid = str(args.get("restaurant_id", "")).strip()
        if not rid:
            return {"error": "restaurant_id is required."}
        try:
            res = menu_service.get_menu(
                db,
                restaurant_id=rid,
                user=user,
                include_restricted=bool(args.get("include_restricted", False)),
            )
            return res.model_dump(mode="json")
        except menu_service.NotFoundError as exc:
            return {"error": str(exc)}

    if tool_name == "add_to_cart":
        did = str(args.get("dish_id", "")).strip()
        qty = args.get("quantity", 1)
        try:
            qty_int = int(qty)
            res = cart_service.add_to_cart(db, user, dish_id=did, quantity=qty_int)
            return res.model_dump(mode="json")
        except (ValueError, TypeError, cart_service.CartError) as exc:
            return {"error": str(exc)}

    if tool_name == "view_cart":
        return cart_service.serialize_cart(db, user).model_dump(mode="json")

    if tool_name == "preview_order":
        try:
            return order_service.preview_order(db, user).model_dump(mode="json")
        except order_service.OrderError as exc:
            return {"error": str(exc)}

    if tool_name == "place_order":
        cid = str(args.get("confirmation_id", "")).strip()
        try:
            return order_service.place_order(
                db,
                user,
                confirmation_id=cid,
                high_value_confirmed=bool(args.get("high_value_confirmed", False)),
                delivery_address=args.get("delivery_address"),
            ).model_dump(mode="json")
        except order_service.OrderError as exc:
            return {"error": str(exc)}

    if tool_name == "track_order":
        oid = str(args.get("order_id", "")).strip()
        try:
            return order_service.track_order(db, user, order_id=oid).model_dump(mode="json")
        except order_service.OrderError as exc:
            return {"error": str(exc)}

    if tool_name == "cancel_order":
        oid = str(args.get("order_id", "")).strip()
        try:
            return order_service.cancel_order(db, user, order_id=oid).model_dump(mode="json")
        except order_service.OrderError as exc:
            return {"error": str(exc)}

    return {"error": f"Unknown tool '{tool_name}'. Only the 8 official MCP tools are allowed."}
