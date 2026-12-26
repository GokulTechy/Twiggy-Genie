"""Group orders API endpoints (shared link collaborative cart, Bonus #4)."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.database import get_db
from app.models.user import User
from app.schemas.order import OrderPreviewResponse
from app.services.group_service import (
    GroupCartError,
    add_group_item,
    checkout_group_to_preview,
    create_group_cart,
    get_group_by_code,
    remove_group_item,
    serialize_group_cart,
)
from app.services.order_service import OrderError

router = APIRouter(prefix="/api/groups", tags=["groups"])


class CreateGroupRequest(BaseModel):
    restaurant_id: str = Field(..., min_length=1, max_length=128)


class AddGroupItemRequest(BaseModel):
    member_name: str = Field(..., min_length=1, max_length=80)
    dish_id: str = Field(..., min_length=1, max_length=128)
    quantity: int = Field(default=1, ge=1, le=25)
    member_diet: str = Field(default="nonveg")
    member_allergens: list[str] = Field(default_factory=list)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_group(
    payload: CreateGroupRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return create_group_cart(db, user, restaurant_id=payload.restaurant_id)
    except GroupCartError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{join_code}")
def get_group(
    join_code: str,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        group = get_group_by_code(db, join_code)
        return serialize_group_cart(db, group, viewer=user)
    except GroupCartError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{join_code}/items")
def add_item(join_code: str, payload: AddGroupItemRequest, db: Session = Depends(get_db)) -> dict:
    try:
        return add_group_item(
            db,
            join_code=join_code,
            member_name=payload.member_name,
            dish_id=payload.dish_id,
            quantity=payload.quantity,
            member_diet=payload.member_diet,
            member_allergens=payload.member_allergens,
        )
    except GroupCartError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/{join_code}/items/{item_id}")
def delete_item(join_code: str, item_id: int, db: Session = Depends(get_db)) -> dict:
    try:
        return remove_group_item(db, join_code=join_code, item_id=item_id)
    except GroupCartError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{join_code}/checkout", response_model=OrderPreviewResponse)
def checkout_group(
    join_code: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderPreviewResponse:
    try:
        return checkout_group_to_preview(db, user, join_code=join_code)
    except (GroupCartError, OrderError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
