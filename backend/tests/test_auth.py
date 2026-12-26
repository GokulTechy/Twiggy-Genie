"""Tests for authentication, token hashing, and user isolation."""

from sqlalchemy import select

from app.models.user import User
from app.services.auth_service import hash_token


def test_eval_token_hashes_storage(client, db_session):
    resp = client.post(
        "/api/eval/token",
        json={"diet": "jain", "allergens": ["Peanuts"], "city": "Chennai", "budget": 500},
    )
    assert resp.status_code == 200
    raw_token = resp.json()["token"]
    assert raw_token.startswith("twg_")

    user = db_session.scalar(select(User).where(User.token_hash == hash_token(raw_token)))
    assert user is not None
    assert user.token_hash != raw_token
    assert user.diet == "jain"
    assert user.allergens == ["peanuts"]


def test_missing_or_invalid_token_rejected(client):
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/cart", headers={"Authorization": "Bearer invalid_token"}).status_code == 401


def test_signup_login_profile_update(client):
    s = client.post(
        "/api/auth/signup",
        json={
            "name": "Priya",
            "email": "priya@example.com",
            "password": "securepassword123",
            "address": "42 Indiranagar, Bengaluru",
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Bengaluru",
            "budget": 400,
        },
    )
    assert s.status_code == 201, s.text
    assert s.json()["user"]["address"] == "42 Indiranagar, Bengaluru"

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/signup",
        json={"name": "Priya2", "email": "priya@example.com", "password": "securepassword123"},
    )
    assert dup.status_code == 400

    # Wrong password rejected
    bad = client.post("/api/auth/login", json={"email": "priya@example.com", "password": "wrongpassword"})
    assert bad.status_code == 401

    # Valid login issues fresh token
    ok = client.post("/api/auth/login", json={"email": "priya@example.com", "password": "securepassword123"})
    assert ok.status_code == 200
    tok = ok.json()["token"]
    upd = client.put(
        "/api/me",
        json={"address": "99 Koramangala, Bengaluru", "budget": 600},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert upd.status_code == 200
    assert upd.json()["address"] == "99 Koramangala, Bengaluru"
    assert upd.json()["budget"] == 600.0
