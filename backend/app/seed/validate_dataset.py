"""Validate the imported Twiggy Genie dataset directly against the database."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from sqlalchemy import func, select

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal, init_db  # noqa: E402
from app.models.dish import Dish  # noqa: E402
from app.models.restaurant import Restaurant  # noqa: E402


def validate_database() -> dict:
    init_db()
    with SessionLocal() as db:
        restaurant_count = db.scalar(select(func.count(Restaurant.id))) or 0
        dish_count = db.scalar(select(func.count(Dish.id))) or 0
        cities = sorted(c for c in db.scalars(select(Restaurant.city).distinct()).all() if c)

        orphan_dishes = db.scalar(
            select(func.count(Dish.id)).where(~Dish.restaurant_id.in_(select(Restaurant.id)))
        ) or 0
        null_allergens = db.scalar(select(func.count(Dish.id)).where(Dish.allergens.is_(None))) or 0
        null_ingredients = db.scalar(select(func.count(Dish.id)).where(Dish.ingredients.is_(None))) or 0
        null_diet = db.scalar(select(func.count(Dish.id)).where(Dish.dietary_type.is_(None))) or 0

    intents_matches = list((PROJECT_ROOT / "data" / "original").rglob("intents.json")) if (PROJECT_ROOT / "data" / "original").exists() else []
    intents_path = intents_matches[0] if intents_matches else None
    intents_count = 0
    if intents_path and intents_path.exists():
        raw = json.loads(intents_path.read_text(encoding="utf-8"))
        intents_count = len(raw) if isinstance(raw, list) else len(raw.get("intents", []))

    checks = {
        "has_120_restaurants": restaurant_count == 120,
        "has_3000_dishes": dish_count == 3000,
        "has_6_cities": len(cities) == 6,
        "has_40_intents": intents_count == 40,
        "zero_orphan_dishes": orphan_dishes == 0,
    }

    return {
        "all_official_checks_passed": all(checks.values()),
        "checks": checks,
        "restaurant_count": restaurant_count,
        "dish_count": dish_count,
        "city_count": len(cities),
        "cities": cities,
        "intents_count": intents_count,
        "orphan_dishes": orphan_dishes,
        "data_quality": {
            "dishes_with_unknown_allergens": null_allergens,
            "dishes_with_unknown_ingredients": null_ingredients,
            "dishes_with_unknown_dietary_type": null_diet,
        },
    }


def main() -> None:
    result = validate_database()
    print(json.dumps(result, indent=2))
    if not result["all_official_checks_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
