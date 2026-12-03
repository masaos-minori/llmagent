#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/mdq_models.py

Pydantic models, and domain exceptions for mdq-mcp.

Dependency direction: mcp_servers.mdq.mdq_models → mcp_servers.request_contract, shared

The request models are the single source of the published tool contract: the bounds,
the search-mode value, and the property descriptions declared here are what
`build_input_schema()` publishes and what the handler validates, so the contract a
client discovers and the contract the server enforces cannot drift (REQ-001).
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import ClassVar, Literal, TypedDict

from db.config import CAPACITY_THRESHOLD_PAIRS
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)
from shared.capacity_metrics import check_pair_direction
from shared.config_field_types import (
    RULE_BOOL,
    RULE_INT,
    RULE_OPTIONAL_FLOAT,
    RULE_OPTIONAL_INT,
    RULE_STR_LIST,
    FieldRule,
    apply_field_rule,
)

from mcp_servers.request_contract import StrictRequestModel

# ──────────────────────────────────────────────────────────────────────────────
# Parsing TypedDicts
# ──────────────────────────────────────────────────────────────────────────────


class ParsedSection(TypedDict):
    """Parsed markdown section with heading hierarchy and content."""

    heading: str
    heading_level: int
    heading_path: str
    content: str
    start_line: int
    end_line: int
    ordinal: int
    parent_heading: str | None


class ChunkRecord(TypedDict):
    """Chunk record containing document metadata and content hash."""

    chunk_id: str
    doc_id: str
    source_path: str
    heading: str
    heading_path: str
    heading_level: int
    ordinal: int
    content: str
    normalized_content: str
    start_line: int
    end_line: int
    char_count: int
    token_count: int | None
    content_hash: str
    tags_json: str | None
    indexed_at: float | None


# ──────────────────────────────────────────────────────────────────────────────
# Domain exceptions
# ──────────────────────────────────────────────────────────────────────────────


class MdqServiceError(RuntimeError):
    """Raised on mdq service failures (index not ready, I/O error, etc.)."""


class MdqValidationError(MdqServiceError):
    """Validation errors: invalid input, bad regex, etc."""


class MdqAuthorizationError(MdqServiceError):
    """Authorization errors: unauthorized path access."""


class MdqNotFoundError(MdqServiceError):
    """Not found errors: file not found, chunk not found."""


class MdqIndexNotReadyError(MdqServiceError):
    """Index not ready errors: index missing, stale."""


class MdqDatabaseError(MdqServiceError):
    """Database errors: DB unavailable, migration failed."""


class MdqConsistencyError(MdqServiceError):
    """Consistency errors: FTS mismatch, data corruption."""


# ──────────────────────────────────────────────────────────────────────────────
# Stale-state vocabulary
# ──────────────────────────────────────────────────────────────────────────────

# The closed vocabulary health and outline share (REQ-004). `classify_stale_state()` is the only
# place a state is decided from a stored row plus a filesystem observation, and the SQL case in
# the Staleness helpers section reports the same states for the part a stored row can show on
# its own. Defined here so the response models can type the field with it.
StaleState = Literal["fresh", "stale", "missing", "unknown", "inconsistent"]

STALE_STATES: tuple[StaleState, ...] = (
    "fresh",
    "stale",
    "missing",
    "unknown",
    "inconsistent",
)


# ──────────────────────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────────────────────


class MdqConfig(BaseModel):
    """Validated mdq-mcp configuration loaded from `mdq_mcp_server.toml`.

    `db_path` is deliberately excluded — it has no meaningful range/type
    constraint beyond being a string and is handled separately by the caller.

    Every key is required: no field has an implicit default, so a payload that omits
    one is a validation failure rather than a silent fallback (REQ-007). The capacity
    fields are the scoped exception to that rule: they carry a `None` default, because an
    unconfigured metric must stay unassigned rather than force a level (REQ-003, AC-2).

    Field names carry the unit in the suffix, following the EventBus convention, so the key
    states its unit; the pair is validated by `check_pair_direction` when both sides are
    configured.
    """

    # Declared rule per key, so the model applies the same rule the startup loader uses
    # (REQ-001). The rule runs before pydantic's own coercion, so a recognized boolean
    # token is refused instead of coerced, and the error names the field path only (AC-6).
    # The capacity fields use the optional numeric rules because their unconfigured state is
    # a valid value, and the wildcard validator below looks every field up in this map, so
    # a capacity field cannot be added without registering its rule.
    _CONFIG_FIELD_RULES: ClassVar[dict[str, FieldRule]] = {
        "allowed_dirs": RULE_STR_LIST,
        "include_globs": RULE_STR_LIST,
        "exclude_globs": RULE_STR_LIST,
        "max_snippet_chars": RULE_INT,
        "max_chunk_chars": RULE_INT,
        "max_file_bytes": RULE_INT,
        "search_timeout_sec": RULE_INT,
        "max_results_limit": RULE_INT,
        "max_chars_per_chunk": RULE_INT,
        "max_total_result_chars": RULE_INT,
        "max_outline_items": RULE_INT,
        "max_grep_matches": RULE_INT,
        "max_chars_per_match": RULE_INT,
        "context_before": RULE_INT,
        "context_after": RULE_INT,
        "enable_grep": RULE_BOOL,
        "max_outline_depth": RULE_INT,
        "sqlite_busy_timeout": RULE_INT,
        # Capacity fields are optional, so an omitted key stays `None` and assigns no level.
        "db_size_warning_mb": RULE_OPTIONAL_INT,
        "db_size_critical_mb": RULE_OPTIONAL_INT,
        "wal_size_warning_mb": RULE_OPTIONAL_INT,
        "wal_size_critical_mb": RULE_OPTIONAL_INT,
        "free_disk_warning_mb": RULE_OPTIONAL_INT,
        "free_disk_critical_mb": RULE_OPTIONAL_INT,
        "growth_rate_warning_mb_per_hour": RULE_OPTIONAL_FLOAT,
        "growth_rate_critical_mb_per_hour": RULE_OPTIONAL_FLOAT,
        "retention_lag_warning_seconds": RULE_OPTIONAL_FLOAT,
        "retention_lag_critical_seconds": RULE_OPTIONAL_FLOAT,
    }

    allowed_dirs: list[str]
    include_globs: list[str]
    exclude_globs: list[str]
    max_snippet_chars: int = Field(gt=0)
    max_chunk_chars: int = Field(gt=0)
    max_file_bytes: int = Field(gt=0)
    search_timeout_sec: int = Field(gt=0)
    max_results_limit: int = Field(gt=0)
    max_chars_per_chunk: int = Field(gt=0)
    max_total_result_chars: int = Field(gt=0)
    max_outline_items: int = Field(gt=0)
    max_grep_matches: int = Field(gt=0)
    max_chars_per_match: int = Field(gt=0)
    context_before: int = Field(ge=0)
    context_after: int = Field(ge=0)
    enable_grep: bool
    max_outline_depth: int = Field(gt=0)
    sqlite_busy_timeout: int = Field(gt=0)

    # Capacity thresholds for `mdq.sqlite`, the store this process owns (Plan row 15). Optional
    # with no numeric default: values are unconfirmed (UNK-01), so an omitted key stays `None`,
    # which means unconfigured and assigns no level. `backup_age` is report-only and has no key
    # here, and integrity state has no threshold pair, so neither is a field. Field names match
    # `db.config.CapacityThresholds`, which is what the mdq process passes to
    # `build_capacity_thresholds()`.
    db_size_warning_mb: int | None = None
    db_size_critical_mb: int | None = None
    wal_size_warning_mb: int | None = None
    wal_size_critical_mb: int | None = None
    free_disk_warning_mb: int | None = None
    free_disk_critical_mb: int | None = None
    growth_rate_warning_mb_per_hour: float | None = None
    growth_rate_critical_mb_per_hour: float | None = None
    retention_lag_warning_seconds: float | None = None
    retention_lag_critical_seconds: float | None = None

    @model_validator(mode="after")
    def _check_capacity_pairs(self) -> MdqConfig:
        """Reject a configured capacity pair that contradicts its severity direction (REQ-002).

        The rule is not restated here: the validator calls the single definition in
        `scripts/shared/capacity_metrics.py`, the same one `db.config` and the Agent field
        registry use, so the startup build, the reload candidate, and this server reject the
        same pair the same way. A pair with either side unconfigured is not checked, because an
        unconfigured metric carries no invariant to violate. The pair table is `db.config`'s, so
        the field names cannot drift from the thresholds the builder produces.
        """
        for metric, warning_field, critical_field in CAPACITY_THRESHOLD_PAIRS:
            if warning_field not in self.model_fields_set:
                continue
            warning = getattr(self, warning_field)
            critical = getattr(self, critical_field)
            if warning is None or critical is None:
                continue
            check_pair_direction(metric, warning, critical)
        return self

    @field_validator("*", mode="before")
    @classmethod
    def _apply_declared_rule(cls, value: object, info: ValidationInfo) -> object:
        """Run the declared rule for the field before any coercion.

        Emptiness is not a type violation here: an empty `allowed_dirs` is the configured
        deny-all state, so the caller decides what an empty list means.
        """
        field_name = info.field_name
        if field_name is None:
            return value
        return apply_field_rule(
            cls._CONFIG_FIELD_RULES[field_name],
            value,
            field_name,
            allow_empty=True,
        )


# ──────────────────────────────────────────────────────────────────────────────
# Request models
# ──────────────────────────────────────────────────────────────────────────────


class ParseMarkdownRequest(BaseModel):
    """Pydantic model for parsing a markdown file into sections."""

    path: str


class SearchDocsRequest(StrictRequestModel):
    """Pydantic model for searching documents via BM25."""

    model_config = ConfigDict(strict=True)

    query: str = Field(..., description="Search query string")
    limit: int | None = Field(
        default=10,
        ge=1,
        le=100,
        description=(
            "Max results to fetch (default: 10). Bounded at the database layer by "
            "the server's configured max_results_limit — the effective SQL limit is "
            "min(limit, configured max_results_limit)."
        ),
    )
    mode: Literal["bm25"] | None = Field(
        default="bm25",
        description="Search mode: bm25 (only supported value)",
    )
    path_prefix: str | None = Field(default=None, description="Filter by path prefix")
    tag_filter: list[str] | None = Field(default=None, description="Filter by tags")
    heading_prefix: str | None = Field(
        default=None,
        description="Filter by heading prefix",
    )
    max_results_limit: int | None = Field(
        default=None,
        ge=1,
        le=100,
        description=(
            "Secondary display cap applied after the SQL-layer limit; if smaller "
            "than the effective limit derived from 'limit', further restricts how "
            "many results are shown (default: use server config value)."
        ),
    )
    max_total_result_chars: int | None = Field(
        default=None,
        ge=1,
        le=100000,
        description="Max total characters in response (default: use config value)",
    )


class GetChunkRequest(StrictRequestModel):
    """Pydantic model for retrieving a single chunk by ID.

    `with_neighbors` was removed: `MdqService.get_chunk()` never used it (REQ-005), so
    the field is no longer part of the contract and an argument that sends it is a
    validation error.
    """

    model_config = ConfigDict(strict=True)

    chunk_id: str = Field(..., description="Chunk ID")
    max_chars_per_chunk: int | None = Field(
        default=None,
        ge=1,
        le=10000,
        description="Max characters in chunk content (default: use config value)",
    )


class OutlineRequest(StrictRequestModel):
    """Pydantic model for generating an outline from a markdown file."""

    model_config = ConfigDict(strict=True)

    path: str = Field(..., description="File path")
    max_outline_items: int | None = Field(
        default=500,
        ge=1,
        le=500,
        description="Max outline items (default: use config value)",
    )
    max_depth: int | None = Field(
        default=6,
        ge=1,
        le=6,
        description="Max heading depth to include (default: use config value)",
    )


class IndexPathsRequest(StrictRequestModel):
    """Pydantic model for indexing specified paths."""

    model_config = ConfigDict(strict=True)

    # `min_length` is declared here, not on the other list fields: the published
    # contract advertises `minItems: 1` only for the two write tools' `paths`.
    paths: list[str] = Field(..., min_length=1, description="Paths to index")
    dry_run: bool = Field(
        default=False,
        description="Preview the planned effect without writing (default: false)",
    )


class RefreshIndexRequest(StrictRequestModel):
    """Pydantic model for refreshing the index for specified paths."""

    model_config = ConfigDict(strict=True)

    paths: list[str] = Field(..., min_length=1, description="Paths to refresh")
    force: bool = Field(
        default=False,
        description="Force full re-index regardless of changes (default: false)",
    )
    dry_run: bool = Field(
        default=False,
        description="Preview the planned effect without writing (default: false)",
    )


class StatsRequest(StrictRequestModel):
    """Pydantic model for requesting index statistics (no parameters)."""

    model_config = ConfigDict(strict=True)

    pass


class GrepDocsRequest(StrictRequestModel):
    """Pydantic model for grep-style text search across indexed documents."""

    model_config = ConfigDict(strict=True)

    pattern: str = Field(..., description="Regex pattern")
    paths: list[str] | None = Field(default=None, description="Optional path filter")
    max_grep_matches: int | None = Field(
        default=200,
        ge=1,
        le=200,
        description="Max grep matches (default: 200)",
    )
    max_chars_per_match: int | None = Field(
        default=500,
        ge=1,
        le=500,
        description="Max chars per match snippet (default: 500)",
    )
    context_before: int | None = Field(
        default=2,
        ge=0,
        description="Context lines before match (default: 2)",
    )
    context_after: int | None = Field(
        default=2,
        ge=0,
        description="Context lines after match (default: 2)",
    )


# ──────────────────────────────────────────────────────────────────────────────
# Response models
# ──────────────────────────────────────────────────────────────────────────────


class SearchResultItem(BaseModel):
    """A single search result item with score and snippet."""

    chunk_id: str
    source_path: str
    heading: str
    heading_path: str
    score: float
    start_line: int
    end_line: int
    token_count: int | None
    snippet: str


class OutlineHeading(BaseModel):
    """A single heading entry in an outline response."""

    heading: str
    level: int
    heading_path: str
    chunk_id: str
    start_line: int
    end_line: int


class GrepDocMatch(BaseModel):
    """A single grep match result with source location, matched text, and context.

    `line_number` is the source-file line of the first stored content line, computed as
    `start_line + 1 + k` (UNK-03, decided 20261127), not a chunk-relative offset.
    """

    chunk_id: str
    source_path: str
    heading_path: str
    match_text: str
    line_number: int
    context_before_lines: list[str] = Field(default_factory=list)
    context_after_lines: list[str] = Field(default_factory=list)


# ──────────────────────────────────────────────────────────────────────────────
# Internal result wrapper
# ──────────────────────────────────────────────────────────────────────────────


class SearchResultResult(TypedDict):
    """Search result wrapper containing query and result items."""

    query: str | None
    results: list[SearchResultItem]
    matched_count: int  # exact count of rows matching the query, no LIMIT applied
    shown_count: int  # len(results) — rows actually returned after effective_limit


# Closed vocabulary for the per-file processing result (REQ-001, REQ-007). A value outside
# one of these sets is a construction error, so no caller can report an outcome the audit
# surface does not recognize.
FILE_OUTCOME_STATUSES: frozenset[str] = frozenset(
    {
        "indexed",
        "skipped_unchanged",
        "skipped_size_limit",
        "skipped_no_content",
        "failed",
    }
)

FILE_OUTCOME_REASON_CODES: frozenset[str] = frozenset(
    {
        "unchanged",
        "size_limit",
        "no_content",
        "file_disappeared",
        "write_failure",
        "invalid_frontmatter",
    }
)


class FileOutcome(BaseModel):
    """Per-file processing result: what happened to one file, and why.

    `path` is the root-relative POSIX path, never an absolute path, so the record stays
    inside the audit rule that persistent output carries no absolute path.
    """

    path: str
    status: str
    reason_code: str | None = None
    warning_codes: list[str] = Field(default_factory=list)
    warning_count: int = 0
    char_count: int = 0  # decoded characters, kept distinct from the byte gate

    @field_validator("status")
    @classmethod
    def _status_is_known(cls, value: str) -> str:
        if value not in FILE_OUTCOME_STATUSES:
            raise ValueError(f"status {value!r} is outside the closed status set")
        return value

    @field_validator("reason_code")
    @classmethod
    def _reason_code_is_known(cls, value: str | None) -> str | None:
        if value is not None and value not in FILE_OUTCOME_REASON_CODES:
            raise ValueError(
                f"reason code {value!r} is outside the closed reason-code set"
            )
        return value

    @field_validator("warning_codes")
    @classmethod
    def _warning_codes_are_known(cls, values: list[str]) -> list[str]:
        for code in values:
            if code not in FILE_OUTCOME_REASON_CODES:
                raise ValueError(
                    f"warning code {code!r} is outside the closed reason-code set"
                )
        return values


# ──────────────────────────────────────────────────────────────────────────────
# Outcome text (REQ-003)
# ──────────────────────────────────────────────────────────────────────────────

# The two texts an index or refresh run reports. Success is reported only when the run
# finished the work it discovered; anything short of that reports `partial_success`. An
# all-failed run reports neither: its callers raise MdqServiceError.
SUCCESS_TEXT = "Indexing complete"
PARTIAL_SUCCESS_TEXT = "partial_success"


def outcome_text(
    *,
    committed_files: int,
    discovered_files: int,
    skipped_files: int,
    failed_files: int,
    skipped_paths: int,
    failed_paths: int,
    unchanged_files: int = 0,
) -> str:
    """Render the outcome text from counters, not from the absence of an exception.

    Full success means no file or path failed and everything left over was unchanged: an
    unchanged file is completed refresh work, so it does not make a run partial. A path
    skipped before any file was read (nonexistent, non-Markdown) breaks it.
    """
    full_success = (
        committed_files == discovered_files - unchanged_files
        and skipped_files == unchanged_files
        and failed_files == 0
        and failed_paths == 0
        and skipped_paths == unchanged_files
    )
    return SUCCESS_TEXT if full_success else PARTIAL_SUCCESS_TEXT


# ──────────────────────────────────────────────────────────────────────────────
# Staleness helpers
# ──────────────────────────────────────────────────────────────────────────────


def is_stale(mtime_ns: int, indexed_at: float) -> bool:
    """True if the file's on-disk mtime (ns) is newer than the last indexed_at (s, time.time())."""
    return mtime_ns > int(indexed_at * 1e9)


def classify_stale_state(
    doc_row: Mapping[str, object] | None, current_stat: os.stat_result | None
) -> StaleState:
    """Map one stored document row and the current filesystem observation to one state.

    `inconsistent` when the document row is absent (an orphan chunk), `unknown` when the stored
    row cannot be compared, `missing` when the path no longer exists, `stale` through
    `is_stale()` on the current observation, and `fresh` otherwise. The unknown branch is checked
    before the filesystem branch so this function and `STALE_STATE_SQL_CASE` decide the same state
    for the same row; SQL compares the stored mtime, which is the observation recorded at index
    time, so the two agree whenever the stored row still describes the file.
    """
    if doc_row is None:
        return "inconsistent"
    stored_mtime_ns = doc_row["mtime_ns"]
    stored_indexed_at = doc_row["indexed_at"]
    if (
        not isinstance(stored_mtime_ns, (int, float))
        or not isinstance(stored_indexed_at, (int, float))
        or not doc_row["path_mtime_fingerprint"]
        or not doc_row["source_content_hash"]
    ):
        # A stored row whose fields cannot be compared cannot be classified from the row alone.
        return "unknown"
    if current_stat is None:
        return "missing"
    if is_stale(int(current_stat.st_mtime_ns), float(stored_indexed_at)):
        return "stale"
    return "fresh"


# The SQL view of the same vocabulary: the states a stored row shows without a filesystem read,
# so `missing` never appears here. The stale branch is the same comparison as `is_stale()`, and a
# row whose stored fields cannot be compared is the unknown state in both readings (REQ-004). The
# NULL branch mirrors the Python guard; production rows are NOT NULL, so it covers fixture rows.
STALE_SQL_CONDITION: str = (
    "mtime_ns IS NOT NULL AND indexed_at IS NOT NULL "
    "AND path_mtime_fingerprint <> '' AND source_content_hash <> '' "
    "AND mtime_ns > CAST(indexed_at * 1e9 AS INTEGER)"
)

STALE_STATE_SQL_CASE: str = (
    "CASE "
    "WHEN mtime_ns IS NULL OR indexed_at IS NULL "
    "OR path_mtime_fingerprint = '' OR source_content_hash = '' THEN 'unknown' "
    f"WHEN {STALE_SQL_CONDITION} THEN 'stale' "
    "ELSE 'fresh' END"
)

# Chunks with no document row are the inconsistent state, which is the part of the vocabulary a
# query can see without the filesystem.
ORPHAN_CHUNK_SQL_CONDITION: str = (
    "NOT EXISTS (SELECT 1 FROM documents WHERE documents.doc_id = chunks.doc_id)"
)
