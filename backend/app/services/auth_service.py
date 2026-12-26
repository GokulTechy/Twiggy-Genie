"""Authentication service: secure random tokens and hashed token storage."""

import hashlib
import hmac
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.user import User


def hash_token(raw_token: str) -> str:
    """Hash a raw bearer token using HMAC-SHA256 with the configured pepper."""
    pepper = get_settings().TOKEN_PEPPER.encode("utf-8")
    return hmac.new(pepper, raw_token.encode("utf-8"), hashlib.sha256).hexdigest()


def generate_secure_token(prefix: str = "twg_") -> str:
    """Generate a cryptographically secure URL-safe bearer token."""
    return f"{prefix}{secrets.token_urlsafe(32)}"


def create_eval_user(
    db: Session,
    *,
    diet: str,
    allergens: list[str],
    city: str | None = None,
    budget: float | None = None,
    name: str | None = None,
) -> tuple[User, str]:
    """Create a fresh user with a unique bearer token. Store only the token hash."""
    raw_token = generate_secure_token()
    token_hash = hash_token(raw_token)
    user = User(
        name=(name or "Guest User").strip()[:120],
        token_hash=token_hash,
        diet=diet.strip().lower(),
        allergens=sorted({a.strip().lower() for a in allergens if a and a.strip()}),
        city=city.strip() if city and city.strip() else None,
        budget=budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user, raw_token


def hash_password(password: str) -> str:
    """Hash a password with per-user random salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256$120000${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    if not stored_hash or not stored_hash.startswith("pbkdf2_sha256$"):
        return False
    try:
        _, iters_str, salt, expected_hex = stored_hash.split("$", 3)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iters_str))
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def signup_user(
    db: Session,
    *,
    name: str,
    email: str,
    password: str,
    address: str | None = None,
    diet: str = "veg",
    allergens: list[str] | None = None,
    city: str | None = None,
    budget: float | None = None,
) -> tuple[User, str]:
    normalized_email = email.strip().lower()
    if db.scalar(select(User).where(User.email == normalized_email)) is not None:
        raise ValueError("An account with this email already exists.")
    raw_token = generate_secure_token()
    user = User(
        name=name.strip()[:120],
        email=normalized_email,
        password_hash=hash_password(password),
        token_hash=hash_token(raw_token),
        address=address.strip() if address and address.strip() else None,
        diet=diet.strip().lower(),
        allergens=sorted({a.strip().lower() for a in (allergens or []) if a and a.strip()}),
        city=city.strip() if city and city.strip() else None,
        budget=budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user, raw_token


def login_user(db: Session, *, email: str, password: str) -> tuple[User, str]:
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(password, user.password_hash):
        raise ValueError("Invalid email or password.")
    raw_token = generate_secure_token()
    user.token_hash = hash_token(raw_token)
    db.commit()
    db.refresh(user)
    return user, raw_token


def update_user_profile(
    db: Session,
    user: User,
    *,
    name: str | None = None,
    address: str | None = None,
    diet: str | None = None,
    allergens: list[str] | None = None,
    city: str | None = None,
    budget: float | None = None,
) -> User:
    if name is not None:
        user.name = name.strip()[:120]
    if address is not None:
        user.address = address.strip() or None
    if diet is not None:
        user.diet = diet.strip().lower()
    if allergens is not None:
        user.allergens = sorted({a.strip().lower() for a in allergens if a and a.strip()})
    if city is not None:
        user.city = city.strip() or None
    if budget is not None:
        user.budget = budget
    db.commit()
    db.refresh(user)
    return user


def authenticate_bearer_token(db: Session, raw_token: str | None) -> User | None:
    """Resolve an authenticated User from a raw bearer token."""
    if not raw_token or not raw_token.strip():
        return None
    candidate_hash = hash_token(raw_token.strip())
    stmt = select(User).where(User.token_hash == candidate_hash)
    user = db.scalar(stmt)
    if user is None:
        return None
    if not hmac.compare_digest(user.token_hash, candidate_hash):
        return None
    return user
