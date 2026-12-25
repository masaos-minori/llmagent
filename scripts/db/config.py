#!/usr/bin/env python3
"""scripts/db/config.py

DbConfig dataclass and builder for SQLite database paths.

Separated from agent/config.py so that db/ layer modules can reference
database configuration without importing from agent/.
embed_url belongs to the embedding service layer (agent/config.py), not here; embedding_dims is
the store constant's dimension, carried so the startup comparison can read it from the typed config.
sqlite_vec_so is required for processes that read this configuration (the rag target
always needs it, even when the session vector mode is disabled); explicit-db_path
helpers may construct DbConfig with an empty value to skip the vec extension.
session_vector_enabled selects the session DDL and the sqlite-vec load for session.sqlite.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from shared.capacity_metrics import (
    METRIC_BACKUP_AGE,
    METRIC_DB_SIZE,
    METRIC_FREE_DISK,
    METRIC_GROWTH_RATE,
    METRIC_RETENTION_LAG,
    METRIC_WAL_SIZE,
    check_pair_direction,
)
from shared.config_utils import get_typed
from shared.vector_validation import get_embedding_dims

# The SQLite connection knobs every shipped configuration file (agent,
# rag_pipeline_mcp_server, ingester, crawler) states; the single source other
# layers import instead of restating.
DEFAULT_SQLITE_TIMEOUT: int = 30
DEFAULT_SQLITE_BUSY_TIMEOUT_MS: int = 30000


@dataclass(frozen=True)
class DbConfig:
    """Immutable configuration for the SQLite database."""

    rag_db_path: str
    session_db_path: str
    workflow_db_path: str = "/opt/llm/db/workflow.sqlite"
    sqlite_vec_so: str = ""  # empty skips the vec extension; build_db_config() rejects empty (explicit db_path helpers may keep it)
    sqlite_timeout: int = DEFAULT_SQLITE_TIMEOUT
    sqlite_busy_timeout_ms: int = DEFAULT_SQLITE_BUSY_TIMEOUT_MS
    # Vector schema mode of session.sqlite (ADR-008 DD-09, DD-24): True creates the
    # Episodic Vector table and loads sqlite-vec; False is the vector-disabled mode.
    # Independent of the runtime memory_embed_enabled setting.
    session_vector_enabled: bool = True
    # DB-side embedding dimension, populated from the store constant, never read from
    # a configuration file; the startup check compares it with the Memory-side key
    embedding_dims: int = 1024

    def __post_init__(self) -> None:
        """Validate all database paths and configuration values after initialization."""
        if not self.rag_db_path:
            raise ValueError("rag_db_path must not be empty")
        if not self.session_db_path:
            raise ValueError("session_db_path must not be empty")
        if not self.workflow_db_path:
            raise ValueError("workflow_db_path must not be empty")
        if self.sqlite_timeout < 1:
            raise ValueError(f"sqlite_timeout must be >= 1, got {self.sqlite_timeout}")
        if self.embedding_dims < 1:
            raise ValueError(f"embedding_dims must be >= 1, got {self.embedding_dims}")
        # DB files are created automatically by SQLite on first open;
        # validate that the parent directory exists rather than the file itself.
        for label, path_str in (
            ("rag_db_path", self.rag_db_path),
            ("session_db_path", self.session_db_path),
            ("workflow_db_path", self.workflow_db_path),
        ):
            parent = Path(path_str).parent
            if not parent.exists():
                raise ValueError(f"{label} parent directory does not exist: {parent}")


# Per-store capacity thresholds. Every field is `None`, which means unconfigured and
# assigns no level: this layer ships no numeric default, so values arrive only from the
# config files (capthr001 ships the eight interim pairs; `backup_age` and `retention_lag`
# stay unconfigured) and an unconfigured metric cannot force `critical` (REQ-006 keeps
# `backup_age` open).
# Unit is part of the field name, following the EventBus convention in
# `scripts/eventbus/config.py`.
@dataclass(frozen=True)
class CapacityThresholds:
    """Immutable capacity thresholds for one store."""

    db_size_warning_mb: int | None = None
    db_size_critical_mb: int | None = None
    wal_size_warning_mb: int | None = None
    wal_size_critical_mb: int | None = None
    free_disk_warning_mb: int | None = None
    free_disk_critical_mb: int | None = None
    growth_rate_warning_mb_per_hour: float | None = None
    growth_rate_critical_mb_per_hour: float | None = None
    backup_age_warning_days: float | None = None
    backup_age_critical_days: float | None = None
    retention_lag_warning_seconds: float | None = None
    retention_lag_critical_seconds: float | None = None

    def __post_init__(self) -> None:
        """Reject a severity-direction violation after initialization.

        The rule itself lives in `shared.capacity_metrics.check_pair_direction`, the single
        definition every layer reads (REQ-002); this method only applies it to the pair the
        instance carries. A pair with either side unconfigured is not checked.
        """
        for metric, warning_field, critical_field in CAPACITY_THRESHOLD_PAIRS:
            warning = getattr(self, warning_field)
            critical = getattr(self, critical_field)
            if warning is None or critical is None:
                continue
            check_pair_direction(metric, warning, critical)


# Metric plus its warning and critical field names, read by `__post_init__`, the builder,
# and the Agent field-registry validator.
CAPACITY_THRESHOLD_PAIRS: tuple[tuple[str, str, str], ...] = (
    (METRIC_DB_SIZE, "db_size_warning_mb", "db_size_critical_mb"),
    (METRIC_WAL_SIZE, "wal_size_warning_mb", "wal_size_critical_mb"),
    (METRIC_FREE_DISK, "free_disk_warning_mb", "free_disk_critical_mb"),
    (
        METRIC_GROWTH_RATE,
        "growth_rate_warning_mb_per_hour",
        "growth_rate_critical_mb_per_hour",
    ),
    (METRIC_BACKUP_AGE, "backup_age_warning_days", "backup_age_critical_days"),
    (
        METRIC_RETENTION_LAG,
        "retention_lag_warning_seconds",
        "retention_lag_critical_seconds",
    ),
)

# Declared type per capacity field, so the builder uses the existing `get_typed` accessor.
_THRESH_FIELD_RULES: dict[str, tuple[type, str]] = {
    field: (int, "an integer")
    for field in (
        "db_size_warning_mb",
        "db_size_critical_mb",
        "wal_size_warning_mb",
        "wal_size_critical_mb",
        "free_disk_warning_mb",
        "free_disk_critical_mb",
    )
}
_THRESH_FIELD_RULES.update(
    {
        "growth_rate_warning_mb_per_hour": (float, "a number"),
        "growth_rate_critical_mb_per_hour": (float, "a number"),
        "backup_age_warning_days": (float, "a number"),
        "backup_age_critical_days": (float, "a number"),
        "retention_lag_warning_seconds": (float, "a number"),
        "retention_lag_critical_seconds": (float, "a number"),
    }
)

# Store name to the configuration key that carries its file path. Only the three platform
# stores have a `DbConfig` path field; `mcp_dedup` and `mdq` carry their own `db_path` key in
# the file each owning process reads. Kept as a module-level mapping, not dataclass fields, so
# the `*_db_path` field pattern `tools/check_docs_consistency.py` uses to derive the SQLite
# database count is unchanged.
CAPACITY_STORE_PATH_KEYS: dict[str, str] = {
    "session": "session_db_path",
    "workflow": "workflow_db_path",
    "rag": "rag_db_path",
    "mcp_dedup": "db_path",
    "mdq": "db_path",
}


def build_capacity_thresholds(cfg: Mapping[str, Any]) -> CapacityThresholds:
    """Construct CapacityThresholds from the `capacity` table the owning process passes.

    This module does not load any configuration file; the caller that owns the file passes
    its `capacity` table. An absent key resolves to `None`, which is unconfigured. Raises
    ValueError on a wrong type or a severity-direction violation.
    """
    values = {
        field: get_typed(cfg, field, rule_type, label, default=None)
        for field, (rule_type, label) in _THRESH_FIELD_RULES.items()
    }
    return CapacityThresholds(**values)


_TIMESTAMP_FMT = "%Y%m%d_%H%M%S"


def format_timestamp() -> str:
    """Return UTC timestamp formatted as YYYYMMDD_HHMMSS."""
    return datetime.now(UTC).strftime(_TIMESTAMP_FMT)


def _reserve_candidate(candidate: Path) -> bool:
    """Atomically claim candidate as an empty 0-byte file; return success.

    The exclusive open (``O_CREAT | O_EXCL``) is the authoritative occupancy
    test: exactly one process can create a given name, and ``FileExistsError``
    means another process (or a non-file object) holds it. The ``exists``
    fast skip only avoids open attempts on clearly occupied names. Any other
    ``OSError`` propagates: a creation failure is not a name-collision signal.
    """
    if candidate.exists():
        return False
    try:
        os.close(os.open(candidate, os.O_CREAT | os.O_EXCL, 0o644))
    except FileExistsError:
        return False
    return True


def resolve_unique_path(path: Path, *, is_dir: bool = False) -> Path:
    """Return a collision-free variant of a generated file or directory path.

    Second-granularity generated names can collide when two runs land in the
    same second. A free file candidate is reserved by this call: it is created
    as an empty 0-byte file before being returned, so no other process can be
    given the same name. An occupied candidate gets a counter suffix on the
    stem (``{stem}_2{suffix}``, ``{stem}_3{suffix}``, ...); a reservation lost
    to a concurrent process continues the search, and a 0-byte file left by a
    crashed run still occupies its name. The search is capped at 10000
    candidates; pathological contention raises ``RuntimeError``. With
    ``is_dir=True`` the resolution stays check-only: the returned directory
    candidate is not created and directory creation stays with the caller.
    """
    if is_dir:
        if not path.exists():
            return path
        for n in range(2, 10002):
            candidate = path.with_name(f"{path.stem}_{n}{path.suffix}")
            if not candidate.exists():
                return candidate
        raise RuntimeError(
            f"resolve_unique_path: no free name for {path} within 10000 candidates"
        )
    if _reserve_candidate(path):
        return path
    for n in range(2, 10002):
        candidate = path.with_name(f"{path.stem}_{n}{path.suffix}")
        if _reserve_candidate(candidate):
            return candidate
    raise RuntimeError(
        f"resolve_unique_path: no free name for {path} within 10000 candidates"
    )


def build_db_config(cfg: Mapping[str, Any]) -> DbConfig:
    """Construct DbConfig from the configuration mapping supplied by the owning process.

    This module does not load any configuration file; the caller that owns the
    file passes its mapping. Raises ValueError if the mapping is malformed.
    """
    vec_so = cfg.get("sqlite_vec_so", "")
    if not isinstance(vec_so, str) or not vec_so.strip():
        raise ValueError(
            "sqlite_vec_so is empty or absent in the supplied configuration (required "
            "for processes that open rag.sqlite or session.sqlite; set the path of the "
            "sqlite-vec library)"
        )
    workflow_kwargs: dict[str, str] = (
        {"workflow_db_path": cfg["workflow_db_path"]}
        if "workflow_db_path" in cfg
        else {}
    )
    return DbConfig(
        rag_db_path=get_typed(cfg, "rag_db_path", str, "a string", default=""),
        session_db_path=get_typed(cfg, "session_db_path", str, "a string", default=""),
        sqlite_vec_so=vec_so,
        sqlite_timeout=get_typed(
            cfg, "sqlite_timeout", int, "an integer", default=DEFAULT_SQLITE_TIMEOUT
        ),
        sqlite_busy_timeout_ms=get_typed(
            cfg,
            "sqlite_busy_timeout_ms",
            int,
            "an integer",
            default=DEFAULT_SQLITE_BUSY_TIMEOUT_MS,
        ),
        session_vector_enabled=get_typed(
            cfg, "session_vector_enabled", bool, "a boolean", default=True
        ),
        embedding_dims=get_embedding_dims(),
        **workflow_kwargs,
    )
