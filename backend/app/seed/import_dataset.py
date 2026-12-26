"""Reusable, idempotent importer for the official twiggy_genie_v1.zip dataset.

Rules:
- Never invents replacement restaurant or dish records.
- Preserves original restaurant IDs, dish IDs, and relationships verbatim.
- Uses JSON as primary source (falls back to CSV if JSON absent). Never imports both to avoid duplicates.
- Protects against zip-slip path traversal during extraction.
- Safe to execute multiple times (idempotent upsert).
- Writes backend/app/seed/import_report.json with actual counts and any data-quality issues.
"""

from __future__ import annotations

import csv
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_ZIP_CANDIDATES = [
    PROJECT_ROOT / "twiggy_genie_v1.zip",
    PROJECT_ROOT / "data" / "twiggy_genie_v1.zip",
    BACKEND_DIR / "data" / "twiggy_genie_v1.zip",
]
ORIGINAL_DATA_DIR = PROJECT_ROOT / "data" / "original"
REPORT_PATH = Path(__file__).resolve().parent / "import_report.json"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal, init_db  # noqa: E402
from app.models.dish import Dish  # noqa: E402
from app.models.restaurant import Restaurant  # noqa: E402


def _pick(record: dict[str, Any], *keys: str, default: Any = None) -> Any:
    for key in keys:
        if key in record and record[key] not in (None, ""):
            return record[key]
    return default


def _parse_bool(value: Any, default: bool = True) -> bool | None:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in {"true", "1", "yes", "open", "y"}:
        return True
    if s in {"false", "0", "no", "closed", "n"}:
        return False
    return default


def _parse_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return None


def _parse_list(value: Any) -> list[str] | None:
    """Return None when unknown/missing — NEVER turn unknown into an empty safe list."""
    if value is None:
        return None
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped or stripped.lower() in {"unknown", "none", "null", "n/a", "na"}:
            return None
        if stripped.startswith("["):
            try:
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [str(v).strip() for v in parsed if str(v).strip()]
            except json.JSONDecodeError:
                pass
        delimiter = ";" if ";" in stripped else ","
        return [part.strip() for part in stripped.split(delimiter) if part.strip()]
    return None


def _normalize_diet(record: dict[str, Any]) -> str | None:
    raw = _pick(record, "dietary_type", "diet", "dietary", "food_type", "veg_type")
    if raw is not None:
        s = str(raw).strip().lower().replace("-", "").replace("_", "").replace(" ", "")
        if s in {"veg", "vegetarian", "pureveg"}:
            return "veg"
        if s in {"jain"}:
            return "jain"
        if s in {"egg", "eggetarian", "contains_egg", "containsegg"}:
            return "eggetarian"
        if s in {"nonveg", "nonvegetarian", "meat"}:
            return "nonveg"
    is_veg = record.get("is_veg")
    if is_veg is not None and is_veg != "":
        parsed = _parse_bool(is_veg, default=None)  # type: ignore[arg-type]
        if parsed is True:
            return "veg"
        if parsed is False:
            return "nonveg"
    return None


def _safe_extract_zip(zip_path: Path, dest_dir: Path) -> list[str]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    resolved_dest = dest_dir.resolve()
    extracted: list[str] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            target = (dest_dir / member.filename).resolve()
            if not str(target).startswith(str(resolved_dest)):
                raise ValueError(f"Unsafe zip member path detected: {member.filename}")
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src, open(target, "wb") as dst:
                dst.write(src.read())
            extracted.append(member.filename)
    return extracted


def _find_dataset_file(base_dir: Path, filename: str) -> Path | None:
    direct = base_dir / filename
    if direct.exists():
        return direct
    matches = list(base_dir.rglob(filename))
    return matches[0] if matches else None


def _load_records(base_dir: Path, stem: str) -> tuple[list[dict[str, Any]], str]:
    json_path = _find_dataset_file(base_dir, f"{stem}.json")
    if json_path:
        data = json.loads(json_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            # Support wrapper dicts like {"restaurants": [...]}
            data = data.get(stem) or next((v for v in data.values() if isinstance(v, list)), [])
        if not isinstance(data, list):
            raise ValueError(f"Expected list of records in {json_path}")
        return data, str(json_path.name)

    csv_path = _find_dataset_file(base_dir, f"{stem}.csv")
    if csv_path:
        with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f)), str(csv_path.name)

    raise FileNotFoundError(f"Could not find {stem}.json or {stem}.csv in {base_dir}")


def import_dataset(db: Session, data_dir: Path = ORIGINAL_DATA_DIR, zip_path: Path | None = None) -> dict[str, Any]:
    """Extract (if zip provided/found), validate, and idempotently import dataset into db."""
    extracted_files: list[str] = []
    source_zip: str | None = None

    if zip_path is None:
        for candidate in DEFAULT_ZIP_CANDIDATES:
            if candidate.exists():
                zip_path = candidate
                break

    if zip_path and zip_path.exists():
        source_zip = str(zip_path)
        extracted_files = _safe_extract_zip(zip_path, data_dir)

    if not data_dir.exists() or (
        _find_dataset_file(data_dir, "restaurants.json") is None
        and _find_dataset_file(data_dir, "restaurants.csv") is None
    ):
        report = {
            "status": "missing_dataset",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "message": (
                "Official dataset twiggy_genie_v1.zip was not found in the workspace. "
                "Place twiggy_genie_v1.zip in the project root or extract it to data/original/ "
                "and re-run: python backend/app/seed/import_dataset.py"
            ),
            "restaurants_imported": 0,
            "dishes_imported": 0,
            "intents_found": 0,
        }
        REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report

    raw_restaurants, rest_source = _load_records(data_dir, "restaurants")
    raw_dishes, dish_source = _load_records(data_dir, "dishes")
    intents_path = _find_dataset_file(data_dir, "intents.json")
    intents_count = 0
    if intents_path:
        intents_raw = json.loads(intents_path.read_text(encoding="utf-8"))
        intents_count = len(intents_raw) if isinstance(intents_raw, list) else len(intents_raw.get("intents", []))

    issues: list[str] = []
    seen_rest_ids: set[str] = set()
    dup_rest_ids: list[str] = []
    rest_imported = 0

    known_rest_keys = {
        "id", "restaurant_id", "name", "description", "city", "cuisine", "cuisines",
        "rating", "avg_price", "price_for_two", "cost_for_two", "average_cost",
        "opening_hours", "open_hours", "hours", "is_open", "open", "status",
        "travel_time_minutes", "travel_time", "delivery_time", "delivery_time_mins",
        "delivery_fee", "delivery_information", "dietary_options", "diet_options",
        "lat", "lng", "price_band",
    }

    for rec in raw_restaurants:
        rid = str(_pick(rec, "id", "restaurant_id", default="")).strip()
        name = str(_pick(rec, "name", default="")).strip()
        city = str(_pick(rec, "city", default="")).strip()
        cuisine_raw = _pick(rec, "cuisine", "cuisines", default="")
        cuisine = ", ".join(cuisine_raw) if isinstance(cuisine_raw, list) else str(cuisine_raw).strip()

        if not rid or not name or not city:
            issues.append(f"Skipped restaurant with missing required field(s): id={rid!r}, name={name!r}, city={city!r}")
            continue
        if rid in seen_rest_ids:
            dup_rest_ids.append(rid)
            continue
        seen_rest_ids.add(rid)

        is_open_raw = _pick(rec, "is_open", "open", "status")
        if isinstance(is_open_raw, str) and is_open_raw.strip().lower() == "closed":
            is_open = False
        elif isinstance(is_open_raw, str) and is_open_raw.strip().lower() == "open":
            is_open = True
        else:
            is_open = bool(_parse_bool(is_open_raw, default=True))

        extra = {k: v for k, v in rec.items() if k not in known_rest_keys}
        delivery_info = rec.get("delivery_information") if isinstance(rec.get("delivery_information"), dict) else {}
        if rec.get("lat") is not None:
            delivery_info["lat"] = _parse_float(rec.get("lat"))
        if rec.get("lng") is not None:
            delivery_info["lng"] = _parse_float(rec.get("lng"))
        if rec.get("price_band") is not None:
            delivery_info["price_band"] = _parse_int(rec.get("price_band"))

        payload = {
            "id": rid,
            "name": name,
            "description": _pick(rec, "description"),
            "city": city,
            "cuisine": cuisine or "Unknown",
            "rating": _parse_float(_pick(rec, "rating")),
            "avg_price": _parse_float(_pick(rec, "avg_price", "average_cost", "price_for_two", "cost_for_two")),
            "opening_hours": str(_pick(rec, "opening_hours", "open_hours", "hours", default="")).strip() or None,
            "is_open": is_open,
            "travel_time_minutes": _parse_int(
                _pick(rec, "travel_time_minutes", "travel_time", "delivery_time_mins", "delivery_time")
            ),
            "delivery_fee": _parse_float(_pick(rec, "delivery_fee")) or 0.0,
            "delivery_information": delivery_info or None,
            "dietary_options": _parse_list(_pick(rec, "dietary_options", "diet_options")),
            "raw_metadata": extra or None,
        }

        existing = db.get(Restaurant, rid)
        if existing:
            for k, v in payload.items():
                setattr(existing, k, v)
        else:
            db.add(Restaurant(**payload))
        rest_imported += 1

    db.flush()

    seen_dish_ids: set[str] = set()
    dup_dish_ids: list[str] = []
    invalid_fk_dishes: list[str] = []
    dish_imported = 0

    known_dish_keys = {
        "id", "dish_id", "restaurant_id", "name", "description", "category", "price",
        "ingredients", "dietary_type", "diet", "dietary", "food_type", "veg_type",
        "is_veg", "is_jain", "is_jain_friendly", "jain_friendly", "allergens",
        "preparation_time_minutes", "prep_time", "prep_time_mins", "preparation_time", "prep_minutes",
        "is_available", "available",
    }

    for rec in raw_dishes:
        did = str(_pick(rec, "id", "dish_id", default="")).strip()
        rid = str(_pick(rec, "restaurant_id", default="")).strip()
        name = str(_pick(rec, "name", default="")).strip()
        price = _parse_float(_pick(rec, "price"))

        if not did or not rid or not name or price is None:
            issues.append(f"Skipped dish with missing required field(s): id={did!r}, restaurant_id={rid!r}, name={name!r}, price={price!r}")
            continue
        if did in seen_dish_ids:
            dup_dish_ids.append(did)
            continue
        seen_dish_ids.add(did)
        if rid not in seen_rest_ids:
            invalid_fk_dishes.append(f"{did} -> {rid}")
            continue

        jain_raw = _pick(rec, "is_jain_friendly", "is_jain", "jain_friendly")
        is_jain = _parse_bool(jain_raw, default=None) if jain_raw is not None and jain_raw != "" else None  # type: ignore[arg-type]

        extra = {k: v for k, v in rec.items() if k not in known_dish_keys}
        payload = {
            "id": did,
            "restaurant_id": rid,
            "name": name,
            "description": _pick(rec, "description"),
            "category": str(_pick(rec, "category", default="")).strip() or None,
            "price": price,
            "ingredients": _parse_list(rec.get("ingredients")),
            "dietary_type": _normalize_diet(rec),
            "is_jain_friendly": is_jain,
            "allergens": _parse_list(rec.get("allergens")),
            "preparation_time_minutes": _parse_int(
                _pick(rec, "preparation_time_minutes", "prep_minutes", "prep_time_mins", "prep_time", "preparation_time")
            ),
            "is_available": bool(_parse_bool(_pick(rec, "is_available", "available"), default=True)),
            "raw_metadata": extra or None,
        }

        existing = db.get(Dish, did)
        if existing:
            for k, v in payload.items():
                setattr(existing, k, v)
        else:
            db.add(Dish(**payload))
        dish_imported += 1

    db.commit()

    db_rest_count = db.scalar(select(func.count(Restaurant.id))) or 0
    db_dish_count = db.scalar(select(func.count(Dish.id))) or 0
    cities = sorted(r for r in db.scalars(select(Restaurant.city).distinct()).all() if r)

    report = {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source_zip": source_zip,
        "extracted_files": extracted_files,
        "restaurants_source": rest_source,
        "dishes_source": dish_source,
        "restaurants_in_source": len(raw_restaurants),
        "dishes_in_source": len(raw_dishes),
        "restaurants_imported": rest_imported,
        "dishes_imported": dish_imported,
        "db_restaurant_count": db_rest_count,
        "db_dish_count": db_dish_count,
        "cities": cities,
        "city_count": len(cities),
        "intents_found": intents_count,
        "duplicate_restaurant_ids": dup_rest_ids,
        "duplicate_dish_ids": dup_dish_ids,
        "invalid_restaurant_references": invalid_fk_dishes,
        "issues": issues,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    init_db()
    with SessionLocal() as db:
        report = import_dataset(db)
    print(json.dumps(report, indent=2))
    if report.get("status") != "ok":
        sys.exit(2)


if __name__ == "__main__":
    main()
