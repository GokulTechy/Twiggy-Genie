"""Order preview, placement, tracking, and cancellation schemas."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.cart import CartItemResponse


class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    expires_at: datetime
    restaurant_id: str
    restaurant_name: str
    is_open: bool
    items: list[CartItemResponse]
    subtotal: float
    delivery_fee: float
    total_amount: float
    eta_minutes: int | None = None
    eta_note: str | None = None
    requires_high_value_confirmation: bool
    high_value_threshold: float
    restrictions_passed: bool
    warnings: list[str] = Field(default_factory=list)
    message: str


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(..., min_length=1, max_length=128)
    high_value_confirmed: bool = False
    delivery_address: str | None = Field(default=None, max_length=500)


class OrderItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    unit_price: float
    quantity: int
    line_total: float


class OrderResponse(BaseModel):
    order_id: str
    restaurant_id: str
    restaurant_name: str
    status: str
    status_flow: list[str]
    items: list[OrderItemResponse]
    subtotal: float
    delivery_fee: float
    total_amount: float
    eta_minutes: int | None = None
    eta_note: str | None = None
    delivery_address: str | None = None
    high_value_confirmed: bool = False
    can_cancel: bool
    created_at: datetime
    updated_at: datetime
