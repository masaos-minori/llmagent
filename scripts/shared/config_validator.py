"""scripts/shared/config_validator.py — Startup validator for RAG config cross-file consistency."""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Mapping
from typing import Any

from shared.capacity_metrics import (
    CAPACITY_METRICS,
    METRIC_UNITS,
    check_pair_direction,
)


@dataclasses.dataclass
class ConfigValidationResult:
    """Result of RAG configuration validation containing errors and warnings."""

    errors: list[str] = dataclasses.field(default_factory=list)
    warnings: list[str] = dataclasses.field(default_factory=list)

    @property
    def ok(self) -> bool:
        """Return True when there are no validation errors."""
        return len(self.errors) == 0


# Minimum accepted value of each numeric RAG key (checked only when the key is present).
# Integers: retries, workers, top-k values, counts, the RRF constant and the SQLite
# timeout must be at least 1; the busy timeout and the crawl depth bound may be 0.
# `rag_min_score` is a finite number that is not negative.
_INT_MINIMUMS: dict[str, int] = {
    "embed_retry": 1,
    "embed_workers": 1,
    "top_k_search": 1,
    "top_k_rerank": 1,
    "rag_top_k": 1,
    "max_chunks_per_doc": 1,
    "mqe_n_queries": 1,
    "rrf_k": 1,
    "sqlite_timeout": 1,
    "sqlite_busy_timeout_ms": 0,
    "max_depth": 0,
}

# Removed keys, rejected per group with the group's hint
_REMOVED_KEY_GROUPS: tuple[tuple[frozenset[str], str], ...] = (
    (
        frozenset(
            (
                "semantic_cache_max_size",
                "semantic_cache_threshold",
                "use_semantic_cache",
            )
        ),
        "",
    ),
    (
        frozenset(
            (
                "rag_query_service_url",
                "rag_auth_token",
                "rag_identity_mismatch_policy",
                "rag_pipeline_service_url",
            )
        ),
        "RAG is reached only through rag-pipeline-mcp; ",
    ),
)

# Roles carried in a capacity key name: `<metric>_warning_<unit>`.
WARNING_ROLE = "warning"
CRITICAL_ROLE = "critical"


class RagConfigValidator:
    """Validate RAG configuration for cross-file consistency."""

    def validate(
        self,
        cfg: Mapping[str, Any],
        owner_values: Mapping[str, Any] | None = None,
    ) -> ConfigValidationResult:
        """Validate RAG configuration and return results with errors and warnings.

        `owner_values` is the capacity mapping of the file that owns the store. The caller
        supplies it because a process cannot read another process's configuration file, so
        equality with the owner is a validation rule rather than a runtime cross-file read.
        """
        errors: list[str] = []
        warnings: list[str] = []

        use_rrf_warning = self._check_use_rrf(cfg)
        if use_rrf_warning is not None:
            warnings.append(use_rrf_warning)

        errors.extend(self._check_removed_keys(cfg))
        errors.extend(self._check_prompt_template_types(cfg))
        errors.extend(self._check_numeric_ranges(cfg))
        errors.extend(self._check_capacity_keys(cfg, owner_values))

        return ConfigValidationResult(errors=errors, warnings=warnings)

    @staticmethod
    def _check_use_rrf(rag: Mapping[str, Any]) -> str | None:
        """Return a warning message when use_rrf is disabled."""
        if not rag.get("use_rrf", True):
            return "use_rrf=false degrades retrieval quality; use only for diagnostics"
        return None

    @staticmethod
    def _check_removed_keys(rag: Mapping[str, Any]) -> list[str]:
        """Return one rejection error per group of removed keys that is present."""
        errors: list[str] = []
        for removed, hint in _REMOVED_KEY_GROUPS:
            found = sorted(k for k in rag if k in removed)
            if found:
                keys_str = ", ".join(found)
                errors.append(
                    f"Configuration key(s) {keys_str} are no longer supported "
                    f"-- {hint}remove {keys_str} from your configuration."
                )
        return errors

    @staticmethod
    def _check_numeric_ranges(rag: Mapping[str, Any]) -> list[str]:
        """Return one error per numeric key that is present and out of range.

        Integer keys (`_INT_MINIMUMS`) must be an ``int`` (a ``bool`` is rejected) at or
        above their minimum; `rag_min_score` must be a finite number that is not negative.
        Absent keys are left alone because the defaults are in range.
        """
        errors: list[str] = []
        for key, minimum in _INT_MINIMUMS.items():
            if key not in rag:
                continue
            value = rag[key]
            if isinstance(value, bool) or not isinstance(value, int):
                errors.append(
                    f"Configuration key {key!r} must be an integer, got "
                    f"{type(value).__name__}: {value!r}"
                )
            elif value < minimum:
                errors.append(
                    f"Configuration key {key!r} must be >= {minimum}, got {value!r}"
                )
        if "rag_min_score" in rag:
            score = rag["rag_min_score"]
            if isinstance(score, bool) or not isinstance(score, int | float):
                errors.append(
                    f"Configuration key 'rag_min_score' must be a number, got "
                    f"{type(score).__name__}: {score!r}"
                )
            elif not math.isfinite(score) or score < 0:
                errors.append(
                    f"Configuration key 'rag_min_score' must be a finite number >= 0, "
                    f"got {score!r}"
                )
        return errors

    @staticmethod
    def _check_prompt_template_types(rag: Mapping[str, Any]) -> list[str]:
        """Return one error per prompt template that is present but not a str.

        Missing keys are left alone: ``resolve_rag_config`` fills both defaults
        before validating, so a missing template never reaches production.
        A ``bool`` is rejected (it is not a ``str``).
        """
        errors: list[str] = []
        for key in ("mqe_prompt_template", "rerank_prompt_template"):
            if key not in rag:
                continue
            value = rag[key]
            if not isinstance(value, str):
                errors.append(
                    f"Configuration key {key!r} must be a string, got "
                    f"{type(value).__name__}"
                )
        return errors

    @staticmethod
    def _capacity_key_parts(key: str) -> tuple[str, str, str] | None:
        """Return `(metric, role, unit)` for a key shaped like a capacity key, else None.

        The metric part is not resolved here: a key with the capacity shape and an unknown
        metric is still a capacity key, so the caller can report it as unknown instead of
        ignoring it.
        """
        for role in (WARNING_ROLE, CRITICAL_ROLE):
            marker = f"_{role}_"
            if marker in key:
                metric, unit = key.split(marker, 1)
                return metric, role, unit
        return None

    @staticmethod
    def _is_number(value: object) -> bool:
        """Return True when a configured capacity value is a usable quantity."""
        return isinstance(value, int | float) and not isinstance(value, bool)

    def _capacity_key_error(
        self, key: str, value: object, metric: str, unit: str
    ) -> str | None:
        """Return why one capacity key is unusable, or None."""
        if metric not in CAPACITY_METRICS:
            return (
                f"capacity key {key!r} names an unknown metric; use one of "
                f"{', '.join(sorted(CAPACITY_METRICS))}"
            )
        if not self._is_number(value):
            return f"capacity key {key!r} must be a number, got {type(value).__name__}"
        canonical = METRIC_UNITS[metric]
        if unit != canonical:
            return (
                f"capacity key {key!r} must carry the {metric} unit {canonical!r}, "
                f"got {unit!r}"
            )
        return None

    def _check_capacity_keys(
        self,
        rag: Mapping[str, Any],
        owner_values: Mapping[str, Any] | None,
    ) -> list[str]:
        """Return one error per capacity key in `rag`.

        Three checks per key: the key must name a metric of the shared vocabulary and carry
        that metric's canonical unit; a complete pair must agree with the metric's severity
        direction; and a key present in the owner mapping must hold the same quantity. Only
        metrics that appear in the mapping are checked, so a mapping without the block
        reports nothing, and an unknown key is reported rather than coerced.
        """
        errors: list[str] = []
        pairs: dict[str, dict[str, Any]] = {}

        for key, value in rag.items():
            parts = self._capacity_key_parts(key)
            if parts is None:
                continue
            metric, role, unit = parts
            error = self._capacity_key_error(key, value, metric, unit)
            if error is not None:
                errors.append(error)
                continue
            pairs.setdefault(metric, {})[role] = value
            if owner_values is not None and key in owner_values:
                owner = owner_values[key]
                if self._is_number(owner) and float(value) != float(owner):
                    errors.append(
                        f"capacity key {key!r} differs from the owner value: "
                        f"{value} is not {owner}"
                    )

        for metric, pair in pairs.items():
            if WARNING_ROLE not in pair or CRITICAL_ROLE not in pair:
                continue
            try:
                check_pair_direction(
                    metric, float(pair[WARNING_ROLE]), float(pair[CRITICAL_ROLE])
                )
            except ValueError as exc:
                errors.append(str(exc))

        return errors
