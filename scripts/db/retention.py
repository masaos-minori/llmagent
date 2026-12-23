#!/usr/bin/env python3
"""scripts/db/retention.py — the retention guard and the delete-by-age and delete-beyond-limit rules.

Leaf module shared by the retention callers: it imports no other db module.
"""

import time
from collections.abc import Callable, Sequence
from pathlib import Path


def retention_guard(value: int, key: str) -> bool:
    """Retention-limit guard shared by the delete helpers.

    Returns True when the rule is disabled (``value == 0``); a negative value
    raises a key-naming ValueError.
    """
    if value < 0:
        raise ValueError(f"'{key}' must be >= 0, got {value}")
    return value == 0


def delete_by_age(
    candidates: Sequence[Path],
    max_age_days: int,
    key: str,
    min_keep: int,
    delete: Callable[[Path], None],
) -> int:
    """Delete candidates older than max_age_days, newest-first order, never the
    newest `min_keep` ones; returns count deleted (0 if disabled).

    `max_age_days == 0` disables the rule; a negative value raises ValueError.
    """
    if retention_guard(max_age_days, key):
        return 0
    threshold = time.time() - max_age_days * 86400
    ordered = sorted(candidates, key=lambda p: p.stat().st_mtime, reverse=True)
    deleted = 0
    for path in ordered[min_keep:]:
        if path.stat().st_mtime < threshold:
            delete(path)
            deleted += 1
    return deleted


def delete_beyond_limit(
    candidates: Sequence[Path],
    max_files: int,
    key: str,
    delete: Callable[[Path], None],
) -> int:
    """Delete candidates beyond the max_files most-recent limit; returns count
    deleted.

    `max_files == 0` disables the rule; a negative value raises ValueError.
    """
    if retention_guard(max_files, key):
        return 0
    ordered = sorted(candidates, key=lambda p: p.stat().st_mtime, reverse=True)
    if len(ordered) <= max_files:
        return 0
    deleted = 0
    for path in ordered[max_files:]:
        delete(path)
        deleted += 1
    return deleted
