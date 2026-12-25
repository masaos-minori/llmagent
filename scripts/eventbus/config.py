"""scripts/eventbus/config.py"""

from __future__ import annotations

import hashlib
import json
import math
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from shared.config_loader import ConfigLoader
from shared.config_utils import resolve_env_ref

_DEFAULT_CONFIG_PATH = Path("/opt/llm/config/eventbus.toml")
_DEFAULT_SCHEMA_PATH = Path("/opt/llm/schemas/event_envelope.json")


def _load_config_from_path(path: Path) -> dict[str, Any]:
    """Load config from an arbitrary path using ConfigLoader's internal logic."""
    loader = ConfigLoader(config_dir=path.parent)
    return loader.load(path.name)


def get_config_path() -> Path:
    """Return the path to the Event Bus TOML configuration file."""
    return Path(os.environ.get("EVENTBUS_CONFIG_PATH", _DEFAULT_CONFIG_PATH))


def get_schema_path() -> Path:
    """Return the path to the Event Envelope JSON schema file."""
    return Path(os.environ.get("EVENTBUS_SCHEMA_PATH", _DEFAULT_SCHEMA_PATH))


def _is_public_host(host: str) -> bool:
    """Return True unless host is exactly the loopback address 127.0.0.1 or ::1."""
    return host not in ("127.0.0.1", "::1")


def authorized_pairs(
    consumer_authorization: dict[str, list[str]] | None,
) -> set[tuple[str, str]]:
    """Expand the authorization mapping into (consumer_id, topic) pairs.

    An empty mapping yields an empty set (deny-all), distinct from a missing key,
    which the principal-map build refuses when a consumer credential is configured.
    """
    return {
        (consumer_id, topic)
        for consumer_id, topics in (consumer_authorization or {}).items()
        for topic in topics
    }


def authorization_baseline_hash(cfg: EventBusConfig) -> str:
    """Return a SHA-256 hex digest over the canonical authorization pair set.

    The digest covers only the union of (consumer_id, topic) pairs derived from
    consumer_authorization, never the whole config. Pairs are canonically sorted
    before hashing, so the digest is invariant under any permutation of the
    mapping (AC-2).
    """
    canonical = json.dumps(sorted(authorized_pairs(cfg.consumer_authorization)))
    return hashlib.sha256(canonical.encode()).hexdigest()


# Numeric configuration fields, split by declared type. __post_init__ rejects a
# bool in any of them and a non-finite value in the float-typed ones; a new
# numeric field must be listed here (pinned by
# tests/eventbus/test_eventbus_config.py).
_NUMERIC_INT_FIELDS: tuple[str, ...] = (
    "port",
    "max_retry",
    "replay_batch_size",
    "subscriber_count",
    "slow_consumer_threshold",
    "subscriber_queue_maxsize",
    "backlog_health_threshold",
    "authz_max_ttl_seconds",
    "outbox_max_attempts",
    "outbox_backoff_base_seconds",
    "outbox_backoff_max_seconds",
    "retention_db_size_warning_mb",
    "retention_db_size_critical_mb",
    "retention_wal_size_warning_mb",
    "retention_wal_size_critical_mb",
    "retention_free_disk_warning_mb",
    "retention_free_disk_critical_mb",
)

_NUMERIC_FLOAT_FIELDS: tuple[str, ...] = (
    "sse_heartbeat_interval",
    "sse_idle_timeout",
    "authz_sweep_interval_seconds",
    "retention_interval_seconds",
    "retention_purge_lag_warning_seconds",
    "retention_purge_lag_critical_seconds",
)


# Accepted listen ports: the unprivileged range
_MIN_PORT = 1024
_MAX_PORT = 65535


@dataclass(frozen=True)
class EventBusConfig:
    """Immutable configuration for the Event Bus service.

    Validates port range, retry count, loopback-only binding, and cross-field
    relationships among operational thresholds.
    """

    port: int
    db_path: str
    storage_dir: str
    deadletter_dir: str
    max_retry: int
    replay_batch_size: int = 1000
    subscriber_count: int = 10
    host: str = "127.0.0.1"
    auth_token: str = field(default="", repr=False)
    # Per-role tokens (optional, for role-based access control).
    # When set, each token grants only its own role (e.g., publisher_token → PUBLISHER).
    # The shared auth_token and admin_token hold only the Operator, Monitoring, and Admin roles (no Consumer or Publisher role).
    # At least one per-role token must be configured when using role-based access control.
    publisher_token: str = field(default="", repr=False)
    consumer_token: str = field(default="", repr=False)
    operator_token: str = field(default="", repr=False)
    monitoring_token: str = field(default="", repr=False)
    admin_token: str = field(default="", repr=False)
    # One Consumer credential per consumer_id; each grants only that consumer's topics
    consumer_tokens: dict[str, str] = field(default_factory=dict, repr=False)
    # Per-consumer/topic authorization (optional, for fine-grained access control)
    consumer_authorization: dict[str, list[str]] | None = (
        None  # consumer_id -> [topics]
    )
    sse_heartbeat_interval: float = 30.0
    sse_idle_timeout: float = 60.0  # seconds without an event before /subscribe closes
    slow_consumer_threshold: int = 100
    subscriber_queue_maxsize: int = 1000
    backlog_health_threshold: int = 500
    # Authorization TTL bounds (ebauthgen001): max accepted ttl_seconds on
    # POST /admin/topics/authorization, and the interval of the TTL sweep loop.
    authz_max_ttl_seconds: int = 86400
    authz_sweep_interval_seconds: float = 60.0
    # DLQ outbox retry policy (dlqbox001): bounded attempts, exponential backoff clamped
    # at the max. Consumed by the outbox worker in eventbus.dlq.
    outbox_max_attempts: int = 5
    outbox_backoff_base_seconds: int = 30
    outbox_backoff_max_seconds: int = 900
    # Retention engine (adrr004): the maintenance task stays inert unless
    # retention_enabled is true. Units: MB for the three size pairs, seconds for
    # the interval and the purge-lag pair. Pairs are direction-aware: db size, WAL
    # size, and purge lag are high-water signals (warning < critical); free disk
    # is a low-free-disk signal (warning > critical — less free space is worse).
    retention_enabled: bool = False
    retention_interval_seconds: float = 3600.0
    retention_db_size_warning_mb: int = 256
    retention_db_size_critical_mb: int = 1024
    retention_wal_size_warning_mb: int = 64
    retention_wal_size_critical_mb: int = 256
    retention_free_disk_warning_mb: int = 512
    retention_free_disk_critical_mb: int = 128
    retention_purge_lag_warning_seconds: float = 86400.0
    retention_purge_lag_critical_seconds: float = 604800.0

    def __post_init__(self) -> None:
        self._check_numeric_types()
        self._check_network()
        self._check_delivery_limits()
        self._check_consumer_credentials()
        self._check_retention_thresholds()

    def _check_numeric_types(self) -> None:
        """Strict type gate for every numeric field."""
        # Strict type gate ahead of the range checks: bool is an int subclass, and
        # a non-finite float fails every '<' / '>' comparison below, so both would
        # otherwise surface as a misleading range or cross-field error. Messages
        # carry field names and numeric reprs only — never token material.
        for _field in _NUMERIC_INT_FIELDS:
            _value = getattr(self, _field)
            if isinstance(_value, bool):
                raise ValueError(f"{_field} must be int, got bool")
            # REQ-002 covers every numeric field: a float supplied directly to an
            # int-typed field is caught here instead of a range check that a
            # non-finite value silently passes.
            if isinstance(_value, float) and not math.isfinite(_value):
                raise ValueError(f"{_field} must be finite, got {_value!r}")
        for _field in _NUMERIC_FLOAT_FIELDS:
            _value = getattr(self, _field)
            if isinstance(_value, bool):
                raise ValueError(f"{_field} must be float, got bool")
            if not math.isfinite(_value):
                raise ValueError(f"{_field} must be finite, got {_value!r}")

    def _check_network(self) -> None:
        """Check the port, retry count, bind address, and shared token."""
        if not _MIN_PORT <= self.port <= _MAX_PORT:
            raise ValueError(f"port must be {_MIN_PORT}-{_MAX_PORT}, got {self.port}")
        if self.max_retry < 1:
            raise ValueError(f"max_retry must be >= 1, got {self.max_retry}")
        if _is_public_host(self.host):
            raise ValueError(
                f"Event Bus bound to non-loopback address {self.host}; "
                "only loopback addresses (127.0.0.1, ::1) are allowed."
            )
        if not self.auth_token:
            raise ValueError("auth_token is required but not configured")

    def _require_at_least_one(self, *names: str) -> None:
        """Refuse the first named limit that is below 1."""
        for name in names:
            value = getattr(self, name)
            if value < 1:
                raise ValueError(f"{name} must be >= 1, got {value}")

    def _check_delivery_limits(self) -> None:
        """Check the queue, outbox, authorization, and SSE limits."""
        if self.slow_consumer_threshold >= self.subscriber_queue_maxsize:
            raise ValueError(
                "slow_consumer_threshold must be less than subscriber_queue_maxsize"
            )
        if self.backlog_health_threshold > self.subscriber_queue_maxsize:
            raise ValueError(
                "backlog_health_threshold must be less than or equal to subscriber_queue_maxsize"
            )
        self._require_at_least_one("replay_batch_size", "outbox_max_attempts")
        self._require_at_least_one("outbox_backoff_base_seconds")
        if self.outbox_backoff_max_seconds < self.outbox_backoff_base_seconds:
            raise ValueError(
                "outbox_backoff_max_seconds must be >= outbox_backoff_base_seconds, "
                f"got {self.outbox_backoff_max_seconds}"
            )
        self._require_at_least_one("subscriber_count", "authz_max_ttl_seconds")
        if self.authz_sweep_interval_seconds < 1.0:
            raise ValueError(
                f"authz_sweep_interval_seconds must be >= 1.0, got {self.authz_sweep_interval_seconds}"
            )

        # Validate sse_idle_timeout range
        if self.sse_idle_timeout < 1.0:
            raise ValueError(
                f"sse_idle_timeout must be >= 1.0, got {self.sse_idle_timeout}"
            )

        # Cross-field validation: sse_idle_timeout must be greater than sse_heartbeat_interval
        if self.sse_idle_timeout <= self.sse_heartbeat_interval:
            raise ValueError(
                f"sse_idle_timeout ({self.sse_idle_timeout}) must be greater than "
                f"sse_heartbeat_interval ({self.sse_heartbeat_interval})"
            )

    def _check_consumer_credentials(self) -> None:
        """Check the consumer tokens and the authorization mapping."""
        # A credential that resolves to an empty string would accept no caller
        for consumer_id, token in self.consumer_tokens.items():
            if not isinstance(token, str) or not token:
                raise ValueError(
                    f"consumer_tokens['{consumer_id}'] must be a non-empty string"
                )

        # Validate consumer_authorization if provided
        if self.consumer_authorization is not None:
            for consumer_id, topics in self.consumer_authorization.items():
                if not isinstance(consumer_id, str):
                    raise ValueError(
                        f"consumer_authorization key must be string, got {type(consumer_id).__name__}"
                    )
                if not isinstance(topics, list):
                    raise ValueError(
                        f"consumer_authorization value must be list, got {type(topics).__name__}"
                    )
                for topic in topics:
                    if not isinstance(topic, str):
                        raise ValueError(
                            f"consumer_authorization topic must be string, got {type(topic).__name__}"
                        )

    def _check_retention_thresholds(self) -> None:
        """Check the retention thresholds and their warning/critical order."""
        # Retention threshold validation (adrr004): positive values and
        # direction-aware warning/critical pairs — the high-water pairs (db size,
        # WAL size, purge lag) require warning strictly below critical; the
        # low-free-disk pair requires warning strictly above critical.
        if self.retention_interval_seconds <= 0:
            raise ValueError(
                f"retention_interval_seconds must be > 0, got {self.retention_interval_seconds}"
            )
        for _retention_name in (
            "retention_db_size_warning_mb",
            "retention_db_size_critical_mb",
            "retention_wal_size_warning_mb",
            "retention_wal_size_critical_mb",
            "retention_free_disk_warning_mb",
            "retention_free_disk_critical_mb",
            "retention_purge_lag_warning_seconds",
            "retention_purge_lag_critical_seconds",
        ):
            _retention_value = getattr(self, _retention_name)
            if _retention_value <= 0:
                raise ValueError(
                    f"{_retention_name} must be > 0, got {_retention_value}"
                )
        if self.retention_db_size_warning_mb >= self.retention_db_size_critical_mb:
            raise ValueError(
                "retention_db_size_warning_mb must be less than "
                f"retention_db_size_critical_mb, got {self.retention_db_size_warning_mb} "
                f">= {self.retention_db_size_critical_mb}"
            )
        if self.retention_wal_size_warning_mb >= self.retention_wal_size_critical_mb:
            raise ValueError(
                "retention_wal_size_warning_mb must be less than "
                f"retention_wal_size_critical_mb, got {self.retention_wal_size_warning_mb} "
                f">= {self.retention_wal_size_critical_mb}"
            )
        if (
            self.retention_purge_lag_warning_seconds
            >= self.retention_purge_lag_critical_seconds
        ):
            raise ValueError(
                "retention_purge_lag_warning_seconds must be less than "
                f"retention_purge_lag_critical_seconds, got {self.retention_purge_lag_warning_seconds} "
                f">= {self.retention_purge_lag_critical_seconds}"
            )
        if self.retention_free_disk_warning_mb <= self.retention_free_disk_critical_mb:
            raise ValueError(
                "retention_free_disk_warning_mb must be greater than "
                f"retention_free_disk_critical_mb (less free disk is more severe), got "
                f"{self.retention_free_disk_warning_mb} <= {self.retention_free_disk_critical_mb}"
            )


_KNOWN_CONFIG_KEYS = frozenset(
    (
        "port",
        "db_path",
        "storage_dir",
        "deadletter_dir",
        "max_retry",
        "host",
        "auth_token",
        "publisher_token",
        "consumer_token",
        "operator_token",
        "monitoring_token",
        "admin_token",
        "sse_heartbeat_interval",
        "sse_idle_timeout",
        "slow_consumer_threshold",
        "subscriber_queue_maxsize",
        "backlog_health_threshold",
        "replay_batch_size",
        "outbox_max_attempts",
        "outbox_backoff_base_seconds",
        "outbox_backoff_max_seconds",
        "subscriber_count",
        "consumer_authorization",
        "consumer_tokens",
        "authz_max_ttl_seconds",
        "authz_sweep_interval_seconds",
        "retention_enabled",
        "retention_interval_seconds",
        "retention_db_size_warning_mb",
        "retention_db_size_critical_mb",
        "retention_wal_size_warning_mb",
        "retention_wal_size_critical_mb",
        "retention_free_disk_warning_mb",
        "retention_free_disk_critical_mb",
        "retention_purge_lag_warning_seconds",
        "retention_purge_lag_critical_seconds",
    )
)

# Optional keys have defaults; only these are required
_REQUIRED_CONFIG_KEYS = frozenset(
    (
        "port",
        "db_path",
        "storage_dir",
        "deadletter_dir",
        "max_retry",
        "auth_token",
    )
)


_CONFIG_KEY_TYPES: dict[str, type] = {
    "port": int,
    "db_path": str,
    "storage_dir": str,
    "deadletter_dir": str,
    "max_retry": int,
    "host": str,
    "auth_token": str,
    "publisher_token": str,
    "consumer_token": str,
    "consumer_tokens": dict,
    "operator_token": str,
    "monitoring_token": str,
    "admin_token": str,
    "sse_heartbeat_interval": float,
    "sse_idle_timeout": float,
    "slow_consumer_threshold": int,
    "subscriber_queue_maxsize": int,
    "backlog_health_threshold": int,
    "replay_batch_size": int,
    "outbox_max_attempts": int,
    "outbox_backoff_base_seconds": int,
    "outbox_backoff_max_seconds": int,
    "subscriber_count": int,
    "authz_max_ttl_seconds": int,
    "authz_sweep_interval_seconds": float,
    "retention_enabled": bool,
    "retention_interval_seconds": float,
    "retention_db_size_warning_mb": int,
    "retention_db_size_critical_mb": int,
    "retention_wal_size_warning_mb": int,
    "retention_wal_size_critical_mb": int,
    "retention_free_disk_warning_mb": int,
    "retention_free_disk_critical_mb": int,
    "retention_purge_lag_warning_seconds": float,
    "retention_purge_lag_critical_seconds": float,
}

# Every scalar token setting. load_config() resolves "${ENV:VAR_NAME}" references
# in these before any value is validated, so a reference can never be used as a
# literal token and an unset variable fails the load; the principal-map build
# refuses a value shared between two of them.
TOKEN_FIELD_NAMES: tuple[str, ...] = (
    "auth_token",
    "publisher_token",
    "consumer_token",
    "operator_token",
    "monitoring_token",
    "admin_token",
)


def _check_types(data: dict[str, Any]) -> None:
    """Refuse a wrong-typed known key; widen an integer literal to a float in place."""
    for key, expected_type in _CONFIG_KEY_TYPES.items():
        if key not in data:
            continue
        value = data[key]
        # bool is an int subclass: reject it for numeric keys before the
        # int(...) / float(...) wrapping below could coerce it to 1 or 0.
        if expected_type in (int, float) and isinstance(value, bool):
            raise ValueError(
                f"eventbus config key '{key}' has type bool, "
                f"expected {expected_type.__name__}."
            )
        # An integer literal is a valid float value (bool is refused above)
        if expected_type is float and isinstance(value, int):
            data[key] = value = float(value)
        if not isinstance(value, expected_type):
            raise ValueError(
                f"eventbus config key '{key}' has type {type(value).__name__}, "
                f"expected {expected_type.__name__}."
            )


def _resolve_token_refs(data: dict[str, Any]) -> dict[str, Any]:
    """Resolve "${ENV:VAR_NAME}" token references before any token value is validated.

    Top-level token keys are resolved in place; the resolved consumer tokens are returned.
    """
    for key in TOKEN_FIELD_NAMES:
        value = data.get(key)
        if isinstance(value, str):
            data[key] = resolve_env_ref(value)
    return {
        consumer_id: resolve_env_ref(value) if isinstance(value, str) else value
        for consumer_id, value in data.get("consumer_tokens", {}).items()
    }


def load_config(path: Path | None = None) -> EventBusConfig:
    """Load and validate the EventBus TOML configuration file.

    Callers must always pass get_config_path()'s return value — this function
    does not itself restrict which path is read; see
    tests/eventbus/test_eventbus_config.py for the call-site regression test
    that locks this invariant.
    """
    p = path or _DEFAULT_CONFIG_PATH

    # Fail-closed behavior for missing config file
    if not p.exists():
        raise FileNotFoundError(
            f"eventbus config file not found: {p}. "
            "This is a critical error — the service cannot start without configuration."
        )

    data = _load_config_from_path(p)

    # Reject unknown keys
    unknown_keys = set(data.keys()) - _KNOWN_CONFIG_KEYS
    if unknown_keys:
        raise ValueError(
            f"eventbus config contains unknown key(s): {', '.join(sorted(unknown_keys))}. "
            f"Known keys are: {', '.join(sorted(_KNOWN_CONFIG_KEYS))}."
        )

    # Validate required keys exist
    missing_keys = _REQUIRED_CONFIG_KEYS - set(data.keys())
    if missing_keys:
        raise ValueError(
            f"eventbus config missing required key(s): {', '.join(sorted(missing_keys))}."
        )

    _check_types(data)
    consumer_tokens = _resolve_token_refs(data)

    # Only the keys present in the file are passed, so the dataclass is the one
    # definition of every default.
    values = {key: data[key] for key in _KNOWN_CONFIG_KEYS if key in data}
    values["consumer_tokens"] = consumer_tokens
    cfg = EventBusConfig(**values)

    return cfg
