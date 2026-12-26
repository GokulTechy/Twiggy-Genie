"""Group order service: shareable join codes, friend tagging, allergen union, and safe checkout."""

from __future__ import annotations

import secrets
import string
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.cart import CartItem
from app.models.dish import Dish
from app.models.group_cart import GroupCart, GroupCartItem
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.order import OrderPreviewResponse
from app.services.cart_service import clear_cart, get_or_create_cart
from app.services.dietary_service import evaluate_dish_safety
from app.services.hours_service import closed_reason, is_restaurant_open_now
from app.services.order_service import preview_order

DIET_STRICTNESS = {"nonveg": 0, "eggetarian": 1, "veg": 2, "jain": 3}


class GroupCartError(ValueError):
    """Raised on group-order validation or authorization failures."""


def _generate_join_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "TWG-" + "".join(secrets.choice(alphabet) for _ in range(4))


def create_group_cart(db: Session, host: User, *, restaurant_id: str) -> dict:
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise GroupCartError(f"Restaurant '{restaurant_id}' not found.")
    if not is_restaurant_open_now(restaurant):
        raise GroupCartError(closed_reason(restaurant))

    code = _generate_join_code()
    while db.scalar(select(GroupCart).where(GroupCart.join_code == code)) is not None:
        code = _generate_join_code()

    group = GroupCart(
        join_code=code,
        host_user_id=host.id,
        restaurant_id=restaurant.id,
        status="OPEN",
    )
    db.add(group)
    db.commit()
    db.refresh(group)
    return serialize_group_cart(db, group, viewer=host)


def get_group_by_code(db: Session, join_code: str) -> GroupCart:
    group = db.scalar(select(GroupCart).where(GroupCart.join_code == join_code.strip().upper()))
    if group is None:
        raise GroupCartError(f"Group order '{join_code}' not found.")
    return group


def serialize_group_cart(db: Session, group: GroupCart, *, viewer: User | None = None) -> dict:
    restaurant = db.get(Restaurant, group.restaurant_id)
    host = db.get(User, group.host_user_id)

    items_out = []
    by_member: dict[str, dict] = defaultdict(lambda: {"member_name": "", "subtotal": 0.0, "items": []})
    allergen_union: set[str] = set()
    strictest_diet = host.diet if host else "nonveg"
    total = 0.0
    total_qty = 0

    if host and host.allergens:
        allergen_union.update(a.lower() for a in host.allergens)

    for item in group.items:
        dish = db.get(Dish, item.dish_id)
        if dish is None:
            continue
        line_total = round(item.unit_price * item.quantity, 2)
        total += line_total
        total_qty += item.quantity
        if item.member_allergens:
            allergen_union.update(a.lower() for a in item.member_allergens)
        if DIET_STRICTNESS.get(item.member_diet, 0) > DIET_STRICTNESS.get(strictest_diet, 0):
            strictest_diet = item.member_diet

        entry = {
            "id": item.id,
            "member_name": item.member_name,
            "member_diet": item.member_diet,
            "member_allergens": item.member_allergens or [],
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": round(item.unit_price, 2),
            "line_total": line_total,
        }
        items_out.append(entry)
        bucket = by_member[item.member_name]
        bucket["member_name"] = item.member_name
        bucket["subtotal"] = round(bucket["subtotal"] + line_total, 2)
        bucket["items"].append(entry)

    return {
        "join_code": group.join_code,
        "status": group.status,
        "is_host": bool(viewer and viewer.id == group.host_user_id),
        "host_name": host.name if host else "Host",
        "restaurant_id": restaurant.id if restaurant else group.restaurant_id,
        "restaurant_name": restaurant.name if restaurant else group.restaurant_id,
        "is_open": is_restaurant_open_now(restaurant) if restaurant else False,
        "strictest_diet": strictest_diet,
        "allergen_union": sorted(allergen_union),
        "item_count": total_qty,
        "total_amount": round(total, 2),
        "members": list(by_member.values()),
        "items": items_out,
    }


def add_group_item(
    db: Session,
    *,
    join_code: str,
    member_name: str,
    dish_id: str,
    quantity: int,
    member_diet: str = "nonveg",
    member_allergens: list[str] | None = None,
) -> dict:
    group = get_group_by_code(db, join_code)
    if group.status != "OPEN":
        raise GroupCartError("This group order has already been locked/ordered.")
    if quantity < 1 or quantity > 25:
        raise GroupCartError("Quantity must be between 1 and 25.")

    restaurant = db.get(Restaurant, group.restaurant_id)
    if restaurant is None or not is_restaurant_open_now(restaurant):
        raise GroupCartError(closed_reason(restaurant) if restaurant else "Restaurant not found.")

    dish = db.get(Dish, dish_id)
    if dish is None or dish.restaurant_id != group.restaurant_id:
        raise GroupCartError("Dish must belong to the group order's restaurant.")

    normalized_allergens = sorted({a.strip().lower() for a in (member_allergens or []) if a and a.strip()})
    safety = evaluate_dish_safety(dish, diet_override=member_diet, allergens_override=normalized_allergens)
    if not safety.is_safe:
        raise GroupCartError(f"Blocked by safety check ({safety.status}): {' '.join(safety.reasons)}")

    db.add(
        GroupCartItem(
            group_cart_id=group.id,
            member_name=member_name.strip()[:80],
            member_diet=member_diet.strip().lower(),
            member_allergens=normalized_allergens,
            dish_id=dish.id,
            quantity=quantity,
            unit_price=dish.price,
        )
    )
    db.commit()
    db.refresh(group)
    return serialize_group_cart(db, group)


def remove_group_item(db: Session, *, join_code: str, item_id: int) -> dict:
    group = get_group_by_code(db, join_code)
    if group.status != "OPEN":
        raise GroupCartError("This group order has already been locked/ordered.")
    item = db.get(GroupCartItem, item_id)
    if item is None or item.group_cart_id != group.id:
        raise GroupCartError("Item not found in this group order.")
    db.delete(item)
    db.commit()
    db.refresh(group)
    return serialize_group_cart(db, group)


def checkout_group_to_preview(db: Session, host: User, *, join_code: str) -> OrderPreviewResponse:
    """Host-only: merge group items into host cart and run standard preview_order with confirmation_id."""
    group = get_group_by_code(db, join_code)
    if group.host_user_id != host.id:
        raise GroupCartError("Only the group host can merge and preview the group order.")
    if not group.items:
        raise GroupCartError("Group cart is empty. Ask friends to add dishes first.")

    clear_cart(db, host)
    cart = get_or_create_cart(db, host)
    cart.restaurant_id = group.restaurant_id

    merged_qty: dict[str, tuple[int, float]] = {}
    for item in group.items:
        prev_qty, _ = merged_qty.get(item.dish_id, (0, item.unit_price))
        merged_qty[item.dish_id] = (prev_qty + item.quantity, item.unit_price)

    for did, (qty, price) in merged_qty.items():
        db.add(CartItem(cart_id=cart.id, dish_id=did, quantity=qty, unit_price=price))

    db.flush()
    preview = preview_order(db, host)
    group.status = "MERGED"
    db.commit()
    return preview
