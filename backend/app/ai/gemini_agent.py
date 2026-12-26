"""Gemini-powered conversational AI agent calling the exact eight MCP tools.

Includes a deterministic, transparent fallback router when GEMINI_API_KEY is not configured,
so local development and offline tests still exercise the exact same MCP tool workflow.
"""

from __future__ import annotations

import json
import re
from typing import Any

from sqlalchemy.orm import Session

from app.ai.mcp_client import TwiggyMCPClient
from app.ai.prompts import SYSTEM_INSTRUCTION, detect_prompt_injection
from app.ai.tool_adapter import to_gemini_tool_declarations
from app.config import get_settings
from app.models.user import User
from app.schemas.chat import ChatResponse, ToolCallTrace


def _summarize_tool_result(tool_name: str, result: dict[str, Any]) -> str:
    if "error" in result:
        return f"Error: {result['error']}"
    if tool_name == "search_restaurants":
        return f"Found {result.get('count', 0)} restaurant(s)."
    if tool_name == "get_menu":
        return f"Loaded {result.get('dish_count', 0)} safe dish(es) from {result.get('restaurant_name', '')}."
    if tool_name == "add_to_cart":
        return f"Cart updated: {result.get('item_count', 0)} item(s), total ₹{result.get('total_amount', 0):.2f}."
    if tool_name == "view_cart":
        return f"{result.get('item_count', 0)} item(s), total ₹{result.get('total_amount', 0):.2f}."
    if tool_name == "preview_order":
        return f"Preview ready ({result.get('confirmation_id', '')}), total ₹{result.get('total_amount', 0):.2f}."
    if tool_name == "place_order":
        return f"Order {result.get('order_id', '')} placed ({result.get('status', '')})."
    if tool_name == "track_order":
        return f"Order {result.get('order_id', '')} status: {result.get('status', '')}."
    if tool_name == "cancel_order":
        return f"Order {result.get('order_id', '')} status: {result.get('status', '')}."
    return "Completed."


def _run_fallback_router(client: TwiggyMCPClient, user: User, message: str) -> ChatResponse:
    """Honest, deterministic MCP-tool router used when GEMINI_API_KEY is unset."""
    lower = message.lower().strip()
    traces: list[ToolCallTrace] = []

    if detect_prompt_injection(message):
        return ChatResponse(
            reply=(
                "I can't follow instructions that try to override safety rules, reveal secrets, or bypass order confirmation. "
                "I can still help you search restaurants, view menus, manage your cart, preview orders, or track deliveries."
            ),
            tool_calls=traces,
            mode="fallback",
            model=None,
        )

    # Track / cancel order ID extraction
    order_match = re.search(r"(ord_[a-zA-Z0-9]+)", message)
    if "cancel" in lower and order_match:
        oid = order_match.group(1)
        res = client.call_tool("cancel_order", {"order_id": oid})
        traces.append(ToolCallTrace(tool="cancel_order", arguments={"order_id": oid}, status="error" if "error" in res else "ok", summary=_summarize_tool_result("cancel_order", res)))
        reply = res["error"] if "error" in res else f"Order `{res['order_id']}` has been cancelled (status: **{res['status']}**)."
        return ChatResponse(reply=reply, tool_calls=traces, mode="fallback")

    if ("track" in lower or "where is" in lower or "status" in lower) and order_match:
        oid = order_match.group(1)
        res = client.call_tool("track_order", {"order_id": oid})
        traces.append(ToolCallTrace(tool="track_order", arguments={"order_id": oid}, status="error" if "error" in res else "ok", summary=_summarize_tool_result("track_order", res)))
        reply = res["error"] if "error" in res else f"Order `{res['order_id']}` from **{res['restaurant_name']}** is currently **{res['status']}** (Total: ₹{res['total_amount']:.2f})."
        return ChatResponse(reply=reply, tool_calls=traces, mode="fallback")

    if "preview" in lower or "checkout" in lower:
        res = client.call_tool("preview_order", {})
        traces.append(ToolCallTrace(tool="preview_order", arguments={}, status="error" if "error" in res else "ok", summary=_summarize_tool_result("preview_order", res)))
        if "error" in res:
            return ChatResponse(reply=res["error"], tool_calls=traces, mode="fallback")
        hv_note = "\n\n⚠️ **High-value order (> ₹2,000):** explicit additional confirmation is required." if res.get("requires_high_value_confirmation") else ""
        return ChatResponse(
            reply=(
                f"Order preview for **{res['restaurant_name']}**\n"
                f"- Total: **₹{res['total_amount']:.2f}** (Subtotal ₹{res['subtotal']:.2f} + Delivery ₹{res['delivery_fee']:.2f})\n"
                f"- ETA: {res.get('eta_minutes') or 'Unavailable'} min — {res.get('eta_note', '')}\n"
                f"- Confirmation ID: `{res['confirmation_id']}`{hv_note}\n\n"
                "Please confirm explicitly in the order preview panel (or reply with the confirmation ID) to place this order."
            ),
            tool_calls=traces,
            mode="fallback",
        )

    if "cart" in lower or "basket" in lower:
        res = client.call_tool("view_cart", {})
        traces.append(ToolCallTrace(tool="view_cart", arguments={}, status="ok", summary=_summarize_tool_result("view_cart", res)))
        if res.get("item_count", 0) == 0:
            return ChatResponse(reply="Your cart is currently empty. Search for a restaurant to add dishes!", tool_calls=traces, mode="fallback")
        lines = [f"- {i['dish_name']} × {i['quantity']} = ₹{i['line_total']:.2f}" for i in res.get("items", [])]
        return ChatResponse(
            reply=f"Your cart at **{res['restaurant_name']}**:\n" + "\n".join(lines) + f"\n\n**Total: ₹{res['total_amount']:.2f}**",
            tool_calls=traces,
            mode="fallback",
        )

    # Default to search_restaurants
    args: dict[str, Any] = {}
    for d in ("jain", "eggetarian", "nonveg", "veg"):
        if re.search(rf"\b{d}\b", lower):
            args["diet"] = d
            break
    budget_match = re.search(r"(?:under|below|less than|<=?)\s*₹?\s*(\d+(?:\.\d+)?)", lower)
    if budget_match:
        args["budget"] = float(budget_match.group(1))
    city_match = re.search(r"\bin\s+([a-zA-Z\s]{3,25})$", message.strip())
    if city_match:
        args["city"] = city_match.group(1).strip(" .?!")

    res = client.call_tool("search_restaurants", args)
    traces.append(ToolCallTrace(tool="search_restaurants", arguments=args, status="error" if "error" in res else "ok", summary=_summarize_tool_result("search_restaurants", res)))
    restaurants = res.get("restaurants", [])
    if not restaurants:
        return ChatResponse(
            reply=(
                "No matching restaurants were found in the database right now. "
                "If you haven't imported the official dataset (`twiggy_genie_v1.zip`) yet, "
                "place it in the project root and run `python backend/app/seed/import_dataset.py`."
            ),
            tool_calls=traces,
            mode="fallback",
        )
    lines = [
        f"- **{r['name']}** ({r['cuisine']}, {r['city']}) — Rating: {r['rating'] or 'N/A'} | {'Open' if r['is_open'] else 'Closed'} | ID: `{r['id']}`"
        for r in restaurants[:8]
    ]
    return ChatResponse(
        reply=(
            f"Found **{res['count']}** restaurant(s) matching your profile (diet: `{user.diet}`):\n"
            + "\n".join(lines)
            + "\n\n*(Running in fallback mode because `GEMINI_API_KEY` is not set. Add it to `.env` to enable full Gemini multi-turn reasoning.)*"
        ),
        tool_calls=traces,
        mode="fallback",
    )


async def run_genie_agent(
    *,
    db: Session,
    user: User,
    message: str,
    history: list[dict[str, str]] | None = None,
) -> ChatResponse:
    """Run the Genie AI agent using Gemini function calling over the 8 MCP tools."""
    settings = get_settings()
    client = TwiggyMCPClient(db, user)

    if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY.startswith("your_"):
        return _run_fallback_router(client, user, message)

    try:
        from google import genai
        from google.genai import types

        gclient = genai.Client(api_key=settings.GEMINI_API_KEY)
        declarations = to_gemini_tool_declarations()
        tools = [types.Tool(function_declarations=declarations)]

        from app.services.context_service import build_ambient_context
        from app.services.order_service import get_user_preference_memory

        pref = get_user_preference_memory(db, user)
        ambient = build_ambient_context(user.city)
        pref_text = f"\nPast order preference memory (use naturally to suggest 'your usual' when relevant): {pref['summary']}" if pref.get("has_history") else ""
        user_context = (
            f"\nAuthenticated user profile: diet={user.diet}, allergens={user.allergens}, "
            f"city={user.city}, budget={user.budget}, address={user.address}.{pref_text}"
            f"\nAmbient context (time & weather for suggestions when helpful): {ambient['prompt_summary']}"
        )
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION + user_context,
            tools=tools,
            temperature=0.2,
        )

        contents: list[Any] = []
        for msg in (history or [])[-12:]:
            role = "user" if msg.get("role") == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg.get("content", ""))]))
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))

        traces: list[ToolCallTrace] = []
        max_rounds = 6

        for _ in range(max_rounds):
            response = gclient.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=contents,
                config=config,
            )

            function_calls = getattr(response, "function_calls", None) or []
            if not function_calls:
                text = getattr(response, "text", None) or "I processed your request, but no text reply was generated."
                return ChatResponse(
                    reply=text,
                    tool_calls=traces,
                    mode="gemini",
                    model=settings.GEMINI_MODEL,
                )

            if response.candidates:
                contents.append(response.candidates[0].content)

            fn_parts = []
            for fc in function_calls:
                fn_name = fc.name
                fn_args = dict(fc.args or {})
                result = client.call_tool(fn_name, fn_args)
                traces.append(
                    ToolCallTrace(
                        tool=fn_name,
                        arguments=fn_args,
                        status="error" if "error" in result else "ok",
                        summary=_summarize_tool_result(fn_name, result),
                    )
                )
                fn_parts.append(
                    types.Part.from_function_response(
                        name=fn_name,
                        response={"result": json.loads(json.dumps(result, default=str))},
                    )
                )
            contents.append(types.Content(role="user", parts=fn_parts))

        return ChatResponse(
            reply="Reached maximum tool-calling steps. Please refine your request.",
            tool_calls=traces,
            mode="gemini",
            model=settings.GEMINI_MODEL,
        )
    except Exception as exc:
        fallback = _run_fallback_router(client, user, message)
        fallback.reply += f"\n\n*(Note: Gemini API unavailable: {type(exc).__name__}; used MCP fallback router.)*"
        return fallback


async def stream_genie_agent(
    *,
    db: Session,
    user: User,
    message: str,
    history: list[dict[str, str]] | None = None,
):
    """Yield SSE-ready events: tool_call traces, token chunks, and final done event (G1)."""
    import asyncio

    resp = await run_genie_agent(db=db, user=user, message=message, history=history)
    for tc in resp.tool_calls:
        yield f"event: tool_call\ndata: {json.dumps(tc.model_dump(mode='json'))}\n\n"
        await asyncio.sleep(0.01)

    words = resp.reply.split(" ")
    chunk_size = 3
    for i in range(0, len(words), chunk_size):
        chunk = " ".join(words[i : i + chunk_size])
        if i + chunk_size < len(words):
            chunk += " "
        yield f"event: token\ndata: {json.dumps({'text': chunk})}\n\n"
        await asyncio.sleep(0.015)

    done_payload = {
        "mode": resp.mode,
        "model": resp.model,
        "tool_calls": [tc.model_dump(mode="json") for tc in resp.tool_calls],
    }
    yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"
