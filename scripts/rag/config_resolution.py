"""scripts/rag/config_resolution.py — Provides configuration resolution with priority ordering:
caller values > built-in defaults.

`_DEFAULTS_FOR_ALL` owns the rag-layer defaults this resolver applies, including
`rrf_k`. The rag-pipeline MCP process supplies its own values through
`RagPipelineConfig` and `config/rag_pipeline_mcp_server.toml`.
"""

import logging
from collections.abc import Mapping
from typing import Any

from db.config import DEFAULT_SQLITE_BUSY_TIMEOUT_MS, DEFAULT_SQLITE_TIMEOUT
from shared.config_validator import RagConfigValidator
from shared.types import RagConfig

from rag.models_data import RagConfigImpl

logger = logging.getLogger(__name__)

# Capacity keys for the RAG store. Metric names and their canonical units come from the shared
# vocabulary in `shared.capacity_metrics`, so the key name carries the unit. Every default is
# `None`, which means unconfigured (UNK-01): an unconfigured metric resolves to `None` and
# assigns no level, so no numeric default is invented here. Integrity state has no threshold
# pair and backup age is report-only, so neither has a key. The names match the keys written by
# Plan rows 12, 13 and 14 in the three RAG configuration files.
CAPACITY_FIELDS = frozenset(
    {
        "db_size_warning_mb",
        "db_size_critical_mb",
        "wal_size_warning_mb",
        "wal_size_critical_mb",
        "free_disk_warning_mb",
        "free_disk_critical_mb",
        "growth_rate_warning_mb_per_hour",
        "growth_rate_critical_mb_per_hour",
        "retention_lag_warning_seconds",
        "retention_lag_critical_seconds",
    }
)

# Fields the DTO declares. The capacity block is resolved by the same mechanism as these, but
# `RagConfigImpl` has no capacity fields, so the block is read through `resolve_capacity_values()`
# and not passed to the constructor.
_DTO_FIELDS = frozenset(
    {
        "use_mqe",
        "top_k_search",
        "use_rerank",
        "rag_top_k",
        "max_chunks_per_doc",
        "top_k_rerank",
        "rag_min_score",
        "use_rrf",
        "rrf_k",
        "use_search",
        "use_refiner",
        "refiner_max_tokens",
        "refiner_max_chars_per_chunk",
        "refiner_timeout",
        "llm_url",
        "embed_url",
        "rag_db_path",
        "sqlite_vec_so",
        "sqlite_timeout",
        "sqlite_busy_timeout_ms",
        "mqe_prompt_template",
        "mqe_n_queries",
        "rerank_prompt_template",
    }
)

# All fields that must be present in the resolved config.
_ALL_FIELDS = _DTO_FIELDS | CAPACITY_FIELDS

_DEFAULTS_FOR_ALL = {
    "use_mqe": False,
    "top_k_search": 5,
    "use_rerank": False,
    "rag_top_k": 3,
    "max_chunks_per_doc": 5,
    "top_k_rerank": 10,
    "rag_min_score": 0.0,
    "use_rrf": True,
    "rrf_k": 60,
    "use_search": False,
    "use_refiner": False,
    "refiner_max_tokens": 512,
    "refiner_max_chars_per_chunk": 800,
    "refiner_timeout": 30.0,
    "llm_url": "",
    "embed_url": "",
    "rag_db_path": "",
    "sqlite_vec_so": "",
    "sqlite_timeout": DEFAULT_SQLITE_TIMEOUT,
    "sqlite_busy_timeout_ms": DEFAULT_SQLITE_BUSY_TIMEOUT_MS,
    "mqe_prompt_template": "Expand query: {query}",
    "mqe_n_queries": 3,
    "rerank_prompt_template": "Rerank results for: {query}",
    # A capacity key the caller did not supply defaults to None: unconfigured, no level
    # assigned; the shipped capacity block is read through resolve_capacity_values().
    **{key: None for key in CAPACITY_FIELDS},
}


def _load_raw_cfg(cfg: RagConfig) -> dict[str, Any]:
    """Return the caller's dict or object values as a new dict, never mutating it."""
    if isinstance(cfg, dict):
        return dict(cfg)
    return dict(vars(cfg))


def _apply_defaults(raw: dict[str, Any]) -> dict[str, Any]:
    """Fill missing keys from defaults and keep only known fields.

    Returns a new dict keyed by ``_ALL_FIELDS``: each field is ``raw[k]`` when the
    caller supplied it, otherwise the built-in default. Unknown keys are dropped.
    """
    return {k: raw[k] if k in raw else _DEFAULTS_FOR_ALL[k] for k in _ALL_FIELDS}


def resolve_capacity_values(cfg: Mapping[str, Any]) -> dict[str, Any]:
    """Return the capacity block of a resolved mapping, with defaults applied.

    A capacity key the caller did not supply resolves to `None`, which means unconfigured and
    assigns no level. Values are not normalized or compared here: unit normalization and
    classification belong to `shared.capacity_metrics`, and the key-name and pair-direction rule
    belongs to `RagConfigValidator`, the schema stage. The owning process passes this mapping to
    `db.config.build_capacity_thresholds()`, which reads no configuration file itself.
    """
    resolved = _apply_defaults(dict(cfg))
    return {key: resolved[key] for key in CAPACITY_FIELDS}


def _require_search_fields(filtered_cfg: dict[str, Any]) -> None:
    """Raise when ``use_search=True`` and a required field is empty or ``None``.

    Checks ``rag_db_path``, ``sqlite_vec_so``, ``llm_url``, ``embed_url`` in that
    order and names all empty fields together.
    """
    if not filtered_cfg.get("use_search", False):
        return
    empty_fields: list[str] = []
    for field_name in ("rag_db_path", "sqlite_vec_so", "llm_url", "embed_url"):
        value = filtered_cfg.get(field_name)
        if value == "" or value is None:
            empty_fields.append(field_name)
    if empty_fields:
        raise ValueError(
            f"RAG config requires non-empty {', '.join(empty_fields)} "
            f"when use_search=True"
        )


def resolve_rag_config(cfg: RagConfig) -> RagConfigImpl:
    """Resolve RAG configuration from the caller's values over the built-in defaults.

    ``cfg`` is a ``RagConfigImpl`` (returned directly), a dict, or an object with
    ``__dict__``. Resolution writes into a new mapping and never mutates the input.

    Returns a validated RagConfigImpl populated with defaults for any missing fields. The
    capacity keys are resolved with the same mechanism but are not DTO fields, so they are not
    carried on the returned object; use `resolve_capacity_values()` for the block.

    Raises:
        ValueError: If ``use_search=True`` and any of ``rag_db_path``, ``sqlite_vec_so``,
            ``llm_url``, ``embed_url`` is empty or ``None``.
    """
    # Trust boundary: a RagConfigImpl is constructed only at the end of this function,
    # after validation, so this early return deliberately skips re-validation; every
    # dict-shaped input still runs the validator below.
    if isinstance(cfg, RagConfigImpl):
        return cfg

    raw_cfg = _load_raw_cfg(cfg)
    filtered_cfg = _apply_defaults(raw_cfg)
    validator = RagConfigValidator()
    # Validate the raw layered dict: _apply_defaults drops unknown keys, so a removed
    # key would never reach the validator after filtering.
    validation_result = validator.validate(raw_cfg)
    for warning in validation_result.warnings:
        logger.warning("rag config warning: %s", warning)
    for error in validation_result.errors:
        logger.error("rag config error: %s", error)
    if not validation_result.ok:
        raise ValueError(f"RAG config validation failed: {validation_result.errors}")
    _require_search_fields(filtered_cfg)
    # The capacity keys are known fields but not DTO fields, so the DTO is built from the subset
    # it declares; the block is read through resolve_capacity_values().
    return RagConfigImpl(**{k: v for k, v in filtered_cfg.items() if k in _DTO_FIELDS})
