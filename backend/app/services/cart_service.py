"""Shopping cart service with restaurant consistency, availability, and safety checks."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.cart import Cart, CartItem
from app.models.confirmation import OrderConfirmation
from app.models.dish import Dish
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.cart import CartItemResponse, CartResponse
from app.services.dietary_service import evaluate_dish_safety
from app.services.hours_service import closed_reason, is_restaurant_open_now


class CartError(ValueError):
    """Raised on cart business-rule violations."""


def _invalidate_open_confirmations(db: Session, user_id: int) -> None:
    """Any cart mutation invalidates previously issued unused order confirmations."""
    now = datetime.now(timezone.utc)
    stmt = select(OrderConfirmation).where(
        OrderConfirmation.user_id == user_id,
        OrderConfirmation.used_at.is_(None),
        OrderConfirmation.invalidated_at.is_(None),
    )
    for conf in db.scalars(stmt).all():
        conf.invalidated_at = now


def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    if cart is None:
        cart = Cart(user_id=user.id, restaurant_id=None)
        db.add(cart)
        db.flush()
    return cart


def serialize_cart(db: Session, user: User, cart: Cart | None = None) -> CartResponse:
    if cart is None:
        cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    if cart is None or not cart.items:
        return CartResponse(
            restaurant_id=None,
            restaurant_name=None,
            is_open=None,
            items=[],
            item_count=0,
            subtotal=0.0,
            delivery_fee=0.0,
            total_amount=0.0,
        )

    restaurant = db.get(Restaurant, cart.restaurant_id) if cart.restaurant_id else None
    items_out: list[CartItemResponse] = []
    subtotal = 0.0
    total_qty = 0

    for item in cart.items:
        dish = db.get(Dish, item.dish_id)
        if dish is None:
            continue
        safety = evaluate_dish_safety(dish, user)
        line_total = round(item.unit_price * item.quantity, 2)
        subtotal += line_total
        total_qty += item.quantity
        items_out.append(
            CartItemResponse(
                dish_id=dish.id,
                dish_name=dish.name,
                quantity=item.quantity,
                unit_price=round(item.unit_price, 2),
                line_total=line_total,
                dietary_type=dish.dietary_type,
                safety_status=safety.status,
            )
        )

    subtotal = round(subtotal, 2)
    delivery_fee = round(restaurant.delivery_fee or 0.0, 2) if restaurant else 0.0
    total_amount = round(subtotal + delivery_fee, 2)

    return CartResponse(
        restaurant_id=restaurant.id if restaurant else None,
        restaurant_name=restaurant.name if restaurant else None,
        is_open=is_restaurant_open_now(restaurant) if restaurant else None,
        items=items_out,
        item_count=total_qty,
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        total_amount=total_amount,
    )


def add_to_cart(db: Session, user: User, *, dish_id: str, quantity: int) -> CartResponse:
    if quantity < 1 or quantity > 50:
        raise CartError("Quantity must be between 1 and 50.")

    dish = db.get(Dish, dish_id)
    if dish is None:
        raise CartError(f"Dish '{dish_id}' not found.")
    if not dish.is_available:
        raise CartError(f"Dish '{dish.name}' is currently unavailable.")

    restaurant = db.get(Restaurant, dish.restaurant_id)
    if restaurant is None:
        raise CartError("Restaurant for this dish does not exist.")
    if not is_restaurant_open_now(restaurant):
        raise CartError(closed_reason(restaurant))

    safety = evaluate_dish_safety(dish, user)
    if not safety.is_safe:
        reason_text = " ".join(safety.reasons) if safety.reasons else "Failed dietary/allergen safety check."
        raise CartError(f"Cannot add '{dish.name}' to cart ({safety.status}): {reason_text}")

    cart = get_or_create_cart(db, user)
    if cart.restaurant_id is not None and cart.items and cart.restaurant_id != restaurant.id:
        raise CartError(
            "Cart already contains items from another restaurant. Clear your cart before adding items from a different restaurant."
        )

    cart.restaurant_id = restaurant.id
    existing_item = db.scalar(
        select(CartItem).where(CartItem.cart_id == cart.id, CartItem.dish_id == dish.id)
    )
    if existing_item:
        new_qty = existing_item.quantity + quantity
        if new_qty > 50:
            raise CartError("Maximum quantity per dish in cart is 50.")
        existing_item.quantity = new_qty
        existing_item.unit_price = dish.price
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                dish_id=dish.id,
                quantity=quantity,
                unit_price=dish.price,
            )
        )

    _invalidate_open_confirmations(db, user.id)
    db.commit()
    db.refresh(cart)
    return serialize_cart(db, user, cart)


def update_cart_item(db: Session, user: User, *, dish_id: str, quantity: int) -> CartResponse:
    if quantity < 0 or quantity > 50:
        raise CartError("Quantity must be between 0 and 50.")

    cart = get_or_create_cart(db, user)
    item = db.scalar(select(CartItem).where(CartItem.cart_id == cart.id, CartItem.dish_id == dish_id))
    if item is None:
        raise CartError(f"Dish '{dish_id}' is not in your cart.")

    if quantity == 0:
        db.delete(item)
        db.flush()
        remaining = list(db.scalars(select(CartItem).where(CartItem.cart_id == cart.id)).all())
        if not remaining:
            cart.restaurant_id = None
    else:
        item.quantity = quantity

    _invalidate_open_confirmations(db, user.id)
    db.commit()
    db.refresh(cart)
    return serialize_cart(db, user, cart)


def clear_cart(db: Session, user: User) -> CartResponse:
    cart = get_or_create_cart(db, user)
    for item in list(cart.items):
        db.delete(item)
    cart.restaurant_id = None
    _invalidate_open_confirmations(db, user.id)
    db.commit()
    db.refresh(cart)
    return serialize_cart(db, user, cart)
