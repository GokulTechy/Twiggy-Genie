"""Tests for restaurant search and menu retrieval."""

from tests.conftest import issue_token


def test_search_restaurants_and_open_filter(client):
    token = issue_token(client, diet="veg", city="Chennai")
    headers = {"Authorization": f"Bearer {token}"}

    all_res = client.get("/api/restaurants", headers=headers).json()
    assert all_res["count"] >= 2

    open_res = client.get("/api/restaurants?open_only=true", headers=headers).json()
    assert all(r["is_open"] for r in open_res["restaurants"])
    assert all(r["id"] != "TEST_R_CLOSED_1" for r in open_res["restaurants"])
