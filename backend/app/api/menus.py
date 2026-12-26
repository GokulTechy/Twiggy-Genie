"""Menu retrieval endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.database import get_db
from app.models.user import User
from app.schemas.dish import MenuResponse
from app.services.menu_service import NotFoundError, get_menu

router = APIRouter(prefix="/api/restaurants", tags=["menus"])


@router.get("/{restaurant_id}/menu", response_model=MenuResponse)
def fetch_menu(
    restaurant_id: str,
    include_restricted: bool = Query(default=False),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> MenuResponse:
    try:
        return get_menu(
            db,
            restaurant_id=restaurant_id,
            user=user,
            include_restricted=include_restricted,
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
