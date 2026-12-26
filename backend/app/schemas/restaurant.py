"""Restaurant response schemas."""

from pydantic import BaseModel


class RestaurantSummary(BaseModel):
    id: str
    name: str
    description: str | None = None
    city: str
    cuisine: str
    rating: float | None = None
    avg_price: float | None = None
    opening_hours: str | None = None
    is_open: bool
    travel_time_minutes: int | None = None
    delivery_fee: float | None = None
    dietary_options: list[str] | None = None
    dish_count: int | None = None

    model_config = {"from_attributes": True}


class RestaurantSearchResponse(BaseModel):
    count: int
    restaurants: list[RestaurantSummary]
    applied_filters: dict
