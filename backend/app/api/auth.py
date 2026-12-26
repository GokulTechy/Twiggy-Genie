"""Authentication, signup/login, profile, and evaluation token endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.user import (
    AuthResponse,
    EvalTokenRequest,
    EvalTokenResponse,
    LoginRequest,
    ProfileUpdateRequest,
    SignupRequest,
    UserProfileResponse,
)
from app.services.auth_service import create_eval_user, login_user, signup_user, update_user_profile

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Create a user account with email, password, address, and dietary profile."""
    try:
        user, raw_token = signup_user(
            db,
            name=payload.name,
            email=payload.email,
            password=payload.password,
            address=payload.address,
            diet=payload.diet,
            allergens=payload.allergens,
            city=payload.city,
            budget=payload.budget,
        )
        return AuthResponse(token=raw_token, user=UserProfileResponse.model_validate(user))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Authenticate with email/password and rotate a fresh Bearer token."""
    try:
        user, raw_token = login_user(db, email=payload.email, password=payload.password)
        return AuthResponse(token=raw_token, user=UserProfileResponse.model_validate(user))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.post("/eval/token", response_model=EvalTokenResponse)
def issue_eval_token(payload: EvalTokenRequest, db: Session = Depends(get_db)) -> EvalTokenResponse:
    """Create a fresh user profile and return its one-time secure Bearer token."""
    _, raw_token = create_eval_user(
        db,
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city,
        budget=payload.budget,
        name=payload.name,
    )
    return EvalTokenResponse(token=raw_token)


@router.get("/me", response_model=UserProfileResponse)
def get_me(user: User = Depends(get_current_user)) -> UserProfileResponse:
    """Return the authenticated user's profile."""
    return UserProfileResponse.model_validate(user)


@router.put("/me", response_model=UserProfileResponse)
def update_me(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Update the authenticated user's profile (address, diet, allergens, city, budget)."""
    updated = update_user_profile(
        db,
        user,
        name=payload.name,
        address=payload.address,
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city,
        budget=payload.budget,
    )
    return UserProfileResponse.model_validate(updated)
