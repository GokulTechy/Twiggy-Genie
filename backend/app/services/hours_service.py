"""Real-time IST operating-hours checker supporting overnight ranges like 18:00-02:00."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from app.models.restaurant import Restaurant

IST = timezone(timedelta(hours=5, minutes=30))
_HOURS_RE = re.compile(r"^\s*(\d{1,2}):(\d{2})\s*[-–—to]+\s*(\d{1,2}):(\d{2})\s*$", re.IGNORECASE)


def parse_hours_window(opening_hours: str | None) -> tuple[int, int] | None:
    """Return (start_minutes, end_minutes) from strings like '18:00-02:00' or '10:00-23:00'."""
    if not opening_hours:
        return None
    match = _HOURS_RE.match(opening_hours.strip())
    if not match:
        return None
    sh, sm, eh, em = (int(match.group(i)) for i in range(1, 5))
    if not (0 <= sh <= 24 and 0 <= sm < 60 and 0 <= eh <= 24 and 0 <= em < 60):
        return None
    return sh * 60 + sm, eh * 60 + em


def is_restaurant_open_now(restaurant: Restaurant, now_ist: datetime | None = None) -> bool:
    """True only if restaurant.is_open is True AND current IST time is inside opening_hours."""
    if not restaurant.is_open:
        return False
    window = parse_hours_window(restaurant.opening_hours)
    if window is None:
        return bool(restaurant.is_open)

    start_mins, end_mins = window
    now = now_ist or datetime.now(IST)
    current_mins = now.hour * 60 + now.minute

    if start_mins == end_mins:
        return True  # 24-hour window
    if start_mins < end_mins:
        # Same-day window, e.g. 10:00-23:00
        return start_mins <= current_mins < end_mins
    # Overnight window, e.g. 18:00-02:00
    return current_mins >= start_mins or current_mins < end_mins


def closed_reason(restaurant: Restaurant, now_ist: datetime | None = None) -> str:
    now = now_ist or datetime.now(IST)
    hours_text = f" (hours: {restaurant.opening_hours} IST)" if restaurant.opening_hours else ""
    return (
        f"Restaurant '{restaurant.name}' is currently closed at {now.strftime('%H:%M IST')}{hours_text} "
        "and cannot accept orders right now."
    )
