"""scripts/agent/services/models.py

Immutable DTO models for the agent/services subsystem.

Imports from db.models, shared.config_field_types, agent.services.enums,
and agent.services.exceptions; the db-layer DTO
WalCheckpointCounts is defined in db.models and re-exported here for agent-layer
callers. Hosts session value types, including SessionTarget, alongside
DeletedRow.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from db.models import (
    ConsistencyFinding,
    RagConsistencyReport,
    WalCheckpointCounts,
)
from shared.config_field_types import (
    ConfigFieldTypeError,
    strict_mapping,
    strict_str_list,
)

from agent.services.enums import (
    ConversationActionType,
    ExportFormat,
    McpAvailability,
    McpTier,
)
from agent.services.exceptions import ConfigReloadValidationError
from agent.shared.health_models import HealthInterpretation


@dataclass(frozen=True)
class ProcessInfoSnapshot:
    """Read-only snapshot of an HTTP MCP subprocess's runtime state."""

    server_key: str
    managed: bool
    pid: int | None
    pgid: int | None
    running: bool
    last_exit_code: int | None
    # Logical identifier for the stderr log (for example "srv/stderr.log"), never an
    # absolute filesystem path. The producer is the snapshot builder in
    # scripts/agent/http_lifecycle.py; an untracked server yields an empty string.
    stderr_log: str
    termination_outcome: str | None = None


@dataclass(frozen=True)
class SessionTitleResult:
    """Result of generating a session title."""

    title: str


@dataclass(frozen=True)
class McpProbeResult:
    """Result of probing a single MCP server's health status.

    Fields:
        key: Server identifier/key
        transport: Transport type string
        startup_mode: Startup mode string
        auth: Whether authentication is enabled
        tier: Tool safety tier classification
        role: Server role string
        availability: Availability status enum
        health: Health state string
        endpoint: Resolved endpoint string
        sandbox_backend: Sandbox backend identifier
        managed: Whether the server is managed
        pid: Process ID of the server
        pgid: Process group ID of the server
        running: Whether the server process is currently running
        lifecycle_state: Current lifecycle state string
        last_exit_code: Exit code of the last server process run
        last_shutdown_result: Result of the last shutdown operation
        restart_recommended: Whether a restart is recommended
        operator_action_required: Whether manual intervention is needed
        health_reason: Reason for current health state
        stderr_log: Stderr log content from the server process
        reachable: Whether the HTTP endpoint was reachable
        body: Raw /health response body (dict or empty dict on failure)
        self_reported_status: Status value reported by the /health response
        dependency_summary: List of failed dependency descriptions
        details_summary: List of detail entry descriptions
        parse_failure_reason: Reason why the /health body could not be parsed
        static_visibility: Whether the server's tools are statically visible to the
            LLM (config-derived; False when startup_mode=none)
        interpretation: Structured interpretation of the /health body, carried from
            the probe so the formatter does not re-interpret; None only when
            interpretation raised on the probed body
    """

    key: str
    transport: str
    startup_mode: str
    auth: bool
    tier: McpTier
    role: str
    availability: McpAvailability
    health: str
    endpoint: str
    sandbox_backend: str = ""
    managed: bool = False
    pid: int | None = None
    pgid: int | None = None
    running: bool | None = None
    lifecycle_state: str = ""
    last_exit_code: int | None = None
    last_shutdown_result: str = ""
    restart_recommended: bool = False
    operator_action_required: bool = False
    health_reason: str = ""
    stderr_log: str = ""
    reachable: bool = True
    body: dict[str, object] = field(default_factory=dict)
    self_reported_status: str = ""
    dependency_summary: list[str] = field(default_factory=list)
    details_summary: list[str] = field(default_factory=list)
    parse_failure_reason: str | None = None
    static_visibility: bool = True
    interpretation: HealthInterpretation | None = None


@dataclass(frozen=True)
class SessionRestoreResult:
    """Result of restoring a session from the database.

    ``fetched`` rows were read from the DB, ``synthesized`` tool rows were added to
    pair interrupted tool calls, ``dropped`` rows failed validation, and ``restored``
    is the length of the rebuilt in-memory history.
    """

    session_id: int
    fetched: int = 0
    synthesized: int = 0
    dropped: int = 0
    restored: int = 0


@dataclass(frozen=True)
class DeletedRow:
    """A single deleted message row's identity, returned by the DB-side undo."""

    message_id: int
    role: str
    content: str | None
    tool_call_id: str | None


@dataclass(frozen=True)
class SessionTarget:
    """Immutable identity of a session at one point in time.

    A task that must write into the session that created it carries a target and
    is refused when the live session id or generation no longer matches.
    """

    session_id: int | None
    generation: int


@dataclass(frozen=True)
class UndoResult:
    """Result of undoing a conversation action.

    `block_reason` is set when the undo was refused because the last turn is at or
    before the compression boundary; otherwise it is `None`.

    `deleted_rows` carries the exact rows the DB deleted (ascending `message_id`);
    the memory side trims to this set to converge memory/DB to parity.
    """

    n_removed: int
    block_reason: str | None = None
    deleted_rows: list[DeletedRow] = field(default_factory=list)


@dataclass(frozen=True)
class ConversationActionResult:
    """Result of executing a conversation action."""

    action: ConversationActionType
    message: str


@dataclass(frozen=True)
class ContextStateView:
    """Current context state view including character/token budgets and compression info."""

    total_chars: int
    compress_limit: int
    n_msgs: int
    sys_preview: str
    compress_count: int
    token_is_exact: bool
    token_estimate: int | None
    token_limit: int
    tokenize_configured: bool
    git_branch: str | None
    git_commit: str | None
    breakdown: ContextBudget
    fallback_truncate_count: int = 0
    partial_completions: int = 0
    repo_status: str = ""


@dataclass(frozen=True)
class DbStats:
    """Database statistics including document, chunk, session, and message counts."""

    docs: int
    chunks: int
    sessions: int
    messages: int


@dataclass(frozen=True)
class DbHealth:
    """Database health check result including integrity, WAL pages, and size."""

    integrity_ok: bool
    wal_pages: int
    size_bytes: int


@dataclass(frozen=True)
class DbCheckpointResult:
    """Result of a database checkpoint operation.

    `verified` is the postcondition result, so a caller cannot report success without
    having measured it (REQ-004). `interrupted` records a run stopped by the job's
    cancellation event, which is never a success.

    `journal_mode` and `wal_size_bytes` are the values measured after the checkpoint,
    not the values the run itself reported.
    """

    mode: str
    pages_written: int
    verified: bool = False
    interrupted: bool = False
    journal_mode: str = ""
    wal_size_bytes: int = 0


@dataclass(frozen=True)
class DbVacuumResult:
    """Result of a vacuum run; the page counts are measured by the postcondition.

    `pages_reclaimed` is the delta between the page count measured before the run and the
    page count measured after it; `verified` is true only when the postcondition showed
    no pages left to reclaim.
    """

    mode: str
    verified: bool = False
    interrupted: bool = False
    page_count_before: int = 0
    page_count_after: int = 0
    pages_reclaimed: int = 0


@dataclass(frozen=True)
class DbPurgeResult:
    """Result of purging old sessions from the database.

    `rows_before` and `rows_after` are the row counts read before and after the delete,
    so `verified` means the re-count agreed with the rows the run reported as removed.
    """

    sessions_removed: int
    kept_active_session: int | None = None  # id exempted from retention, None otherwise
    verified: bool = False
    interrupted: bool = False
    rows_before: int = 0
    rows_after: int = 0


@dataclass(frozen=True)
class RetentionRunResult:
    """Result of one Episodic retention run.

    `result` is the terminal outcome the run reached (`completed`, `interrupted`, or
    `failed`), and `blocked` counts the rows the protection rules or the fail-closed type
    rule kept, so a run reports protection decisions rather than only deletions.
    `verified` means the post-run re-count agreed with the rows the run reported as
    deleted, the same meaning `DbPurgeResult.verified` has; an interrupted run is never
    verified.
    """

    result: str
    deleted: int
    blocked: int = 0
    failure_reason: str = ""
    verified: bool = False
    interrupted: bool = False


@dataclass(frozen=True)
class DbRecoverResult:
    """Result of a database recovery attempt.

    `post_check` is the integrity result measured after the run; `verified` is true only
    when that re-check passed, so a recovery cannot report success from the pre-run check.
    """

    integrity_ok: bool
    recovered: bool
    detail: str
    logical_ok: bool | None = None
    verified: bool = False
    interrupted: bool = False
    post_check: str = ""


@dataclass(frozen=True)
class RagConsistencyResult:
    """RAG consistency check result with issues, detailed report, and severity.

    `findings` carries the structured per-finding severity/repair actions;
    `fatal_count`/`degraded_count` summarize them so callers can route by severity
    without text-parsing the issue strings.
    """

    is_consistent: bool
    issues: list[str]
    report: RagConsistencyReport
    findings: tuple[ConsistencyFinding, ...] = ()
    fatal_count: int = 0
    degraded_count: int = 0


@dataclass(frozen=True)
class RagFtsRebuildResult:
    """Result of an FTS index rebuild, with the counts the postcondition measured.

    `chunks` and `fts_rows` are read after the insert and the commit, so `verified` means
    the index matches the chunk table, not that the insert ran. A run stopped by the job's
    cancellation event reports the state it was in, never a count it did not measure (REQ-004).
    """

    rows_inserted: int = 0
    chunks: int = 0
    fts_rows: int = 0
    verified: bool = False
    interrupted: bool = False


@dataclass(frozen=True)
class RagVecPruneResult:
    """Result of the orphan-vector prune, with the counts the run measured.

    `pruned` is the number of `chunks_vec` rows the run removed and `remaining` the rows
    the commit left. `verified` means the counts were read after the commit, so a run
    stopped by the job's cancellation event reports the state it was in, never a count it
    did not measure (REQ-004).
    """

    pruned: int = 0
    remaining: int = 0
    verified: bool = False
    interrupted: bool = False


@dataclass(frozen=True)
class ExportResult:
    """Result of exporting session data in a specific format."""

    n_messages: int
    content: str
    format: ExportFormat


@dataclass
class ConfigReloadRequest:
    """Typed request for apply_config. All fields optional; missing fields are skipped.

    Each field carries one configuration section's payload, never a bare scalar: the
    declared type rule of a key inside a payload is enforced by the candidate build
    (`build_agent_config(cfg_override=...)`), which names the field and the rule it
    violated (REQ-011).  `__post_init__` enforces the shape the field name declares,
    so a request cannot carry a raw value of the wrong shape (REQ-005).

    Raises:
        ConfigReloadValidationError: A supplied payload is not the section shape its
            field name declares.
    """

    mcp_servers: Mapping[str, Mapping[str, Any]] | None = field(default=None)
    approval: Mapping[str, Any] | None = field(default=None)
    llm: Mapping[str, Any] | None = field(default=None)
    masked_fields: list[str] | None = field(default=None)
    rag_tool: Mapping[str, Any] | None = field(default=None)
    sse: Mapping[str, Any] | None = field(default=None)

    def __post_init__(self) -> None:
        """Reject a payload that is not the section shape its field name declares."""
        for section in ("mcp_servers", "approval", "llm", "rag_tool", "sse"):
            payload = getattr(self, section)
            if payload is None:
                continue
            try:
                strict_mapping(payload, section, allow_empty=True)
            except ConfigFieldTypeError as exc:
                raise ConfigReloadValidationError(str(exc)) from exc
        if self.masked_fields is not None:
            # masked_fields is not a registry entry; it keeps its list[str] shape.
            try:
                strict_str_list(self.masked_fields, "masked_fields", allow_empty=True)
            except ConfigFieldTypeError as exc:
                raise ConfigReloadValidationError(str(exc)) from exc


# ── Re-exports from db.models (available to agent-layer callers) ──────────────

__all__ = [
    "WalCheckpointCounts",
]


# ── Agent-layer-only DTOs ─────────────────────────────────────────────────────


@dataclass(frozen=True)
class SessionRow:
    """One row from session.list_sessions(): session_id, title, created_at, is_current, message_count."""

    session_id: int
    title: str | None
    created_at: str
    is_current: bool
    message_count: int


@dataclass(frozen=True)
class ContextBudget:
    """Per-category character and token counts for /context budget breakdown.

    Character counts (*system*, *history*, *tool_messages*) are always present.
    Token estimates are ``None`` when the source is exact (LLM usage or
    /tokenize endpoint); they are populated only when a category-aware fallback
    estimate is used.

    ``token_reserve`` and ``token_margin`` are the budget values the view computed,
    ``None`` when nothing was resolved for them. Keys of ``percentages`` are the
    budget category names, so the same order the budget model defines is what a
    reader prints. Every field here is a count: nothing in this model can carry
    message text.
    """

    system: int
    history: int
    tool_messages: int
    token_system: int | None = None
    token_history: int | None = None
    token_tool_messages: int | None = None
    token_reserve: int | None = None
    token_margin: int | None = None
    percentages: Mapping[str, int] = field(default_factory=dict)
