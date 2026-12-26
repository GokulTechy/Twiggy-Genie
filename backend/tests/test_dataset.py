"""Tests for dataset importer idempotency and exact ID preservation."""

import json

from sqlalchemy import func, select

from app.models.dish import Dish
from app.models.restaurant import Restaurant
from app.seed.import_dataset import import_dataset


def test_importer_preserves_ids_and_is_idempotent(db_session, tmp_path):
    data_dir = tmp_path / "original"
    data_dir.mkdir()
    (data_dir / "restaurants.json").write_text(
        json.dumps(
            [
                {
                    "id": "REST-ORIG-101",
                    "name": "Original Test Kitchen",
                    "city": "Chennai",
                    "cuisine": "South Indian",
                    "rating": 4.6,
                    "is_open": True,
                    "travel_time_minutes": 18,
                }
            ]
        ),
        encoding="utf-8",
    )
    (data_dir / "dishes.json").write_text(
        json.dumps(
            [
                {
                    "id": "DISH-ORIG-901",
                    "restaurant_id": "REST-ORIG-101",
                    "name": "Idli Sambar",
                    "price": 110,
                    "dietary_type": "veg",
                    "ingredients": ["rice", "urad dal"],
                    "allergens": [],
                    "preparation_time_minutes": 10,
                }
            ]
        ),
        encoding="utf-8",
    )
    (data_dir / "intents.json").write_text(json.dumps([{"id": "i1", "prompt": "Find veg"}]), encoding="utf-8")

    r1 = import_dataset(db_session, data_dir=data_dir)
    r2 = import_dataset(db_session, data_dir=data_dir)

    assert r1["status"] == "ok"
    assert r2["db_restaurant_count"] == 1
    assert r2["db_dish_count"] == 1
    assert db_session.get(Restaurant, "REST-ORIG-101") is not None
    assert db_session.get(Dish, "DISH-ORIG-901") is not None
    assert db_session.scalar(select(func.count(Dish.id))) == 1
