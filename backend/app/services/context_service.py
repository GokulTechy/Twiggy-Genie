"""Time-of-day (IST) and optional live Open-Meteo weather context for Genie suggestions (Bonus #3)."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from app.services.order_service import CITY_CENTERS
from app.services.restaurant_service import _normalize_city

IST = timezone(timedelta(hours=5, minutes=30))
_WEATHER_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_CACHE_TTL_SECONDS = 600.0

WMO_CODE_LABELS: dict[int, str] = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "foggy",
    48: "foggy",
    51: "light drizzle",
    53: "drizzle",
    55: "heavy drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    80: "rain showers",
    81: "moderate rain showers",
    82: "heavy rain showers",
    95: "thunderstorm",
}


def get_meal_slot(now_ist: datetime | None = None) -> tuple[str, str]:
    now = now_ist or datetime.now(IST)
    hour = now.hour
    if 6 <= hour < 11:
        return "breakfast", "Light, energizing breakfast dishes like idli, dosa, upma, or paratha."
    if 11 <= hour < 16:
        return "lunch", "Filling lunch combos, thalis, rice bowls, or biryani."
    if 16 <= hour < 19:
        return "evening snack", "Snacks, chaat, street food, or quick bites."
    if 19 <= hour < 23:
        return "dinner", "Hearty dinner mains, curries, tandoor, or noodles."
    return "late night", "Comforting, quick-to-prepare late-night bites."


def _weather_food_hint(temp_c: float | None, code: int | None) -> str:
    if code is not None and code >= 51:
        return "Rainy weather — suggest warm comfort food, hot snacks, chaat, or spicy curries."
    if temp_c is not None and temp_c >= 32:
        return "Hot weather — suggest lighter meals, refreshing desserts, or South Indian options."
    if temp_c is not None and temp_c <= 20:
        return "Cool weather — suggest warm, spicy, or hearty dishes."
    return "Pleasant weather — suggest dishes matching the user's mood and meal slot."


def fetch_city_weather(city: str | None) -> dict[str, Any] | None:
    normalized = (_normalize_city(city) or "Bengaluru").strip()
    coords = CITY_CENTERS.get(normalized.lower())
    if coords is None:
        return None

    now_ts = time.time()
    cached = _WEATHER_CACHE.get(normalized.lower())
    if cached and now_ts - cached[0] < _CACHE_TTL_SECONDS:
        return cached[1]

    lat, lng = coords
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lng}&current=temperature_2m,weather_code"
    )
    try:
        with httpx.Client(timeout=2.5) as client:
            resp = client.get(url)
            resp.raise_for_status()
            current = resp.json().get("current") or {}
            temp_c = current.get("temperature_2m")
            code = current.get("weather_code")
            condition = WMO_CODE_LABELS.get(code, "mild conditions") if isinstance(code, int) else "mild conditions"
            data = {
                "city": normalized,
                "temperature_c": temp_c,
                "weather_code": code,
                "condition": condition,
                "hint": _weather_food_hint(temp_c, code if isinstance(code, int) else None),
            }
            _WEATHER_CACHE[normalized.lower()] = (now_ts, data)
            return data
    except Exception:
        return None


def build_ambient_context(city: str | None = None) -> dict[str, Any]:
    now_ist = datetime.now(IST)
    meal_slot, meal_hint = get_meal_slot(now_ist)
    weather = fetch_city_weather(city)
    parts = [f"Local time: {now_ist.strftime('%H:%M IST')} ({meal_slot}). Meal hint: {meal_hint}"]
    if weather:
        parts.append(
            f"Weather in {weather['city']}: {weather['temperature_c']}°C, {weather['condition']}. {weather['hint']}"
        )
    return {
        "time_ist": now_ist.strftime("%H:%M IST"),
        "meal_slot": meal_slot,
        "meal_hint": meal_hint,
        "weather": weather,
        "prompt_summary": " ".join(parts),
    }
