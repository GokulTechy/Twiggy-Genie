"""Dish model preserving official dataset IDs, relationships, and safety metadata."""

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Dish(Base):
    __tablename__ = "dishes"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    price: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    ingredients: Mapped[list | None] = mapped_column(JSON, nullable=True)  # None means unknown!
    dietary_type: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)  # veg|jain|eggetarian|nonveg|None
    is_jain_friendly: Mapped[bool | None] = mapped_column(Boolean, nullable=True)  # None means unknown!
    allergens: Mapped[list | None] = mapped_column(JSON, nullable=True)  # None means unknown!
    preparation_time_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    raw_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    restaurant: Mapped["Restaurant"] = relationship("Restaurant", back_populates="dishes")
