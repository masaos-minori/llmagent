#!/usr/bin/env python3
"""scripts/agent/config_dataclasses.py

All configuration dataclass definitions for the agent pipeline.

Defines:
  LLMConfig       - LLM communication and context management settings
  ToolConfig      - Tool execution, caching, approval policy, and prompt settings
  MemoryConfig    - Episodic Memory layer settings
  RepositoryContextConfig - Read-only repository-file context settings; its source entries are
              RepositoryContextSourceConfig
  MCPConfig       - MCP server lifecycle settings
  ApprovalConfig  - Risk-based tool approval policy settings
  ObservabilityConfig - OpenTelemetry tracing, audit logging, and structured log settings
  DiagnosticsConfig - Diagnostic storage encryption and retention settings
  MessageRoleConfig - Valid message roles for SessionMessageRepository
  AgentConfig     - Composite: composes 8 domain-specific sub-configs + the resolved DbConfig

The `db` field is the typed configuration the Agent process owns for the three
SQLite databases. `build_agent_config()` builds it from the configuration mapping
via `db.config.build_db_config()`; consumers read `cfg.db` and pass it to
`SQLiteHelper`, so no `scripts/db/` module loads `agent.toml` itself (REQ-003).

Import from here:  from agent.config_dataclasses import AgentConfig, LLMConfig, ...
"""

from __future__ import annotations

from dataclasses import dataclass, field

from db.config import CapacityThresholds, DbConfig
from db.maintenance import DbMaintenanceConfig
from shared.mcp_config import McpServerConfig
from shared.mcp_dedup_config import DEFAULT_PENDING_TIMEOUT_MINUTES
from shared.memory_defaults import (
    MEMORY_DEDUP_THRESHOLD,
    MEMORY_EMBED_TIMEOUT_SEC,
    MEMORY_FTS_LIMIT,
    MEMORY_MAX_CONTENT_CHARS,
    MEMORY_MAX_EVENTS_PER_SESSION,
    MEMORY_MAX_INJECT_EPISODIC,
    MEMORY_RECENCY_DAYS,
    MEMORY_RRF_K,
    MEMORY_VECTOR_MAX_DISTANCE,
)

from agent.services.config_validators import (
    validate_diagnostics_encryption_key as _v_diag_key,
)
from agent.services.config_validators import (
    validate_diagnostics_retention_days as _v_diag_retention,
)
from agent.services.config_validators import (
    validate_diagnostics_sensitive_fields as _v_diag_fields,
)
from agent.services.config_validators import (
    validate_llm_budget_warn_ratio as _v_llm_bwr,
)
from agent.services.config_validators import (
    validate_llm_context_protected_tokens as _v_llm_cpt,
)
from agent.services.config_validators import (
    validate_llm_context_watermarks as _v_llm_wm,
)
from agent.services.config_validators import (
    validate_llm_context_window_tokens as _v_llm_cwt,
)
from agent.services.config_validators import (
    validate_llm_max_tokens as _v_llm_mt,
)
from agent.services.config_validators import (
    validate_llm_reserve_covers_max_tokens as _v_llm_rcm,
)
from agent.services.config_validators import (
    validate_llm_response_reserve_tokens as _v_llm_rrt,
)
from agent.services.config_validators import (
    validate_llm_retry_base_delay as _v_llm_rbd,
)
from agent.services.config_validators import (
    validate_llm_safety_margin_tokens as _v_llm_smt,
)
from agent.services.config_validators import (
    validate_llm_sse_heartbeat_timeout as _v_llm_shrt,
)
from agent.services.config_validators import (
    validate_llm_sse_malformed_retry as _v_llm_smr,
)
from agent.services.config_validators import (
    validate_llm_sse_reconnect_max as _v_llm_srm,
)
from agent.services.config_validators import (
    validate_llm_temperature as _v_llm_temp,
)
from agent.services.config_validators import (
    validate_memory_embed_dim as _v_mem_dim,
)
from agent.services.config_validators import (
    validate_memory_embed_timeout_sec as _v_mem_met,
)
from agent.services.config_validators import (
    validate_memory_fts_limit as _v_mem_fts,
)
from agent.services.config_validators import (
    validate_memory_max_content_chars as _v_mem_mcc,
)
from agent.services.config_validators import (
    validate_memory_max_inject_episodic as _v_mem_mie,
)
from agent.services.config_validators import (
    validate_memory_recall_unscoped as _v_mem_unscoped,
)
from agent.services.config_validators import (
    validate_memory_recency_days as _v_mem_rec,
)
from agent.services.config_validators import (
    validate_memory_rrf_k as _v_mem_rrf,
)
from agent.services.config_validators import (
    validate_memory_vector_max_distance as _v_mem_vmd,
)
from agent.services.config_validators import (
    validate_progress_stagnation_window as _v_tool_psw,
)
from agent.services.config_validators import (
    validate_tool_cycle_detect_window as _v_tool_cdw,
)
from agent.services.config_validators import (
    validate_tool_dedup_max_repeats as _v_tool_dm,
)
from agent.services.config_validators import (
    validate_tool_error_max_consecutive as _v_tool_emc,
)
from agent.services.config_validators import (
    validate_tool_error_retry_max as _v_tool_erm,
)

# Default tables of ToolConfig and ApprovalConfig; the dataclass factories copy them.
_DEFAULT_PLAN_BLOCKED_TOOLS: list[str] = [
    "write_file",
    "create_directory",
    "delete_file",
    "delete_directory",
]
_DEFAULT_PROTECTED_PATHS: list[str] = [
    "/opt/",
    "/etc/",
    "/boot/",
    "/usr/",
    "/bin/",
    "/sbin/",
]
_DEFAULT_SHELL_SAFE_PREFIXES: list[str] = [
    "ls",
    "cat",
    "echo",
    "pwd",
    "find",
    "grep",
]


@dataclass
class LLMConfig:
    """LLM communication and context management settings."""

    llm_url: str = ""
    http_timeout: float = 30.0
    llm_retry_base_delay: float = 1.0
    llm_temperature: float = 0.2
    llm_max_tokens: int = 1024
    title_llm_temperature: float = 0.1
    title_llm_max_tokens: int = 20
    sse_heartbeat_timeout: float = 30.0
    sse_malformed_retry: int = 2
    sse_reconnect_max: int = 1
    llm_stream_retry_on_heartbeat_timeout: bool = True
    llm_stream_retry_on_malformed_chunk: bool = False
    tokenize_url: str = ""
    # Budget model inputs. None is the automatic-value marker, meaning "derive from
    # the window"; a configured value is validated as positive by the validators.
    llm_context_window_tokens: int | None = None
    llm_response_reserve_tokens: int | None = None
    llm_safety_margin_tokens: int | None = None
    # Reduction of the payload (ADR-021): it starts above the high watermark and
    # stops at the low one, both fractions of the variable token budget.
    context_high_watermark: float = 0.8
    context_low_watermark: float = 0.6
    context_protected_tokens: int = 4000
    budget_warn_ratio: float = 0.8
    # Compression LLM parameters (mirrors title_llm_* pattern, no validators per repo convention)
    llm_compress_temperature: float = 0.3
    llm_compress_max_tokens: int = 300

    def __post_init__(self) -> None:
        """Validate LLM configuration fields after initialization."""
        _v_llm_wm(self)
        _v_llm_cpt(self)
        _v_llm_bwr(self)
        _v_llm_rbd(self)
        _v_llm_temp(self)
        _v_llm_mt(self)
        _v_llm_shrt(self)
        _v_llm_smr(self)
        _v_llm_srm(self)
        _v_llm_cwt(self)
        _v_llm_rrt(self)
        _v_llm_rcm(self)
        _v_llm_smt(self)


@dataclass
class ToolConfig:
    """Tool execution, approval policy, and prompt settings."""

    # Forces build_execution_groups() to emit one sequential phase per call (in
    # original order, reason "forced_serial") instead of its normal phase-building/
    # conflict-graph logic. No longer selects between two execution engines — both
    # force_serial=True and False now run through the single DAG path
    # (agent/tool_runner.py::_execute_with_dag()).
    serial_tool_calls: bool = False
    tool_dedup_max_repeats: int = 3
    # Window size for cyclic planning detection; 0 disables
    tool_cycle_detect_window: int = 2
    tool_error_max_consecutive: int = 3
    # Max retries for an (name, args) combo that returned an error; > 0 enables
    # retry suppression, <= 0 disables it. Default 1 (enabled).
    tool_error_retry_max: int = 1
    # Window size for progress stagnation detection; 0 disables
    progress_stagnation_window: int = 3
    # Max consecutive empty tool results within a turn; > 0 enables
    # empty-result repeat detection, <= 0 disables it. Default 0 (disabled).
    tool_empty_result_max_repeats: int = 0
    # Max consecutive server-unavailable hints for one server within a turn;
    # > 0 enables unavailable-repeat detection, <= 0 disables it. Default 0
    # (disabled). Independent of tool_empty_result_max_repeats.
    tool_unavailable_repeat_max_repeats: int = 0
    # Per-server concurrent call limit; empty = unlimited
    tool_concurrency_limits: dict[str, int] = field(default_factory=dict)
    # Argument fields to redact in console output
    masked_fields: list[str] = field(
        default_factory=lambda: ["content", "old_text", "new_text"]
    )
    # Tools blocked in plan mode in addition to every tool whose
    # declared agent_safety_tier is not READ_ONLY (see agent.tool_policy)
    plan_blocked_tools: list[str] = field(
        default_factory=lambda: list(_DEFAULT_PLAN_BLOCKED_TOOLS),
    )
    max_tool_turns: int = 5
    # Max tokens of a tool result injected into LLM context
    tool_result_max_llm_tokens: int = 2000
    # Max total tokens of all tool results within one turn
    tool_results_turn_max_tokens: int = 12000
    # Exposure contract is mode-dependent (tool_policy_mode): empty is valid and
    # non-denying in discovered, but fatal in explicit_allowlist. Non-empty limits
    # visibility to the listed tools in both modes.
    allowed_tools: list[str] = field(default_factory=list)
    tool_policy_mode: str = "explicit_allowlist"
    disabled_tools: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate tool configuration fields after initialization."""
        _v_tool_dm(self)
        _v_tool_cdw(self)
        _v_tool_emc(self)
        _v_tool_erm(self)
        _v_tool_psw(self)


@dataclass
class MemoryConfig:
    """Episodic Memory layer settings."""

    use_memory_layer: bool = True
    memory_max_inject_episodic: int = MEMORY_MAX_INJECT_EPISODIC
    # Enable embedding generation and KNN search
    memory_embed_enabled: bool = True
    # Embedding endpoint; owned by the Memory section
    memory_embed_url: str = ""
    # Expected embedding dimension of the Memory vectors; must equal the store
    # constant 1024 (scripts/shared/vector_validation.py), which the startup check compares
    memory_embed_dim: int = 1024
    # L2 distance below which a nearest neighbor is recorded as `duplicate_of`; the cosine
    # reading assumes normalized vectors. 0.3 is provisional until calibrated on real events.
    memory_dedup_threshold: float = MEMORY_DEDUP_THRESHOLD
    # Max chars per extracted memory entry
    memory_max_content_chars: int = MEMORY_MAX_CONTENT_CHARS
    # Timeout per embedding HTTP call
    memory_embed_timeout_sec: float = MEMORY_EMBED_TIMEOUT_SEC
    # FTS5 candidate limit before rescoring
    memory_fts_limit: int = MEMORY_FTS_LIMIT
    # RRF fusion constant
    memory_rrf_k: int = MEMORY_RRF_K
    # Vector hits farther than this are not recalled; 0 disables the floor
    memory_vector_max_distance: float = MEMORY_VECTOR_MAX_DISTANCE
    # Recency window in days for boost calculation
    memory_recency_days: float = MEMORY_RECENCY_DAYS
    # When true, reject non-local embed_url — local-only safety mode
    memory_local_only: bool = False
    # Recall memories stored without a repository identity
    memory_recall_unscoped: bool = True
    # Canonical per-session event limit (amem003 REQ-004)
    memory_max_events_per_session: int = MEMORY_MAX_EVENTS_PER_SESSION
    # Retention period in days per event type; age alone never authorizes deletion,
    # and 0 or a negative value is rejected by the validator
    memory_episodic_retention_periods: dict[str, int] = field(
        default_factory=lambda: {
            "failure": 180,
            "resolution": 180,
            "review_finding": 180,
            "investigation_result": 90,
            "work_result": 90,
            "decision_history": 365,
        }
    )
    # Rows removed per transaction; 0 or a negative value is rejected by the validator
    memory_episodic_retention_batch_size: int = 500
    # Rows removable in one run; must be at least the batch size, 0 or a negative
    # value is rejected by the validator
    memory_episodic_retention_max_rows_per_cycle: int = 1000
    # Events at or above this importance are protected; 0 or a negative value and a
    # value above the column range 1.0 are rejected by the validator
    memory_episodic_retention_importance_threshold: float = 0.8
    # Days added to the period per recurrence; 0 means no extension. The candidate
    # value is unapproved (UNK-001), so no unapproved number is a code default here
    memory_episodic_retention_recurrence_step: int = 0

    def __post_init__(self) -> None:
        """Validate memory configuration fields after initialization."""
        _v_mem_fts(self)
        _v_mem_rrf(self)
        _v_mem_rec(self)
        _v_mem_mie(self)
        _v_mem_mcc(self)
        _v_mem_met(self)
        _v_mem_dim(self)
        _v_mem_unscoped(self)
        _v_mem_vmd(self)
        if self.memory_embed_enabled and not self.memory_embed_url:
            raise ValueError(
                "memory_embed_enabled=True requires memory_embed_url to be non-empty",
            )


@dataclass(frozen=True)
class RepositoryContextSourceConfig:
    """One configured Repository Context source file.

    Data only: the path, limit, and authority rules are enforced by
    agent.services.config_validators before any file is read (REQ-001).
    """

    path: str
    required: bool = False
    # Restricted to the approved set by the validator that owns the constant
    authority: str = "observed"
    max_chars: int = 0


@dataclass(frozen=True)
class RepositoryContextConfig:
    """Repository Context settings: read-only repository files, never persisted."""

    repository_context_enabled: bool = False
    repository_context_sources: list[RepositoryContextSourceConfig] = field(
        default_factory=list
    )
    repository_context_max_files: int = 0
    repository_context_max_total_chars: int = 0
    # Token budget of the sections selected for one turn; 0 selects none.
    repository_context_max_tokens: int = 4000
    # The only approved behavior is the atomic candidate-snapshot model (ADR-008)
    repository_context_reload_behavior: str = "atomic_candidate"


@dataclass
class MCPConfig:
    """MCP server lifecycle settings."""

    mcp_servers: dict[str, McpServerConfig] = field(default_factory=dict)


@dataclass
class ApprovalConfig:
    """Risk-based tool approval policy settings.

    Agentcfg003 REQ-005: the per-tool maps (`approval_risk_rules`,
    `approval_resource_keys`, `approval_dry_run_tools`, `tool_safety_tiers`)
    are removed — tool tier, risk, resource keys and dry-run capability are
    declared by each tool's producer and read from the live RuntimeToolRegistry.
    """

    # File path prefixes that escalate any operation to "high" risk
    approval_protected_paths: list[str] = field(
        default_factory=lambda: list(_DEFAULT_PROTECTED_PATHS),
    )
    # GitHub branch names where write operations escalate to "high" risk
    approval_high_risk_branches: list[str] = field(
        default_factory=lambda: ["main", "master"],
    )
    # shell_run commands whose parsed leading tokens exactly match these entries
    # (after shlex.split()) receive RiskLevel.NONE when all path constraints pass
    approval_shell_safe_prefixes: list[str] = field(
        default_factory=lambda: list(_DEFAULT_SHELL_SAFE_PREFIXES),
    )
    # Absolute path prefix all file paths must be relative to; "" disables
    allowed_root: str = ""
    # GitHub repos (owner/repo) allowed for write ops; empty = deny all (fail-closed)
    approval_github_allowed_repos: list[str] = field(default_factory=list)
    # Block all GitHub write operations globally when True
    gitops_push_blocked: bool = False
    # MEDIUM risk only: allow the static preview when the dry-run preview fails
    # (HIGH risk never falls back and denies instead)
    approval_medium_preview_fallback: bool = True


@dataclass
class ObservabilityConfig:
    """OpenTelemetry tracing, audit logging, and structured log settings."""

    otel_enabled: bool = False
    # OTLP HTTP endpoint; "" = ConsoleSpanExporter
    otel_endpoint: str = ""
    otel_service_name: str = "llm-agent"
    # When True, agent.log uses JSON-lines format
    structured_log: bool = False


@dataclass
class DiagnosticsConfig:
    """Diagnostic storage encryption and retention settings."""

    # Fernet symmetric key for encrypting session_diagnostics.content when
    # DiagnosticStore.save(encrypt=True) is used; "" disables encryption (opt-in).
    encryption_key: str = ""
    # session_diagnostics rows older than this are purged lazily on each save();
    # <= 0 disables purge.
    retention_days: int = 30
    # Fields whose list values are redacted by _filter_sensitive_fields().
    # Merged with hardcoded defaults (_SENSITIVE_FIELDS); union semantics.
    sensitive_fields: frozenset[str] = field(
        default_factory=lambda: frozenset(("artifacts", "rag_stage_outcomes"))
    )

    def __post_init__(self) -> None:
        """Validate diagnostics configuration fields after initialization."""
        _v_diag_key(self)
        _v_diag_retention(self)
        _v_diag_fields(self)


@dataclass
class MessageRoleConfig:
    """Valid message roles for SessionMessageRepository."""

    allowed_roles: frozenset[str] = field(
        default_factory=lambda: frozenset({"user", "assistant", "tool", "system"})
    )


# ---------------------------------------------------------------------------
# Composite config
# ---------------------------------------------------------------------------


@dataclass
class AgentConfig:
    """Mutable runtime configuration shared by all agent components.

    Composes 10 domain-specific sub-configs plus the resolved DbConfig, the typed
    maintenance configuration, and the typed capacity thresholds. Access fields via
    nested paths: cfg.llm.llm_url, cfg.memory.memory_embed_url, etc.

    `db` is the typed database configuration built from the configuration mapping;
    it is not a section of `agent.toml` and it is required, because every consumer
    that opens a database must receive the typed configuration from the process that
    owns the file. `build_agent_config()` supplies it from `db.config.build_db_config()`.

    `maintenance` is the same relationship for the checkpoint, retention, archive,
    drill-artifact and quarantine settings: defined in `scripts/db/maintenance.py`
    (the owner of those keys), built once here from the mapping, and injected into
    the services that use it. It is required for the same reason `db` is.

    `capacity` is the same relationship for the capacity thresholds: the typed class is
    defined in `scripts/db/config.py`, `build_agent_config()` builds it from the
    `capacity` table of the mapping the process reads, and the field registry classifies
    the threshold fields so the startup path and the reload candidate apply the same
    direction rule (REQ-003, AC-2).
    """

    db: DbConfig
    maintenance: DbMaintenanceConfig
    # Capacity thresholds for the SQLite stores (amem006). Built from the `capacity` table of
    # the mapping the process reads, by the same builder `scripts/db/` uses, so the values are
    # typed here and the registry can classify the fields as hot-reloadable. agent.toml ships
    # the interim pairs (capthr001); a key the file omits stays `None`, which assigns no level.
    capacity: CapacityThresholds = field(default_factory=CapacityThresholds)
    llm: LLMConfig = field(default_factory=LLMConfig)
    tool: ToolConfig = field(default_factory=ToolConfig)
    memory: MemoryConfig = field(default_factory=MemoryConfig)
    repository_context: RepositoryContextConfig = field(
        default_factory=RepositoryContextConfig
    )
    mcp: MCPConfig = field(default_factory=MCPConfig)
    approval: ApprovalConfig = field(default_factory=ApprovalConfig)
    obs: ObservabilityConfig = field(default_factory=ObservabilityConfig)
    diagnostics: DiagnosticsConfig = field(default_factory=DiagnosticsConfig)
    messages: MessageRoleConfig = field(default_factory=MessageRoleConfig)
    pending_timeout_minutes: int = DEFAULT_PENDING_TIMEOUT_MINUTES
    # MDQ/RAG hint override read at startup: auto, mdq, or rag (mode_classification.classify_and_inject_mode).
    mdq_rag_mode: str = "auto"
    # Grant horizon consumed by tool_approval._issue_grant (replaces _GRANT_TTL_SECONDS).
    approval_grant_ttl_seconds: float = 300.0
    # cliplc004 bounded shutdown: total deadline armed by the first shutdown
    # request, the writer-settling window, and the per-process termination
    # confirm window (seconds).
    shutdown_deadline_seconds: float = 45.0
    shutdown_settle_seconds: float = 10.0
    shutdown_termination_confirm_seconds: float = 2.0
    # Second SIGINT interrupts the running step; os._exit only when True (REQ-011).
    shutdown_force_exit_on_second_sigint: bool = False
