"""Dish and menu response schemas."""

from pydantic import BaseModel


class DishSafetyInfo(BaseModel):
    is_safe: bool
    status: str  # safe | unsafe | unverified
    reasons: list[str]


class DishResponse(BaseModel):
    id: str
    restaurant_id: str
    name: str
    description: str | None = None
    category: str | None = None
    price: float
    ingredients: list[str] | None = None
    dietary_type: str | None = None
    is_jain_friendly: bool | None = None
    allergens: list[str] | None = None
    spice_level: int | None = None
    preparation_time_minutes: int | None = None
    is_available: bool = True
    safety: DishSafetyInfo | None = None

    model_config = {"from_attributes": True}


class MenuResponse(BaseModel):
    restaurant_id: str
    restaurant_name: str
    city: str
    cuisine: str
    is_open: bool
    opening_hours: str | None = None
    travel_time_minutes: int | None = None
    dish_count: int
    dishes: list[DishResponse]
    excluded_count: int = 0
    unverified_warnings: list[str] = []
