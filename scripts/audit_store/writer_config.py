"""scripts/audit_store/writer_config.py — Configuration of the Audit Writer process.

The Writer reads its own file (`config/audit_writer.toml`); no client process reads it
and no client configuration file carries a store path key (ADR-018 INV-02). The socket
path is not a key: it is a shared constant (`audit_store.ipc_protocol`).

Unknown keys, wrong types and out-of-range values are refused with `WriterConfigError`
so a typo cannot silently weaken a limit. An empty allow-list means the Writer's own
effective uid only. The two allow-lists are separate: a peer allowed to append is not
allowed to purge.
"""

from __future__ import annotations

import os
import tomllib
from collections.abc import Callable
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

from shared.capacity_metrics import (
    HIGH_WATER,
    METRIC_DB_SIZE,
    METRIC_FREE_DISK,
    METRIC_WAL_SIZE,
    check_pair_direction,
    direction_for,
)

from audit_store.ipc_protocol import (
    DEFAULT_MAX_FRAME_BYTES,
    DEFAULT_REQUEST_TIMEOUT_SECONDS,
)

DEFAULT_CONFIG_PATH = "/opt/llm/config/audit_writer.toml"
CONFIG_ENV_VAR = "AUDIT_WRITER_CONFIG_PATH"
DEFAULT_STORE_PATH = "/opt/llm/db/audit.sqlite"
DEFAULT_QUEUE_BOUND = 256
DEFAULT_RETENTION_DAYS = 365
DEFAULT_BATCH_ROWS = 1000
DEFAULT_STARTUP_VERIFY_EVENTS = 100
DEFAULT_SAMPLING_INTERVAL_SECONDS = 10.0
DEFAULT_FREE_DISK_WARNING_MB = 4096
DEFAULT_FREE_DISK_CRITICAL_MB = 1024
DEFAULT_STORE_SIZE_WARNING_MB = 1024
DEFAULT_STORE_SIZE_CRITICAL_MB = 4096
DEFAULT_WAL_SIZE_WARNING_MB = 64
DEFAULT_WAL_SIZE_CRITICAL_MB = 256
# Recovery and read limits (REQ-009, owner decisions of 2026-12-08). Key names are this
# procedure's choice, pinned here; the values are the owner's.
DEFAULT_BACKUP_DIR = "/opt/llm/backups/audit"
DEFAULT_BACKUP_GENERATIONS = 10
DEFAULT_EXPORT_DIR = "/opt/llm/run/audit_exports"
DEFAULT_QUERY_ROW_CAP = 1000
DEFAULT_QUERY_MAX_PERIOD_DAYS = 90
# Second frame limit for the maintenance socket only. Amended from 524288 B on 2026-12-08
# during procedure 3: the full-cap query reply measures 651056 B at the realistic maximum
# row shape, which 524288 B cannot carry. `max_frame_bytes` stays the runtime limit.
DEFAULT_MAINTENANCE_FRAME_BYTES = 1048576

# The shared capacity metric each threshold pair is classified as, which fixes its direction.
_PAIR_METRICS = {
    "store_size": METRIC_DB_SIZE,
    "wal_size": METRIC_WAL_SIZE,
    "free_disk": METRIC_FREE_DISK,
}


class WriterConfigError(ValueError):
    """The Writer configuration file is missing or invalid."""


@dataclass(frozen=True)
class WriterConfig:
    """Validated Writer settings."""

    store_path: str = DEFAULT_STORE_PATH
    max_frame_bytes: int = DEFAULT_MAX_FRAME_BYTES
    queue_bound: int = DEFAULT_QUEUE_BOUND
    request_timeout_seconds: float = DEFAULT_REQUEST_TIMEOUT_SECONDS
    allowed_uids: tuple[int, ...] = ()
    retention_days: int = DEFAULT_RETENTION_DAYS
    batch_rows: int = DEFAULT_BATCH_ROWS
    startup_verify_events: int = DEFAULT_STARTUP_VERIFY_EVENTS
    maintenance_allowed_uids: tuple[int, ...] = ()
    sampling_interval_seconds: float = DEFAULT_SAMPLING_INTERVAL_SECONDS
    free_disk_warning_mb: int = DEFAULT_FREE_DISK_WARNING_MB
    free_disk_critical_mb: int = DEFAULT_FREE_DISK_CRITICAL_MB
    store_size_warning_mb: int = DEFAULT_STORE_SIZE_WARNING_MB
    store_size_critical_mb: int = DEFAULT_STORE_SIZE_CRITICAL_MB
    wal_size_warning_mb: int = DEFAULT_WAL_SIZE_WARNING_MB
    wal_size_critical_mb: int = DEFAULT_WAL_SIZE_CRITICAL_MB
    backup_dir: str = DEFAULT_BACKUP_DIR
    backup_generations: int = DEFAULT_BACKUP_GENERATIONS
    export_dir: str = DEFAULT_EXPORT_DIR
    query_row_cap: int = DEFAULT_QUERY_ROW_CAP
    query_max_period_days: int = DEFAULT_QUERY_MAX_PERIOD_DAYS
    maintenance_frame_bytes: int = DEFAULT_MAINTENANCE_FRAME_BYTES


# The accepted file keys are exactly the settings.
_KEYS = frozenset(field.name for field in fields(WriterConfig))


def _positive_int(key: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise WriterConfigError(f"{key} must be a positive integer")
    return value


def _positive_number(key: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise WriterConfigError(f"{key} must be a positive number")
    return float(value)


def _non_empty_str(key: str, value: object) -> str:
    if not isinstance(value, str) or not value:
        raise WriterConfigError(f"{key} must be a non-empty string")
    return value


def _check_pair(pair: str, warning: float, critical: float) -> None:
    """Refuse a threshold pair that contradicts the severity direction (AC-2).

    The direction comes from the shared capacity vocabulary: a size worsens as the value
    rises, so warning must sit below critical; free space worsens as the value falls, so
    warning must sit above critical. An equal pair is refused too, because its warning level
    could never fire.
    """
    metric = _PAIR_METRICS[pair]
    side = "below" if direction_for(metric) == HIGH_WATER else "above"
    message = f"{pair} pair must have warning {side} critical"
    try:
        check_pair_direction(metric, warning, critical)
    except ValueError as exc:
        raise WriterConfigError(message) from exc
    if warning == critical:
        raise WriterConfigError(message)


def _uids(key: str, value: object) -> tuple[int, ...]:
    if not isinstance(value, list):
        raise WriterConfigError(f"{key} must be a list of integers")
    for uid in value:
        if isinstance(uid, bool) or not isinstance(uid, int) or uid < 0:
            raise WriterConfigError(f"{key} must hold non-negative integers")
    return tuple(value)


def _read_toml(resolved: Path) -> dict[str, object]:
    try:
        raw = tomllib.loads(resolved.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise WriterConfigError("Writer configuration file not found") from exc
    except tomllib.TOMLDecodeError as exc:
        raise WriterConfigError("Writer configuration is not valid TOML") from exc
    unknown = set(raw) - _KEYS
    if unknown:
        raise WriterConfigError(f"unknown configuration keys: {sorted(unknown)}")
    return raw


def _read[T](raw: dict[str, object], key: str, check: Callable[[str, object], T]) -> T:
    """Validate one key's value, taking the `WriterConfig` default when it is absent."""
    default = getattr(WriterConfig, key)
    if isinstance(default, tuple):
        default = list(default)  # the file form of a uid list
    return check(key, raw.get(key, default))


def _read_thresholds(raw: dict[str, object]) -> dict[str, int]:
    """Read all six capacity thresholds, then refuse any contradicting pair."""
    pairs = ("free_disk", "store_size", "wal_size")
    values = {
        f"{pair}_{level}_mb": _read(raw, f"{pair}_{level}_mb", _positive_int)
        for pair in pairs
        for level in ("warning", "critical")
    }
    for pair in pairs:
        _check_pair(pair, values[f"{pair}_warning_mb"], values[f"{pair}_critical_mb"])
    return values


# The remaining keys, in the order they are validated.
_LIMIT_CHECKS: tuple[tuple[str, Callable[[str, object], object]], ...] = (
    ("max_frame_bytes", _positive_int),
    ("queue_bound", _positive_int),
    ("request_timeout_seconds", _positive_number),
    ("allowed_uids", _uids),
    ("retention_days", _positive_int),
    ("batch_rows", _positive_int),
    ("startup_verify_events", _positive_int),
    ("maintenance_allowed_uids", _uids),
    ("backup_generations", _positive_int),
    ("query_row_cap", _positive_int),
    ("query_max_period_days", _positive_int),
    ("maintenance_frame_bytes", _positive_int),
)


def load_writer_config(path: Path | str | None = None) -> WriterConfig:
    """Load and validate the Writer configuration.

    The path is the argument, then `AUDIT_WRITER_CONFIG_PATH`, then the default.
    """
    resolved = Path(path or os.environ.get(CONFIG_ENV_VAR) or DEFAULT_CONFIG_PATH)
    raw = _read_toml(resolved)
    values: dict[str, Any] = {
        "store_path": _read(raw, "store_path", _non_empty_str),
        "sampling_interval_seconds": _read(
            raw, "sampling_interval_seconds", _positive_number
        ),
        **_read_thresholds(raw),
    }
    # The two directories are operator paths read as strings; the loader does not create or
    # resolve them.
    for key in ("backup_dir", "export_dir"):
        values[key] = _read(raw, key, _non_empty_str)
    for key, check in _LIMIT_CHECKS:
        values[key] = _read(raw, key, check)
    return WriterConfig(**values)


def effective_uids(uids: tuple[int, ...]) -> frozenset[int]:
    """The uids as configured, or the Writer's own effective uid when none are set.

    Both allow-lists use this one rule, so the maintenance list cannot be resolved by a
    different policy than the runtime list.
    """
    return frozenset(uids) or frozenset({os.geteuid()})


def effective_allowed_uids(config: WriterConfig) -> frozenset[int]:
    """The runtime allow-list, resolved from its configured list."""
    return effective_uids(config.allowed_uids)
