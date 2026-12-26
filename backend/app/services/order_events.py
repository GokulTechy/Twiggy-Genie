"""Lightweight in-memory per-user SSE broadcaster for live order status updates (G3)."""

from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from typing import Any

_subscribers: dict[int, set[asyncio.Queue[str]]] = defaultdict(set)


def subscribe(user_id: int) -> asyncio.Queue[str]:
    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=100)
    _subscribers[user_id].add(queue)
    return queue


def unsubscribe(user_id: int, queue: asyncio.Queue[str]) -> None:
    if user_id in _subscribers:
        _subscribers[user_id].discard(queue)
        if not _subscribers[user_id]:
            _subscribers.pop(user_id, None)


def publish_order_event(user_id: int, event_payload: dict[str, Any]) -> None:
    """Thread-safe best-effort push of an order status event to all open user SSE streams."""
    queues = list(_subscribers.get(user_id, ()))
    if not queues:
        return
    data = json.dumps(event_payload, default=str)
    for q in queues:
        try:
            q.put_nowait(data)
        except asyncio.QueueFull:
            pass
