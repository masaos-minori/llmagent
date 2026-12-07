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
from dataclasses import dataclass
from pathlib import Path
from typing import Any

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
DEFAULT_FREE_DISK_WARNING_PERCENT = 20.0
DEFAULT_FREE_DISK_CRITICAL_PERCENT = 5.0
DEFAULT_STORE_SIZE_WARNING_MB = 1024
DEFAULT_STORE_SIZE_CRITICAL_MB = 4096
DEFAULT_WAL_SIZE_WARNING_MB = 64
DEFAULT_WAL_SIZE_CRITICAL_MB = 256

_KEYS = frozenset(
    {
        "store_path",
        "max_frame_bytes",
        "queue_bound",
        "request_timeout_seconds",
        "allowed_uids",
        "retention_days",
        "batch_rows",
        "startup_verify_events",
        "maintenance_allowed_uids",
        "sampling_interval_seconds",
        "free_disk_warning_percent",
        "free_disk_critical_percent",
        "store_size_warning_mb",
        "store_size_critical_mb",
        "wal_size_warning_mb",
        "wal_size_critical_mb",
    }
)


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
    free_disk_warning_percent: float = DEFAULT_FREE_DISK_WARNING_PERCENT
    free_disk_critical_percent: float = DEFAULT_FREE_DISK_CRITICAL_PERCENT
    store_size_warning_mb: int = DEFAULT_STORE_SIZE_WARNING_MB
    store_size_critical_mb: int = DEFAULT_STORE_SIZE_CRITICAL_MB
    wal_size_warning_mb: int = DEFAULT_WAL_SIZE_WARNING_MB
    wal_size_critical_mb: int = DEFAULT_WAL_SIZE_CRITICAL_MB


def _positive_int(key: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise WriterConfigError(f"{key} must be a positive integer")
    return value


def _positive_number(key: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise WriterConfigError(f"{key} must be a positive number")
    return float(value)


def _percent(key: str, value: Any) -> float:
    """Refuse a percentage outside the open interval 0 to 100 (AC-2, fail closed).

    A value of 0 or 100 would silently mean "never" or "always", so neither is accepted.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise WriterConfigError(f"{key} must be a percentage between 0 and 100")
    percent = float(value)
    if not 0.0 < percent < 100.0:
        raise WriterConfigError(f"{key} must be a percentage between 0 and 100")
    return percent


def _check_pair(
    pair: str, warning: float, critical: float, *, high_water: bool
) -> None:
    """Refuse a threshold pair that contradicts the severity direction (AC-2).

    A size worsens as the value rises, so warning must sit below critical; free space
    worsens as the value falls, so warning must sit above critical. A swapped pair would
    produce a state that never fires, so it is refused at load time.
    """
    if high_water and warning >= critical:
        raise WriterConfigError(f"{pair} pair must have warning below critical")
    if not high_water and warning <= critical:
        raise WriterConfigError(f"{pair} pair must have warning above critical")


def _uids(key: str, value: Any) -> tuple[int, ...]:
    if not isinstance(value, list):
        raise WriterConfigError(f"{key} must be a list of integers")
    for uid in value:
        if isinstance(uid, bool) or not isinstance(uid, int) or uid < 0:
            raise WriterConfigError(f"{key} must hold non-negative integers")
    return tuple(value)


def load_writer_config(path: Path | str | None = None) -> WriterConfig:
    """Load and validate the Writer configuration.

    The path is the argument, then `AUDIT_WRITER_CONFIG_PATH`, then the default.
    """
    resolved = Path(path or os.environ.get(CONFIG_ENV_VAR) or DEFAULT_CONFIG_PATH)
    try:
        raw = tomllib.loads(resolved.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise WriterConfigError("Writer configuration file not found") from exc
    except tomllib.TOMLDecodeError as exc:
        raise WriterConfigError("Writer configuration is not valid TOML") from exc
    unknown = set(raw) - _KEYS
    if unknown:
        raise WriterConfigError(f"unknown configuration keys: {sorted(unknown)}")
    defaults = WriterConfig()
    store_path = raw.get("store_path", defaults.store_path)
    if not isinstance(store_path, str) or not store_path:
        raise WriterConfigError("store_path must be a non-empty string")
    interval = _positive_number(
        "sampling_interval_seconds",
        raw.get("sampling_interval_seconds", defaults.sampling_interval_seconds),
    )
    free_warning = _percent(
        "free_disk_warning_percent",
        raw.get("free_disk_warning_percent", defaults.free_disk_warning_percent),
    )
    free_critical = _percent(
        "free_disk_critical_percent",
        raw.get("free_disk_critical_percent", defaults.free_disk_critical_percent),
    )
    store_warning = _positive_int(
        "store_size_warning_mb",
        raw.get("store_size_warning_mb", defaults.store_size_warning_mb),
    )
    store_critical = _positive_int(
        "store_size_critical_mb",
        raw.get("store_size_critical_mb", defaults.store_size_critical_mb),
    )
    wal_warning = _positive_int(
        "wal_size_warning_mb",
        raw.get("wal_size_warning_mb", defaults.wal_size_warning_mb),
    )
    wal_critical = _positive_int(
        "wal_size_critical_mb",
        raw.get("wal_size_critical_mb", defaults.wal_size_critical_mb),
    )
    _check_pair("free_disk", free_warning, free_critical, high_water=False)
    _check_pair("store_size", store_warning, store_critical, high_water=True)
    _check_pair("wal_size", wal_warning, wal_critical, high_water=True)
    return WriterConfig(
        store_path=store_path,
        max_frame_bytes=_positive_int(
            "max_frame_bytes", raw.get("max_frame_bytes", defaults.max_frame_bytes)
        ),
        queue_bound=_positive_int(
            "queue_bound", raw.get("queue_bound", defaults.queue_bound)
        ),
        request_timeout_seconds=_positive_number(
            "request_timeout_seconds",
            raw.get("request_timeout_seconds", defaults.request_timeout_seconds),
        ),
        allowed_uids=_uids(
            "allowed_uids", raw.get("allowed_uids", list(defaults.allowed_uids))
        ),
        retention_days=_positive_int(
            "retention_days", raw.get("retention_days", defaults.retention_days)
        ),
        batch_rows=_positive_int(
            "batch_rows", raw.get("batch_rows", defaults.batch_rows)
        ),
        startup_verify_events=_positive_int(
            "startup_verify_events",
            raw.get("startup_verify_events", defaults.startup_verify_events),
        ),
        maintenance_allowed_uids=_uids(
            "maintenance_allowed_uids",
            raw.get(
                "maintenance_allowed_uids", list(defaults.maintenance_allowed_uids)
            ),
        ),
        sampling_interval_seconds=interval,
        free_disk_warning_percent=free_warning,
        free_disk_critical_percent=free_critical,
        store_size_warning_mb=store_warning,
        store_size_critical_mb=store_critical,
        wal_size_warning_mb=wal_warning,
        wal_size_critical_mb=wal_critical,
    )


def effective_uids(uids: tuple[int, ...]) -> frozenset[int]:
    """The uids as configured, or the Writer's own effective uid when none are set.

    Both allow-lists use this one rule, so the maintenance list cannot be resolved by a
    different policy than the runtime list.
    """
    return frozenset(uids) or frozenset({os.geteuid()})


def effective_allowed_uids(config: WriterConfig) -> frozenset[int]:
    """The runtime allow-list, resolved from its configured list."""
    return effective_uids(config.allowed_uids)
