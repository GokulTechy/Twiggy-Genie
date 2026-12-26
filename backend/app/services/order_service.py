"""Order preview, secure confirmation, placement, tracking, cancellation, and status simulator."""

import hashlib
import json
import math
import secrets
from datetime import datetime, timedelta, timezone

# Approximate city center coordinates for distance-based travel ETA when exact user lat/lng is omitted
CITY_CENTERS: dict[str, tuple[float, float]] = {
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
}


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.cart import Cart, CartItem
from app.models.confirmation import OrderConfirmation
from app.models.dish import Dish
from app.models.order import CANCELLABLE_STATUSES, ORDER_STATUS_FLOW, Order, OrderItem
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.order import OrderItemResponse, OrderPreviewResponse, OrderResponse
from app.services.cart_service import serialize_cart
from app.services.dietary_service import evaluate_dish_safety
from app.services.hours_service import closed_reason, is_restaurant_open_now
from app.services.order_events import publish_order_event


class OrderError(ValueError):
    """Raised when an order operation fails validation or security checks."""


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_cart_snapshot_hash(user_id: int, restaurant_id: str, items: list[CartItem], total_amount: float) -> str:
    """Create a deterministic SHA-256 fingerprint of the authenticated user's cart."""
    canonical = {
        "user_id": user_id,
        "restaurant_id": restaurant_id,
        "items": sorted(
            [
                {
                    "dish_id": i.dish_id,
                    "quantity": i.quantity,
                    "unit_price": round(float(i.unit_price), 2),
                }
                for i in items
            ],
            key=lambda x: x["dish_id"],
        ),
        "total_amount": round(float(total_amount), 2),
    }
    raw = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def calculate_eta(restaurant: Restaurant, dishes: list[Dish]) -> tuple[int | None, str]:
    """Calculate ETA = Max Preparation Time + Travel Time using explicit travel time or restaurant lat/lng distance."""
    prep_times = [d.preparation_time_minutes for d in dishes if d.preparation_time_minutes is not None]
    travel = restaurant.travel_time_minutes
    travel_note = "travel time"

    if travel is None and restaurant.delivery_information:
        rlat = restaurant.delivery_information.get("lat")
        rlng = restaurant.delivery_information.get("lng")
        center = CITY_CENTERS.get((restaurant.city or "").strip().lower())
        if rlat is not None and rlng is not None and center is not None:
            dist_km = _haversine_km(float(rlat), float(rlng), center[0], center[1])
            # Conservative city delivery speed: ~22 km/h (~2.7 min/km), minimum 8 min
            travel = max(8, int(round(dist_km * 2.7)))
            travel_note = f"distance-based travel ({dist_km:.1f} km from {restaurant.city} center)"

    if prep_times and travel is not None:
        prep = max(prep_times)
        return prep + travel, f"Estimated from {prep} min preparation + {travel} min {travel_note}."
    if prep_times:
        return None, f"Preparation time is ~{max(prep_times)} min; travel time is unavailable in dataset."
    if travel is not None:
        return None, f"Travel time is ~{travel} min; dish preparation time is unavailable in dataset."
    return None, "Preparation and travel times are unavailable in dataset; exact ETA cannot be calculated."


def _validate_cart_for_order(db: Session, user: User, cart: Cart | None) -> tuple[Restaurant, list[Dish], list[str]]:
    if cart is None or not cart.items or not cart.restaurant_id:
        raise OrderError("Your cart is empty. Add dishes before previewing or placing an order.")

    restaurant = db.get(Restaurant, cart.restaurant_id)
    if restaurant is None:
        raise OrderError("Selected restaurant no longer exists.")
    if not is_restaurant_open_now(restaurant):
        raise OrderError(closed_reason(restaurant))

    dishes: list[Dish] = []
    warnings: list[str] = []
    for item in cart.items:
        dish = db.get(Dish, item.dish_id)
        if dish is None or not dish.is_available:
            raise OrderError(f"Dish '{item.dish_id}' is no longer available.")
        safety = evaluate_dish_safety(dish, user)
        if not safety.is_safe:
            raise OrderError(
                f"Order blocked by dietary/allergen safety check for '{dish.name}' ({safety.status}): "
                f"{' '.join(safety.reasons)}"
            )
        dishes.append(dish)

    return restaurant, dishes, warnings


def preview_order(db: Session, user: User) -> OrderPreviewResponse:
    """Validate cart and issue a temporary, user-bound, snapshot-bound confirmation ID."""
    settings = get_settings()
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    restaurant, dishes, warnings = _validate_cart_for_order(db, user, cart)
    assert cart is not None

    cart_view = serialize_cart(db, user, cart)
    eta_minutes, eta_note = calculate_eta(restaurant, dishes)

    snapshot_hash = compute_cart_snapshot_hash(user.id, restaurant.id, list(cart.items), cart_view.total_amount)
    threshold = float(settings.HIGH_VALUE_ORDER_THRESHOLD)
    requires_hv = cart_view.total_amount > threshold  # Strictly greater than ₹2,000

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.ORDER_CONFIRMATION_TTL_MINUTES)

    # Invalidate any previous unused confirmations for this user
    prev_stmt = select(OrderConfirmation).where(
        OrderConfirmation.user_id == user.id,
        OrderConfirmation.used_at.is_(None),
        OrderConfirmation.invalidated_at.is_(None),
    )
    for prev in db.scalars(prev_stmt).all():
        prev.invalidated_at = now

    confirmation_id = f"cfm_{secrets.token_urlsafe(18)}"
    conf = OrderConfirmation(
        id=confirmation_id,
        user_id=user.id,
        restaurant_id=restaurant.id,
        cart_snapshot_hash=snapshot_hash,
        subtotal=cart_view.subtotal,
        delivery_fee=cart_view.delivery_fee,
        total_amount=cart_view.total_amount,
        confirmation_token=secrets.token_urlsafe(32),
        requires_high_value_confirmation=requires_hv,
        expires_at=expires_at,
    )
    db.add(conf)
    db.commit()

    if requires_hv:
        message = (
            f"Order total is ₹{cart_view.total_amount:.2f}, which exceeds ₹{threshold:.0f}. "
            "Explicit high-value confirmation is required before placing this order."
        )
        warnings.append(message)
    else:
        message = "Review the order summary and explicitly confirm to place this order."

    return OrderPreviewResponse(
        confirmation_id=confirmation_id,
        expires_at=expires_at,
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        is_open=restaurant.is_open,
        items=cart_view.items,
        subtotal=cart_view.subtotal,
        delivery_fee=cart_view.delivery_fee,
        total_amount=cart_view.total_amount,
        eta_minutes=eta_minutes,
        eta_note=eta_note,
        requires_high_value_confirmation=requires_hv,
        high_value_threshold=threshold,
        restrictions_passed=True,
        warnings=warnings,
        message=message,
    )


def place_order(
    db: Session,
    user: User,
    *,
    confirmation_id: str,
    high_value_confirmed: bool = False,
    delivery_address: str | None = None,
) -> OrderResponse:
    """Atomically validate confirmation ID and create an order from the user's cart."""
    now = datetime.now(timezone.utc)
    if not confirmation_id or not confirmation_id.strip():
        raise OrderError("A valid confirmation_id from preview_order is required before placing an order.")

    conf = db.get(OrderConfirmation, confirmation_id.strip())
    if conf is None:
        raise OrderError("Invalid confirmation_id. Please run preview_order first.")
    if conf.user_id != user.id:
        raise OrderError("This confirmation_id does not belong to the authenticated user.")
    if conf.used_at is not None:
        raise OrderError("This confirmation_id has already been used. Please request a new preview_order.")
    if conf.invalidated_at is not None:
        raise OrderError("This confirmation_id was invalidated because your cart changed. Please run preview_order again.")
    if _ensure_utc(conf.expires_at) < now:
        raise OrderError("This confirmation_id has expired. Please run preview_order again.")

    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    restaurant, dishes, _ = _validate_cart_for_order(db, user, cart)
    assert cart is not None

    if cart.restaurant_id != conf.restaurant_id:
        raise OrderError("Cart restaurant changed after preview. Please run preview_order again.")

    cart_view = serialize_cart(db, user, cart)
    current_hash = compute_cart_snapshot_hash(user.id, restaurant.id, list(cart.items), cart_view.total_amount)
    if current_hash != conf.cart_snapshot_hash or round(cart_view.total_amount, 2) != round(conf.total_amount, 2):
        conf.invalidated_at = now
        db.commit()
        raise OrderError("Cart contents or total changed after preview. Please run preview_order again.")

    if conf.requires_high_value_confirmation and not high_value_confirmed:
        raise OrderError(
            f"High-value order (₹{cart_view.total_amount:.2f} > ₹{get_settings().HIGH_VALUE_ORDER_THRESHOLD:.0f}) "
            "requires explicit additional confirmation (high_value_confirmed=true)."
        )

    eta_minutes, eta_note = calculate_eta(restaurant, dishes)
    order_id = f"ord_{secrets.token_hex(6).upper()}"

    # Mark confirmation used BEFORE finalizing order within same transaction
    conf.used_at = now

    order = Order(
        id=order_id,
        user_id=user.id,
        restaurant_id=restaurant.id,
        subtotal=cart_view.subtotal,
        delivery_fee=cart_view.delivery_fee,
        total_amount=cart_view.total_amount,
        status="PLACED",
        eta_minutes=eta_minutes,
        eta_note=eta_note,
        delivery_address=delivery_address.strip() if delivery_address else None,
        delivery_information=restaurant.delivery_information,
        confirmation_id=conf.id,
        high_value_confirmed=bool(high_value_confirmed if conf.requires_high_value_confirmation else False),
    )
    db.add(order)
    db.flush()

    for item in cart.items:
        dish = db.get(Dish, item.dish_id)
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=item.dish_id,
                dish_name_snapshot=dish.name if dish else item.dish_id,
                unit_price_snapshot=round(item.unit_price, 2),
                quantity=item.quantity,
            )
        )

    # Clear cart after placing order
    for item in list(cart.items):
        db.delete(item)
    cart.restaurant_id = None

    db.commit()
    db.refresh(order)
    serialized = _serialize_order(db, order)
    publish_order_event(
        user.id,
        {
            "event": "order_update",
            "order_id": serialized.order_id,
            "restaurant_name": serialized.restaurant_name,
            "status": serialized.status,
            "total_amount": serialized.total_amount,
            "eta_minutes": serialized.eta_minutes,
        },
    )
    return serialized


def _serialize_order(db: Session, order: Order) -> OrderResponse:
    restaurant = db.get(Restaurant, order.restaurant_id)
    items_out = [
        OrderItemResponse(
            dish_id=i.dish_id,
            dish_name=i.dish_name_snapshot,
            unit_price=round(i.unit_price_snapshot, 2),
            quantity=i.quantity,
            line_total=round(i.unit_price_snapshot * i.quantity, 2),
        )
        for i in order.items
    ]
    return OrderResponse(
        order_id=order.id,
        restaurant_id=order.restaurant_id,
        restaurant_name=restaurant.name if restaurant else order.restaurant_id,
        status=order.status,
        status_flow=ORDER_STATUS_FLOW,
        items=items_out,
        subtotal=round(order.subtotal, 2),
        delivery_fee=round(order.delivery_fee, 2),
        total_amount=round(order.total_amount, 2),
        eta_minutes=order.eta_minutes,
        eta_note=order.eta_note,
        delivery_address=order.delivery_address,
        high_value_confirmed=order.high_value_confirmed,
        can_cancel=order.status in CANCELLABLE_STATUSES,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


def track_order(db: Session, user: User, *, order_id: str) -> OrderResponse:
    order = db.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise OrderError(f"Order '{order_id}' not found for the authenticated user.")
    return _serialize_order(db, order)


def list_user_orders(db: Session, user: User) -> list[OrderResponse]:
    orders = list(
        db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc())).all()
    )
    return [_serialize_order(db, o) for o in orders]


def cancel_order(db: Session, user: User, *, order_id: str) -> OrderResponse:
    order = db.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise OrderError(f"Order '{order_id}' not found for the authenticated user.")
    if order.status == "CANCELLED":
        raise OrderError(f"Order '{order_id}' is already cancelled.")
    if order.status not in CANCELLABLE_STATUSES:
        raise OrderError(
            f"Order '{order_id}' cannot be cancelled because its status is '{order.status}'. "
            f"Cancellation is only allowed in: {', '.join(sorted(CANCELLABLE_STATUSES))}."
        )
    order.status = "CANCELLED"
    db.commit()
    db.refresh(order)
    serialized = _serialize_order(db, order)
    publish_order_event(
        user.id,
        {
            "event": "order_update",
            "order_id": serialized.order_id,
            "restaurant_name": serialized.restaurant_name,
            "status": serialized.status,
            "total_amount": serialized.total_amount,
            "eta_minutes": serialized.eta_minutes,
        },
    )
    return serialized


def advance_order_status(db: Session, user: User, *, order_id: str) -> OrderResponse:
    """Simulated delivery status transition along ORDER_STATUS_FLOW."""
    order = db.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise OrderError(f"Order '{order_id}' not found for the authenticated user.")
    if order.status == "CANCELLED":
        raise OrderError("Cancelled orders cannot advance in delivery status.")
    if order.status == "DELIVERED":
        return _serialize_order(db, order)

    idx = ORDER_STATUS_FLOW.index(order.status) if order.status in ORDER_STATUS_FLOW else -1
    if idx >= 0 and idx + 1 < len(ORDER_STATUS_FLOW):
        order.status = ORDER_STATUS_FLOW[idx + 1]
        db.commit()
        db.refresh(order)
    serialized = _serialize_order(db, order)
    publish_order_event(
        user.id,
        {
            "event": "order_update",
            "order_id": serialized.order_id,
            "restaurant_name": serialized.restaurant_name,
            "status": serialized.status,
            "total_amount": serialized.total_amount,
            "eta_minutes": serialized.eta_minutes,
        },
    )
    return serialized


def get_user_preference_memory(db: Session, user: User) -> dict:
    """Build real preference memory strictly from the authenticated user's past orders (G2)."""
    from collections import Counter

    orders = list(
        db.scalars(
            select(Order).where(Order.user_id == user.id, Order.status != "CANCELLED").order_by(Order.created_at.desc())
        ).all()
    )
    if not orders:
        return {"has_history": False, "order_count": 0, "favorite_restaurants": [], "top_dishes": [], "summary": ""}

    rest_counts: Counter[str] = Counter()
    dish_counts: Counter[str] = Counter()
    rest_names: dict[str, str] = {}
    total_spent = 0.0

    for o in orders:
        total_spent += float(o.total_amount)
        rest = db.get(Restaurant, o.restaurant_id)
        rname = rest.name if rest else o.restaurant_id
        rest_names[o.restaurant_id] = rname
        rest_counts[o.restaurant_id] += 1
        for item in o.items:
            dish_counts[f"{item.dish_name_snapshot} ({rname})"] += item.quantity

    fav_restaurants = [
        {"restaurant_id": rid, "name": rest_names[rid], "orders": count}
        for rid, count in rest_counts.most_common(3)
    ]
    top_dishes = [{"dish": name, "qty": qty} for name, qty in dish_counts.most_common(5)]
    avg_total = round(total_spent / len(orders), 2)
    top_r = fav_restaurants[0]["name"]
    top_d = top_dishes[0]["dish"] if top_dishes else None
    summary = (
        f"Past non-cancelled orders: {len(orders)}, avg total ₹{avg_total:.2f}. "
        f"Favorite restaurant: {top_r}."
        + (f" Most-ordered dish: {top_d}." if top_d else "")
    )
    return {
        "has_history": True,
        "order_count": len(orders),
        "average_order_total": avg_total,
        "favorite_restaurants": fav_restaurants,
        "top_dishes": top_dishes,
        "summary": summary,
    }
