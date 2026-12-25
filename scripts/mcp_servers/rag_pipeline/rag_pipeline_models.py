#!/usr/bin/env python3
"""scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py

Pydantic request/response models and the frozen config DTO for rag-pipeline-mcp — the config DTO also owns
the non-secret view the Security Posture fingerprint is computed from.

Dependency direction: mcp_servers.rag_pipeline.rag_pipeline_models → mcp_servers.rag_pipeline.rag_pipeline_service → mcp_servers.rag_pipeline.rag_pipeline_server
"""

from __future__ import annotations

import dataclasses
import logging
from typing import Annotated, Any, Literal, TypedDict

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints
from pydantic.json_schema import SkipJsonSchema
from shared.config_loader import ConfigLoader
from shared.config_utils import get_str, get_strict_bool, get_typed
from shared.config_validator import RagConfigValidator

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Domain exceptions
# ──────────────────────────────────────────────────────────────────────────────


RAG_PIPELINE_OWN_CONFIG_FILE = "rag_pipeline_mcp_server.toml"


class RagPipelineServiceError(RuntimeError):
    """Raised when the RAG pipeline service is not ready."""


# ──────────────────────────────────────────────────────────────────────────────
# Typed config object
# ──────────────────────────────────────────────────────────────────────────────


@dataclasses.dataclass(frozen=True)
class RagPipelineConfig:
    """Typed, immutable configuration for the RAG Pipeline MCP server.

    This is the single runtime configuration object: the security posture, the pipeline
    (it satisfies the `RagConfig` protocol) and the fingerprint view all read the same
    instance, which cannot change after construction.
    """

    llm_url: str = ""
    embed_url: str = ""
    rag_db_path: str = ""
    sqlite_vec_so: str = ""
    sqlite_timeout: int = 30
    sqlite_busy_timeout_ms: int = 30000
    mqe_n_queries: int = 3
    mqe_prompt_template: str = ""
    rerank_prompt_template: str = ""
    use_mqe: bool = True
    use_rrf: bool = True
    rrf_k: int = 60
    use_rerank: bool = True
    use_refiner: bool = False
    top_k_search: int = 20
    top_k_rerank: int = 15
    rag_top_k: int = 5
    rag_min_score: float = 2.0
    max_chunks_per_doc: int = 3
    refiner_max_tokens: int = 512
    refiner_max_chars_per_chunk: int = 300
    refiner_timeout: float = 30.0
    auth_token: str = ""
    # Fixed in MCP mode: search is always on, and this DTO carries no embedding
    # retry or worker setting.
    use_search: bool = True

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> RagPipelineConfig:
        """Construct from a raw config dict (e.g. loaded from TOML)."""
        return cls(
            llm_url=get_typed(d, "llm_url", str, "a string", default=cls.llm_url),
            embed_url=get_typed(d, "embed_url", str, "a string", default=cls.embed_url),
            rag_db_path=get_typed(
                d, "rag_db_path", str, "a string", default=cls.rag_db_path
            ),
            sqlite_vec_so=get_typed(
                d, "sqlite_vec_so", str, "a string", default=cls.sqlite_vec_so
            ),
            sqlite_timeout=get_typed(
                d, "sqlite_timeout", int, "an integer", default=cls.sqlite_timeout
            ),
            sqlite_busy_timeout_ms=get_typed(
                d,
                "sqlite_busy_timeout_ms",
                int,
                "an integer",
                default=cls.sqlite_busy_timeout_ms,
            ),
            mqe_n_queries=get_typed(
                d, "mqe_n_queries", int, "an integer", default=cls.mqe_n_queries
            ),
            mqe_prompt_template=get_typed(
                d,
                "mqe_prompt_template",
                str,
                "a string",
                default=cls.mqe_prompt_template,
            ),
            rerank_prompt_template=get_typed(
                d,
                "rerank_prompt_template",
                str,
                "a string",
                default=cls.rerank_prompt_template,
            ),
            use_mqe=get_strict_bool(d, "use_mqe", cls.use_mqe),
            use_rrf=get_strict_bool(d, "use_rrf", cls.use_rrf),
            rrf_k=get_typed(d, "rrf_k", int, "an integer", default=cls.rrf_k),
            use_rerank=get_strict_bool(d, "use_rerank", cls.use_rerank),
            use_refiner=get_strict_bool(d, "use_refiner", cls.use_refiner),
            top_k_search=get_typed(
                d, "top_k_search", int, "an integer", default=cls.top_k_search
            ),
            top_k_rerank=get_typed(
                d, "top_k_rerank", int, "an integer", default=cls.top_k_rerank
            ),
            rag_top_k=get_typed(
                d, "rag_top_k", int, "an integer", default=cls.rag_top_k
            ),
            rag_min_score=get_typed(
                d, "rag_min_score", float, "a float", default=cls.rag_min_score
            ),
            max_chunks_per_doc=get_typed(
                d,
                "max_chunks_per_doc",
                int,
                "an integer",
                default=cls.max_chunks_per_doc,
            ),
            refiner_max_tokens=get_typed(
                d,
                "refiner_max_tokens",
                int,
                "an integer",
                default=cls.refiner_max_tokens,
            ),
            refiner_max_chars_per_chunk=get_typed(
                d,
                "refiner_max_chars_per_chunk",
                int,
                "an integer",
                default=cls.refiner_max_chars_per_chunk,
            ),
            refiner_timeout=get_typed(
                d, "refiner_timeout", float, "a float", default=cls.refiner_timeout
            ),
            auth_token=get_str(d, "auth_token", cls.auth_token),
        )

    @classmethod
    def load(cls) -> RagPipelineConfig:
        """Load from rag_pipeline_mcp_server.toml; raises on failure (fail-fast)."""
        raw_cfg = ConfigLoader().load(RAG_PIPELINE_OWN_CONFIG_FILE)
        validator = RagConfigValidator()
        validation_result = validator.validate(raw_cfg)
        for warning in validation_result.warnings:
            logger.warning("rag_pipeline_mcp_server config warning: %s", warning)
        for error in validation_result.errors:
            logger.error("rag_pipeline_mcp_server config error: %s", error)
        if not validation_result.ok:
            raise ValueError(
                f"RAG pipeline MCP config validation failed: {validation_result.errors}"
            )
        return cls.from_dict(raw_cfg)

    def non_secret_view(self) -> dict[str, object]:
        """The config view the posture fingerprint is computed from, with no Secret and no value
        that a fingerprint may not hash.

        Scalar settings appear as values. URLs, paths, prompt templates, and the auth token appear
        only as presence booleans: compute_config_fingerprint() rejects an absolute path, a
        credential-shaped value, and a config section header, so a view carrying rag_db_path or
        sqlite_vec_so by value would make common.own_config_only FAILED and stop this server from
        starting. auth_token is a Secret and never appears at all.

        A new dict is built on every call so a caller can never mutate the object's state through
        the returned view; the DTO itself is frozen.
        """
        return {
            "own_config_file": RAG_PIPELINE_OWN_CONFIG_FILE,
            "llm_url_present": bool(self.llm_url),
            "embed_url_present": bool(self.embed_url),
            "rag_db_path_present": bool(self.rag_db_path),
            "sqlite_vec_so_present": bool(self.sqlite_vec_so),
            "auth_token_present": bool(self.auth_token),
            "sqlite_timeout": self.sqlite_timeout,
            "sqlite_busy_timeout_ms": self.sqlite_busy_timeout_ms,
            "mqe_n_queries": self.mqe_n_queries,
            "use_mqe": self.use_mqe,
            "use_rrf": self.use_rrf,
            "rrf_k": self.rrf_k,
            "use_rerank": self.use_rerank,
            "use_refiner": self.use_refiner,
            "top_k_search": self.top_k_search,
            "top_k_rerank": self.top_k_rerank,
            "rag_top_k": self.rag_top_k,
            "rag_min_score": self.rag_min_score,
            "max_chunks_per_doc": self.max_chunks_per_doc,
            "refiner_max_tokens": self.refiner_max_tokens,
            "refiner_max_chars_per_chunk": self.refiner_max_chars_per_chunk,
            "refiner_timeout": self.refiner_timeout,
        }


# ── Document list item type ───────────────────────────────────────────────────


class DocumentItem(TypedDict):
    """Typed return value for list_documents."""

    url: str
    title: str | None
    lang: str
    fetched_at: str
    chunking_strategy: str
    chunk_count: int


# ── Pipeline debug capture type ───────────────────────────────────────────────


class PipelineCapture(TypedDict):
    """Return value of RagPipelineMCPService._make_capture_fn()."""

    queries: list[str]
    merged: list[dict[str, Any]]
    reranked: list[dict[str, Any]]


# ── Request / Response models ─────────────────────────────────────────────────


# Bounds of the `limit` argument of rag_list_documents, shared by the request model and the
# service error text so the published schema and the runtime check cannot drift.
LIMIT_MIN, LIMIT_MAX = 1, 200


def _keep_published_shape(schema: dict[str, Any]) -> None:
    """Keep the generated schema in the shape the tool schemas have always published.

    The model docstring is not published as a root `description` (the tool entry has its own),
    and an empty `required` list stays present, as consumers such as the registry view read it.
    """
    schema.pop("description", None)
    schema.setdefault("required", [])


_REQUEST_CONFIG = ConfigDict(json_schema_extra=_keep_published_shape)


def _reject_blank(value: str) -> str:
    """Reject whitespace-only text and return the value exactly as sent."""
    if not value.strip():
        raise ValueError("must not be blank")
    return value


# Non-blank text whose value is kept as sent (the pipeline receives the query unchanged).
NonBlankText = Annotated[str, Field(min_length=1), AfterValidator(_reject_blank)]
# A url whose surrounding whitespace is stripped; the stripped value is what is used.
StrippedUrl = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
# At most 10 recent utterances of at most 1000 characters each.
HistoryContext = Annotated[
    list[Annotated[str, Field(max_length=1000)]], Field(max_length=10)
]

_QUERY_DESCRIPTION = "Original user query."
_HISTORY_DESCRIPTION = "Recent user utterances used only for MQE."


class RagRunRequest(BaseModel):
    """Request model for running a RAG pipeline search."""

    model_config = _REQUEST_CONFIG

    query: NonBlankText = Field(..., description=_QUERY_DESCRIPTION)
    history_context: HistoryContext = Field(
        default_factory=list, description=_HISTORY_DESCRIPTION
    )
    debug: bool = Field(
        default=False,
        description="Return intermediate outputs when true.",
    )


class RagDebugRequest(BaseModel):
    """Request model for rag_debug_pipeline (the run request without `debug`)."""

    model_config = _REQUEST_CONFIG

    query: NonBlankText = Field(..., description=_QUERY_DESCRIPTION)
    history_context: HistoryContext = Field(
        default_factory=list, description=_HISTORY_DESCRIPTION
    )


class RagListDocumentsRequest(BaseModel):
    """Request model for rag_list_documents."""

    model_config = _REQUEST_CONFIG

    # `SkipJsonSchema[None]` keeps `lang` a plain enum in the published schema while an
    # omitted or null value still means "no language filter".
    lang: SkipJsonSchema[None] | Literal["ja", "en"] = Field(
        default=None, description="Filter by language ('ja' or 'en')."
    )
    limit: int = Field(
        default=20,
        ge=LIMIT_MIN,
        le=LIMIT_MAX,
        strict=True,
        description=f"Max results ({LIMIT_MIN} to {LIMIT_MAX}, default 20).",
    )


class RagDeleteDocumentRequest(BaseModel):
    """Request model for rag_delete_document."""

    model_config = _REQUEST_CONFIG

    url: StrippedUrl = Field(..., description="Exact document URL to delete.")


class RagRunResponse(BaseModel):
    """Response model for a RAG pipeline run containing retrieved context."""

    query: str
    augmented_text: str = Field(
        description="Formatted RAG context block for LLM injection.",
    )
    selected_hits: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Final selected chunks; consumed by two-stage fetch callers.",
    )


class RagDebugResponse(RagRunResponse):
    """Extended response model that includes intermediate pipeline outputs."""

    queries: list[str] = Field(
        default_factory=list,
        description="MQE-expanded queries.",
    )
    merged_hits: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Hits after RRF merge.",
    )
    reranked_hits: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Hits after cross-encoder rerank.",
    )
    elapsed: dict[str, float] = Field(
        default_factory=dict,
        description="Per-step wall-clock seconds.",
    )
