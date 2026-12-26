"""Authenticated order preview, placement, tracking, cancellation, simulator, preferences (G2), and live SSE stream (G3)."""

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.order import OrderPreviewResponse, OrderResponse, PlaceOrderRequest
from app.services.auth_service import authenticate_bearer_token
from app.services.order_events import subscribe, unsubscribe
from app.services.order_service import (
    OrderError,
    advance_order_status,
    cancel_order,
    get_user_preference_memory,
    list_user_orders,
    place_order,
    preview_order,
    track_order,
)

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("/preferences")
def get_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    """Return preference memory aggregated strictly from this user's past orders (G2)."""
    return get_user_preference_memory(db, user)


@router.get("/stream")
async def stream_order_updates(
    request: Request,
    token: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """Push live order status transitions into the client via Server-Sent Events (G3)."""
    auth_header = request.headers.get("authorization", "")
    raw_token = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else token
    user = authenticate_bearer_token(db, raw_token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing authentication token.")

    queue = subscribe(user.id)

    async def event_generator():
        try:
            yield "event: connected\ndata: {\"status\":\"listening\"}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    payload = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"event: order_update\ndata: {payload}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            unsubscribe(user.id, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("", response_model=list[OrderResponse])
def get_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[OrderResponse]:
    return list_user_orders(db, user)


@router.post("/preview", response_model=OrderPreviewResponse)
def create_preview(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> OrderPreviewResponse:
    try:
        return preview_order(db, user)
    except OrderError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def submit_order(
    payload: PlaceOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    try:
        return place_order(
            db,
            user,
            confirmation_id=payload.confirmation_id,
            high_value_confirmed=payload.high_value_confirmed,
            delivery_address=payload.delivery_address,
        )
    except OrderError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    try:
        return track_order(db, user, order_id=order_id)
    except OrderError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_existing_order(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    try:
        return cancel_order(db, user, order_id=order_id)
    except OrderError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{order_id}/simulate-next", response_model=OrderResponse)
def simulate_next_status(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Advance order to the next simulated delivery status."""
    try:
        return advance_order_status(db, user, order_id=order_id)
    except OrderError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
