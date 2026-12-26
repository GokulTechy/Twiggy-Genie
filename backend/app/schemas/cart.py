"""Shopping cart schemas."""

from pydantic import BaseModel, Field


class AddToCartRequest(BaseModel):
    dish_id: str = Field(..., min_length=1, max_length=128)
    quantity: int = Field(default=1, ge=1, le=50)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(..., ge=0, le=50)


class CartItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: float
    line_total: float
    dietary_type: str | None = None
    safety_status: str = "safe"


class CartResponse(BaseModel):
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    is_open: bool | None = None
    items: list[CartItemResponse]
    item_count: int
    subtotal: float
    delivery_fee: float
    total_amount: float
