"""Restaurant discovery endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.database import get_db
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.restaurant import RestaurantSearchResponse
from app.services.restaurant_service import search_restaurants

router = APIRouter(prefix="/api/restaurants", tags=["restaurants"])


@router.get("", response_model=RestaurantSearchResponse)
def list_restaurants(
    query: str | None = Query(default=None),
    city: str | None = Query(default=None),
    cuisine: str | None = Query(default=None),
    diet: str | None = Query(default=None),
    budget: float | None = Query(default=None, gt=0),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    open_only: bool = Query(default=False),
    limit: int = Query(default=25, ge=1, le=100),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> RestaurantSearchResponse:
    """Search real imported restaurants."""
    return search_restaurants(
        db,
        user=user,
        query=query,
        city=city,
        cuisine=cuisine,
        diet=diet,
        budget=budget,
        min_rating=min_rating,
        open_only=open_only,
        limit=limit,
    )


@router.get("/cities", response_model=list[str])
def list_cities(db: Session = Depends(get_db)) -> list[str]:
    """Return distinct cities present in the imported dataset."""
    return sorted(c for c in db.scalars(select(Restaurant.city).distinct()).all() if c)
