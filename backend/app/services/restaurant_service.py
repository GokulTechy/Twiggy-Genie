"""Restaurant search service using only real database records."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.dish import Dish
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.restaurant import RestaurantSearchResponse, RestaurantSummary
from app.services.dietary_service import evaluate_dish_safety
from app.services.hours_service import is_restaurant_open_now

CITY_ALIASES: dict[str, str] = {
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "bombay": "Mumbai",
    "madras": "Chennai",
    "new delhi": "Delhi",
    "ncr": "Delhi",
    "poona": "Pune",
    "hyd": "Hyderabad",
}


def _normalize_city(city: str | None) -> str | None:
    if not city or not city.strip():
        return None
    cleaned = city.strip()
    return CITY_ALIASES.get(cleaned.lower(), cleaned)


def search_restaurants(
    db: Session,
    *,
    user: User | None = None,
    query: str | None = None,
    city: str | None = None,
    cuisine: str | None = None,
    diet: str | None = None,
    budget: float | None = None,
    min_rating: float | None = None,
    open_only: bool = False,
    limit: int = 25,
) -> RestaurantSearchResponse:
    """Search real imported restaurants applying dietary/allergen filters server-side."""
    effective_city = _normalize_city(city) or _normalize_city(user.city if user else None)
    effective_diet = (diet.strip().lower() if diet and diet.strip() else (user.diet if user else None))
    effective_budget = budget if budget is not None else (user.budget if user else None)

    stmt = select(Restaurant)

    if query and query.strip():
        pattern = f"%{query.strip()}%"
        stmt = stmt.where(
            or_(
                Restaurant.name.ilike(pattern),
                Restaurant.cuisine.ilike(pattern),
                Restaurant.description.ilike(pattern),
            )
        )

    if effective_city:
        stmt = stmt.where(func.lower(Restaurant.city) == effective_city.lower())

    if cuisine and cuisine.strip():
        stmt = stmt.where(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))

    if min_rating is not None:
        stmt = stmt.where(Restaurant.rating.is_not(None), Restaurant.rating >= min_rating)

    if open_only:
        stmt = stmt.where(Restaurant.is_open.is_(True))

    stmt = order_stmt = stmt.order_by(Restaurant.rating.desc().nullslast(), Restaurant.name.asc())
    candidates = list(db.scalars(stmt).all())

    results: list[RestaurantSummary] = []
    for restaurant in candidates:
        currently_open = is_restaurant_open_now(restaurant)
        if open_only and not currently_open:
            continue

        dishes = list(db.scalars(select(Dish).where(Dish.restaurant_id == restaurant.id)).all())

        # Check budget against avg_price or minimum dish price
        if effective_budget is not None:
            min_price = min((d.price for d in dishes), default=None)
            price_ref = restaurant.avg_price if restaurant.avg_price is not None else min_price
            if price_ref is not None and price_ref > effective_budget:
                # Allow if at least one safe dish fits within budget
                fits = any(
                    d.price <= effective_budget
                    and (not effective_diet or evaluate_dish_safety(d, user, diet_override=effective_diet).is_safe)
                    for d in dishes
                )
                if not fits:
                    continue

        # If user has diet/allergen restrictions, ensure restaurant has safe dishes (when menu exists)
        if dishes and (effective_diet in {"veg", "jain", "eggetarian"} or (user and user.allergens)):
            safe_dishes = [
                d for d in dishes if evaluate_dish_safety(d, user, diet_override=effective_diet).is_safe
            ]
            if not safe_dishes:
                continue

        results.append(
            RestaurantSummary(
                id=restaurant.id,
                name=restaurant.name,
                description=restaurant.description,
                city=restaurant.city,
                cuisine=restaurant.cuisine,
                rating=restaurant.rating,
                avg_price=restaurant.avg_price,
                opening_hours=restaurant.opening_hours,
                is_open=currently_open,
                travel_time_minutes=restaurant.travel_time_minutes,
                delivery_fee=restaurant.delivery_fee,
                dietary_options=restaurant.dietary_options,
                dish_count=len(dishes),
            )
        )
        if len(results) >= max(1, min(limit, 100)):
            break

    # Sort open-now restaurants ahead of closed ones while preserving rating order
    results.sort(key=lambda r: (not r.is_open, -(r.rating or 0.0), r.name))

    return RestaurantSearchResponse(
        count=len(results),
        restaurants=results,
        applied_filters={
            "query": query,
            "city": effective_city,
            "cuisine": cuisine,
            "diet": effective_diet,
            "budget": effective_budget,
            "min_rating": min_rating,
            "open_only": open_only,
        },
    )
