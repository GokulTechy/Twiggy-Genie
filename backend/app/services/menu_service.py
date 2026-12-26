"""Menu retrieval service enforcing dietary and allergen safety transparency."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dish import Dish
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.dish import DishResponse, DishSafetyInfo, MenuResponse
from app.services.dietary_service import evaluate_dish_safety
from app.services.hours_service import is_restaurant_open_now


class NotFoundError(ValueError):
    """Raised when a requested restaurant or dish does not exist."""


def get_menu(
    db: Session,
    *,
    restaurant_id: str,
    user: User | None = None,
    include_restricted: bool = False,
) -> MenuResponse:
    """Retrieve a restaurant's menu annotated with safety evaluations."""
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise NotFoundError(f"Restaurant '{restaurant_id}' not found.")

    dishes = list(
        db.scalars(
            select(Dish).where(Dish.restaurant_id == restaurant_id).order_by(Dish.category.asc().nullslast(), Dish.name.asc())
        ).all()
    )

    visible_dishes: list[DishResponse] = []
    excluded_count = 0
    unverified_warnings: list[str] = []

    for dish in dishes:
        safety = evaluate_dish_safety(dish, user)
        if not safety.is_safe and not include_restricted:
            excluded_count += 1
            if safety.status == "unverified":
                unverified_warnings.append(f"{dish.name}: {' '.join(safety.reasons)}")
            continue
        if safety.status == "unverified":
            unverified_warnings.append(f"{dish.name}: {' '.join(safety.reasons)}")

        visible_dishes.append(
            DishResponse(
                id=dish.id,
                restaurant_id=dish.restaurant_id,
                name=dish.name,
                description=dish.description,
                category=dish.category,
                price=dish.price,
                ingredients=dish.ingredients,
                dietary_type=dish.dietary_type,
                is_jain_friendly=dish.is_jain_friendly,
                allergens=dish.allergens,
                spice_level=(dish.raw_metadata or {}).get("spice_level") if isinstance(dish.raw_metadata, dict) else None,
                preparation_time_minutes=dish.preparation_time_minutes,
                is_available=dish.is_available,
                safety=DishSafetyInfo(is_safe=safety.is_safe, status=safety.status, reasons=safety.reasons),
            )
        )

    return MenuResponse(
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        city=restaurant.city,
        cuisine=restaurant.cuisine,
        is_open=is_restaurant_open_now(restaurant),
        opening_hours=restaurant.opening_hours,
        travel_time_minutes=restaurant.travel_time_minutes,
        dish_count=len(visible_dishes),
        dishes=visible_dishes,
        excluded_count=excluded_count,
        unverified_warnings=unverified_warnings[:10],
    )
