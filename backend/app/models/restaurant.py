"""Restaurant model preserving official dataset IDs and metadata."""

from sqlalchemy import JSON, Boolean, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    cuisine: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    rating: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    avg_price: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    opening_hours: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_open: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    travel_time_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    delivery_fee: Mapped[float | None] = mapped_column(Float, nullable=True)
    delivery_information: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    dietary_options: Mapped[list | None] = mapped_column(JSON, nullable=True)
    raw_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    dishes: Mapped[list["Dish"]] = relationship("Dish", back_populates="restaurant", cascade="all, delete-orphan")
