"""Group cart models for shareable collaborative food ordering (Bonus #4)."""

from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class GroupCart(Base):
    __tablename__ = "group_carts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    join_code: Mapped[str] = mapped_column(String(24), nullable=False, unique=True, index=True)
    host_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    restaurant_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="OPEN")  # OPEN | MERGED
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    restaurant: Mapped["Restaurant"] = relationship("Restaurant")
    items: Mapped[list["GroupCartItem"]] = relationship(
        "GroupCartItem", back_populates="group_cart", cascade="all, delete-orphan", order_by="GroupCartItem.id"
    )


class GroupCartItem(Base):
    __tablename__ = "group_cart_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    group_cart_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("group_carts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    member_name: Mapped[str] = mapped_column(String(80), nullable=False)
    member_diet: Mapped[str] = mapped_column(String(32), nullable=False, default="nonveg")
    member_allergens: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    dish_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("dishes.id", ondelete="CASCADE"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)

    group_cart: Mapped["GroupCart"] = relationship("GroupCart", back_populates="items")
    dish: Mapped["Dish"] = relationship("Dish")
