from __future__ import annotations

from collections import Counter
from threading import Lock

_COUNTS: Counter[str] = Counter()
_LOCK = Lock()


def increment(metric: str, amount: int = 1) -> None:
    if amount <= 0:
        return
    with _LOCK:
        _COUNTS[metric] += amount


def get_count(metric: str) -> int:
    with _LOCK:
        return int(_COUNTS.get(metric, 0))


def snapshot() -> dict[str, int]:
    with _LOCK:
        return {k: int(v) for k, v in _COUNTS.items()}


def reset() -> None:
    with _LOCK:
        _COUNTS.clear()
