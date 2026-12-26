"""Authenticated shopping cart endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.cart import AddToCartRequest, CartResponse, UpdateCartItemRequest
from app.services.cart_service import CartError, add_to_cart, clear_cart, serialize_cart, update_cart_item

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("", response_model=CartResponse)
def view_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> CartResponse:
    return serialize_cart(db, user)


@router.post("/items", response_model=CartResponse)
def add_item(
    payload: AddToCartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    try:
        return add_to_cart(db, user, dish_id=payload.dish_id, quantity=payload.quantity)
    except CartError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.patch("/items/{dish_id}", response_model=CartResponse)
def update_item(
    dish_id: str,
    payload: UpdateCartItemRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    try:
        return update_cart_item(db, user, dish_id=dish_id, quantity=payload.quantity)
    except CartError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("", response_model=CartResponse)
def empty_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> CartResponse:
    return clear_cart(db, user)
