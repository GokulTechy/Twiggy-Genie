"""Tests for cart rules: closed restaurant, consistency, totals."""

from tests.conftest import issue_token


def test_closed_restaurant_rejected(client):
    token = issue_token(client, diet="veg")
    headers = {"Authorization": f"Bearer {token}"}
    r = client.post("/api/cart/items", json={"dish_id": "TEST_D_CLOSED_1", "quantity": 1}, headers=headers)
    assert r.status_code == 400
    assert "closed" in r.json()["detail"].lower()


def test_single_restaurant_consistency(client):
    token = issue_token(client, diet="veg")
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post("/api/cart/items", json={"dish_id": "TEST_D_JAIN_1", "quantity": 1}, headers=headers).status_code == 200
    # Adding from different restaurant should fail
    r = client.post("/api/cart/items", json={"dish_id": "TEST_D_EXACT_2000", "quantity": 1}, headers=headers)
    assert r.status_code == 400
