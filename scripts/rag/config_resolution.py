"""scripts/rag/config_resolution.py — Provides configuration resolution with priority ordering:
CLI args > env vars > YAML config > defaults.

`_DEFAULTS_FOR_ALL` owns the rag-layer defaults this resolver applies, including
`rrf_k`. The rag-pipeline MCP process supplies its own values through
`RagPipelineConfig` and `config/rag_pipeline_mcp_server.toml`.
"""

import logging
from collections.abc import Callable, Mapping
from typing import Any

from db.config import DEFAULT_SQLITE_BUSY_TIMEOUT_MS, DEFAULT_SQLITE_TIMEOUT
from shared.config_loader import ConfigLoader
from shared.config_validator import RagConfigValidator
from shared.types import RagConfig

from rag.models_config import RagConfigImpl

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
        "embed_retry",
        "embed_workers",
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
    "embed_retry": 3,
    "embed_workers": 4,
    "mqe_prompt_template": "Expand query: {query}",
    "mqe_n_queries": 3,
    "rerank_prompt_template": "Rerank results for: {query}",
    # Every capacity key resolves to None: unconfigured, no level assigned (UNK-01).
    **{key: None for key in CAPACITY_FIELDS},
}


def _load_raw_cfg(
    cfg: RagConfig,
    module_cfg: dict | None,
    config_loader: Callable[[], dict[str, Any]] | None,
) -> dict[str, Any]:
    """Layer the raw config source into a new dict and return it.

    For a dict or object ``cfg`` the passed ``module_cfg`` values are the base and
    the caller's ``cfg`` values win; for ``None`` cfg delegates to
    `_load_from_loader`. Never mutates the caller's dict, its ``__dict__``,
    ``module_cfg``, or the loader's returned dict.
    """
    module = module_cfg or {}
    if isinstance(cfg, dict):
        return {**module, **cfg}
    if cfg is not None and hasattr(cfg, "__dict__"):
        return {**module, **vars(cfg)}
    return _load_from_loader(config_loader, module)


def _load_from_loader(
    config_loader: Callable[[], dict[str, Any]] | None,
    module: dict[str, Any],
) -> dict[str, Any]:
    """Load raw config via ``config_loader``, falling back to ``module``.

    Defaults to the config loader when none is passed; on a loader error yields an
    empty dict, and an empty result falls back to a copy of ``module``.
    """
    if config_loader is None:
        config_loader = lambda: ConfigLoader().load_all()  # noqa: E731 — closure capture requires lambda; cannot use def inside try block
    try:
        raw = config_loader()
    except (FileNotFoundError, ValueError):
        raw = {}
    if not raw:
        raw = dict(module)
    return raw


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


def resolve_rag_config(
    cfg: RagConfig,
    *,
    module_cfg: dict | None = None,
    config_loader: Callable[[], dict[str, Any]] | None = None,
) -> RagConfigImpl:
    """Resolve RAG configuration from multiple sources with priority ordering.

    Priority order:
      1. cfg if already a RagConfigImpl (returned directly)
      2. cfg as dict (layered over module_cfg, then defaults)
      3. cfg as object with __dict__ (layered over module_cfg, then defaults)
      4. module_cfg passed explicitly (used for keys the caller omits)
      5. config_loader() callable (defaults to ConfigLoader().load_all())

    For a dict or object cfg the caller's values take precedence over module_cfg,
    which takes precedence over the built-in defaults; resolution writes into a new
    mapping and never mutates the caller's input. For a None cfg the config loader
    runs first and module_cfg is only a fallback.

    When config_loader raises FileNotFoundError or ValueError, returns empty dict
    as fallback (same behavior as the removed _ModuleConfig.get()).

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

    raw_cfg = _load_raw_cfg(cfg, module_cfg, config_loader)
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
