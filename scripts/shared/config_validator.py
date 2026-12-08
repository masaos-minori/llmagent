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
# Integers: retries, workers, top-k values and counts must be at least 1; the busy
# timeout may be 0. `rag_min_score` is a finite number that is not negative.
_INT_MINIMUMS: dict[str, int] = {
    "embed_retry": 1,
    "embed_workers": 1,
    "top_k_search": 1,
    "top_k_rerank": 1,
    "rag_top_k": 1,
    "max_chunks_per_doc": 1,
    "mqe_n_queries": 1,
    "sqlite_busy_timeout_ms": 0,
}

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
        rag = self._extract_rag_section(cfg)
        errors: list[str] = []
        warnings: list[str] = []

        use_rrf_warning = self._check_use_rrf(rag)
        if use_rrf_warning is not None:
            warnings.append(use_rrf_warning)

        removed_key_error = self._check_removed_semantic_cache_keys(rag)
        if removed_key_error is not None:
            errors.append(removed_key_error)

        delegation_key_error = self._check_removed_rag_delegation_keys(rag)
        if delegation_key_error is not None:
            errors.append(delegation_key_error)

        template_type_error = self._check_prompt_template_types(rag)
        if template_type_error is not None:
            errors.append(template_type_error)

        errors.extend(self._check_numeric_ranges(rag))

        errors.extend(self._check_capacity_keys(rag, owner_values))

        return ConfigValidationResult(errors=errors, warnings=warnings)

    @staticmethod
    def _extract_rag_section(cfg: Mapping[str, Any]) -> Mapping[str, Any]:
        """Extract the RAG configuration section from the given configuration dictionary.

        The input is expected to be a flat dictionary with top-level RAG keys
        (e.g., embed_url, chunk_size, etc.). No nested {"rag": {...}} shape
        is supported or tested in production.
        """
        # Input is always flat — all three production call sites pass flat dicts
        return cfg

    @staticmethod
    def _check_use_rrf(rag: Mapping[str, Any]) -> str | None:
        """Return a warning message when use_rrf is disabled."""
        if not rag.get("use_rrf", True):
            return "use_rrf=false degrades retrieval quality; use only for diagnostics"
        return None

    @staticmethod
    def _check_removed_semantic_cache_keys(rag: Mapping[str, Any]) -> str | None:
        """Return a migration error message when any removed semantic cache key is present."""
        REMOVED_KEYS = frozenset(
            (
                "semantic_cache_max_size",
                "semantic_cache_threshold",
                "use_semantic_cache",
            )
        )
        found = [k for k in rag if k in REMOVED_KEYS]
        if found:
            keys_str = ", ".join(sorted(found))
            return (
                f"Configuration key(s) {keys_str} are no longer supported -- "
                "the semantic cache feature was removed (see issues/done/20260902-150339_semcacherm_remove_semanticcache_implementation_and_invalidation_paths.md"
                " and issues/done/20260902-150341_semcachedocs_replace_semanticcache_tests_and_docs_with_no_cache_design.md); "
                f"remove {keys_str} from your configuration."
            )
        return None

    @staticmethod
    def _check_removed_rag_delegation_keys(rag: Mapping[str, Any]) -> str | None:
        """Return a migration error message when a removed RAG delegation key is present."""
        removed_keys = frozenset(
            (
                "rag_query_service_url",
                "rag_auth_token",
                "rag_identity_mismatch_policy",
                "rag_pipeline_service_url",
            )
        )
        found = [k for k in rag if k in removed_keys]
        if found:
            keys_str = ", ".join(sorted(found))
            return (
                f"Configuration key(s) {keys_str} are no longer supported -- "
                "the remote RAG delegation path and its fallback identity gate were "
                "removed (RAG is reached only through rag-pipeline-mcp); "
                f"remove {keys_str} from your configuration."
            )
        return None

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
    def _check_prompt_template_types(rag: Mapping[str, Any]) -> str | None:
        """Return an error message when a prompt template is present but not a str.

        Missing keys are left alone: ``resolve_rag_config`` fills both defaults
        before validating, so a missing template never reaches production.
        A ``bool`` is rejected (it is not a ``str``).
        """
        for key in ("mqe_prompt_template", "rerank_prompt_template"):
            if key not in rag:
                continue
            value = rag[key]
            if not isinstance(value, str):
                return (
                    f"Configuration key {key!r} must be a string, got "
                    f"{type(value).__name__}"
                )
        return None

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
    def _is_number(value: Any) -> bool:
        """Return True when a configured capacity value is a usable quantity."""
        return isinstance(value, int | float) and not isinstance(value, bool)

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
            if metric not in CAPACITY_METRICS:
                errors.append(
                    f"capacity key {key!r} names an unknown metric; use one of "
                    f"{', '.join(sorted(CAPACITY_METRICS))}"
                )
                continue
            if not self._is_number(value):
                errors.append(
                    f"capacity key {key!r} must be a number, got {type(value).__name__}"
                )
                continue
            canonical = METRIC_UNITS[metric]
            if unit != canonical:
                errors.append(
                    f"capacity key {key!r} must carry the {metric} unit {canonical!r}, "
                    f"got {unit!r}"
                )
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
