"""Tests for strict backend dietary and allergen safety enforcement."""

from tests.conftest import issue_token


def test_jain_excludes_onion_garlic_and_unknown(client):
    token = issue_token(client, diet="jain")
    headers = {"Authorization": f"Bearer {token}"}

    menu = client.get("/api/restaurants/TEST_R_OPEN_1/menu", headers=headers).json()
    dish_ids = {d["id"] for d in menu["dishes"]}
    assert "TEST_D_JAIN_1" in dish_ids
    assert "TEST_D_VEG_ONION" not in dish_ids
    assert "TEST_D_EGG_1" not in dish_ids
    assert "TEST_D_NONVEG_1" not in dish_ids
    assert "TEST_D_UNKNOWN_1" not in dish_ids  # Unknown never treated as safe!

    # Direct cart addition of onion or unknown dish must fail
    assert client.post("/api/cart/items", json={"dish_id": "TEST_D_VEG_ONION", "quantity": 1}, headers=headers).status_code == 400
    assert client.post("/api/cart/items", json={"dish_id": "TEST_D_UNKNOWN_1", "quantity": 1}, headers=headers).status_code == 400


def test_allergen_blocks_matching_and_unknown(client):
    token = issue_token(client, diet="veg", allergens=["nuts"])
    headers = {"Authorization": f"Bearer {token}"}

    # TEST_D_JAIN_1 contains nuts/cashew -> blocked
    r = client.post("/api/cart/items", json={"dish_id": "TEST_D_JAIN_1", "quantity": 1}, headers=headers)
    assert r.status_code == 400
    # TEST_D_UNKNOWN_1 has null allergens -> blocked
    r2 = client.post("/api/cart/items", json={"dish_id": "TEST_D_UNKNOWN_1", "quantity": 1}, headers=headers)
    assert r2.status_code == 400
