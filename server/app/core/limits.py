"""Slows down guessing. Counts are in memory, so the server must run as one process."""

import time
from collections import defaultdict, deque

from app.core.errors import ApiError

_hits: dict[str, deque[float]] = defaultdict(deque)


def _recent(key: str, seconds: int) -> deque[float]:
    hits = _hits[key]
    limit = time.monotonic() - seconds
    while hits and hits[0] < limit:
        hits.popleft()
    return hits


def check(key: str, limit: int, seconds: int) -> None:
    """Raises if `key` already has `limit` hits. Does not add one."""
    if len(_recent(key, seconds)) >= limit:
        raise ApiError("rate_limited", "Too many attempts. Please wait a few minutes and try again.", 429)


def hit(key: str) -> None:
    if len(_hits) > 50_000:
        limit = time.monotonic() - 3600
        for old in [k for k, v in _hits.items() if not v or v[-1] < limit]:
            del _hits[old]
    _hits[key].append(time.monotonic())


def limit(key: str, count: int, seconds: int) -> None:
    check(key, count, seconds)
    hit(key)
