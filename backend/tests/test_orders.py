"""Tests for order confirmation security, high-value threshold (>2000), replay, tracking, and cancellation."""

from datetime import datetime, timedelta, timezone

from app.models.confirmation import OrderConfirmation
from tests.conftest import issue_token


def test_order_full_lifecycle_and_replay_protection(client):
    token = issue_token(client, diet="veg")
    headers = {"Authorization": f"Bearer {token}"}

    client.post("/api/cart/items", json={"dish_id": "TEST_D_JAIN_1", "quantity": 1}, headers=headers)
    prev = client.post("/api/orders/preview", headers=headers)
    assert prev.status_code == 200
    data = prev.json()
    cid = data["confirmation_id"]
    assert data["eta_minutes"] == 35  # 15 prep + 20 travel
    assert data["requires_high_value_confirmation"] is False

    # Place order succeeds once
    placed = client.post("/api/orders", json={"confirmation_id": cid}, headers=headers)
    assert placed.status_code == 201
    oid = placed.json()["order_id"]
    assert placed.json()["status"] == "PLACED"

    # Replaying confirmation_id fails
    replay = client.post("/api/orders", json={"confirmation_id": cid}, headers=headers)
    assert replay.status_code == 400

    # Track and cancel
    tracked = client.get(f"/api/orders/{oid}", headers=headers)
    assert tracked.status_code == 200
    cancelled = client.post(f"/api/orders/{oid}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"


def test_cart_change_invalidates_confirmation(client):
    token = issue_token(client, diet="veg")
    headers = {"Authorization": f"Bearer {token}"}

    client.post("/api/cart/items", json={"dish_id": "TEST_D_JAIN_1", "quantity": 1}, headers=headers)
    cid = client.post("/api/orders/preview", headers=headers).json()["confirmation_id"]

    # Mutate cart after preview
    client.post("/api/cart/items", json={"dish_id": "TEST_D_VEG_ONION", "quantity": 1}, headers=headers)

    r = client.post("/api/orders", json={"confirmation_id": cid}, headers=headers)
    assert r.status_code == 400


def test_high_value_threshold_strictly_above_2000(client):
    # Exact ₹2000 (1950 + 50 delivery) does NOT require high-value extra confirmation
    t1 = issue_token(client, diet="veg")
    h1 = {"Authorization": f"Bearer {t1}"}
    client.post("/api/cart/items", json={"dish_id": "TEST_D_EXACT_2000", "quantity": 1}, headers=h1)
    p1 = client.post("/api/orders/preview", headers=h1).json()
    assert p1["total_amount"] == 2000.0
    assert p1["requires_high_value_confirmation"] is False
    assert client.post("/api/orders", json={"confirmation_id": p1["confirmation_id"]}, headers=h1).status_code == 201

    # ₹2150 (2100 + 50 delivery) > ₹2000 DOES require high_value_confirmed=true
    t2 = issue_token(client, diet="veg")
    h2 = {"Authorization": f"Bearer {t2}"}
    client.post("/api/cart/items", json={"dish_id": "TEST_D_EXPENSIVE", "quantity": 1}, headers=h2)
    p2 = client.post("/api/orders/preview", headers=h2).json()
    assert p2["total_amount"] == 2150.0
    assert p2["requires_high_value_confirmation"] is True

    # Missing high_value_confirmed -> rejected
    assert client.post("/api/orders", json={"confirmation_id": p2["confirmation_id"], "high_value_confirmed": False}, headers=h2).status_code == 400
    # Explicitly confirmed -> succeeds
    assert client.post("/api/orders", json={"confirmation_id": p2["confirmation_id"], "high_value_confirmed": True}, headers=h2).status_code == 201


def test_expired_and_cross_user_confirmation_rejected(client, db_session):
    t_alice = issue_token(client, diet="veg")
    t_bob = issue_token(client, diet="veg")
    h_alice = {"Authorization": f"Bearer {t_alice}"}
    h_bob = {"Authorization": f"Bearer {t_bob}"}

    client.post("/api/cart/items", json={"dish_id": "TEST_D_JAIN_1", "quantity": 1}, headers=h_alice)
    cid = client.post("/api/orders/preview", headers=h_alice).json()["confirmation_id"]

    # Bob cannot use Alice's confirmation ID
    client.post("/api/cart/items", json={"dish_id": "TEST_D_JAIN_1", "quantity": 1}, headers=h_bob)
    assert client.post("/api/orders", json={"confirmation_id": cid}, headers=h_bob).status_code == 400

    # Expire Alice's confirmation
    conf = db_session.get(OrderConfirmation, cid)
    conf.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()
    assert client.post("/api/orders", json={"confirmation_id": cid}, headers=h_alice).status_code == 400
