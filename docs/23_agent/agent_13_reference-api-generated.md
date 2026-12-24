---
title: "Agent Reference API — Generated Class/Function Index"
area: agent
class: Reference
tags:
  - agent
  - api-reference
  - generated
related:
  - agent_12_reference-api.md
---

# Agent Reference API — Generated Class/Function Index

## Purpose

Generated index of every public top-level class/function under
`scripts/agent/*.py` (`tools/generate_reference_table.py --type agent`).
Companion to [agent_12_reference-api.md](agent_12_reference-api.md)
(hand-curated); split into its own file to stay under the per-document size
threshold. Do not hand-edit between the guard comments — run the generator.

## Keywords

- agent
- api-reference
- generated

## Module Class/Function Reference (auto-generated)

<!-- AUTO-GENERATED: generate_reference_table.py agent-class-function-reference -->
Generated from `registry/manifests/agent_api.yaml` (`scripts/agent/*.py` top-level public classes and functions; the subpackage symbols live in `docs/23_agent/agent_14_reference-api-subpackages-generated.md`). Do not hand-edit between the guard comments; run `python tools/generate_reference_table.py --manifests` to refresh.

| File | Class/Function | Signature | Summary |
|---|---|---|---|
| `scripts/agent/audit_event_emitter.py` | `format_session_id` | `def format_session_id(session_id) -> str` | Format session_id for audit events, returning empty string when None. |
|  | `AuditEventEmitter` | `class AuditEventEmitter` | Constructs and emits contract events for turn lifecycle boundaries. |
| `scripts/agent/bg_task_monitor.py` | `TaskIdentity` | `class TaskIdentity` | Who created a background task: its type, instance, session and generation. |
|  | `new_task_identity` | `def new_task_identity(task_type, session_id, generation) -> TaskIdentity` | Build an identity with a fresh instance id. |
|  | `bind_task_identity` | `def bind_task_identity(identity) -> Iterator[None]` | Bind ``identity`` for tasks created inside the ``with`` block. |
|  | `current_task_identity` | `def current_task_identity() -> TaskIdentity \| None` | Return the identity bound where the running task was created, if any. |
|  | `current_task_target` | `def current_task_target() -> SessionTarget \| None` | Return the session target captured where the running task was created. |
|  | `BgTaskMonitor` | `class BgTaskMonitor` | Monitors background task failures and enforces threshold-based policies. |
| `scripts/agent/capacity_monitor.py` | `CapacityMonitor` | `class CapacityMonitor` | Monitor for exactly the stores this process owns. |
| `scripts/agent/cli_view.py` | `CLIView` | `class CLIView` | Manages terminal output: readline history, tab completion, and progress status line. |
| `scripts/agent/config_builders.py` | `resolved_config_dir` | `def resolved_config_dir() -> Path` | Return the resolved agent config directory via the shared resolver. |
|  | `load_config` | `def load_config() -> dict[str, Any]` | Load configuration from files.  No module-level cache — always fresh. |
|  | `build_agent_config` | `def build_agent_config(cfg_override) -> AgentConfig` | Construct AgentConfig from a config dict. |
|  | `agent_config_payload` | `def agent_config_payload(cfg) -> dict[str, Any]` | Render a typed AgentConfig back into the flat payload shape the builders read. |
| `scripts/agent/config_dataclasses.py` | `LLMConfig` | `class LLMConfig` | LLM communication and context management settings. |
|  | `ToolConfig` | `class ToolConfig` | Tool execution, approval policy, and prompt settings. |
|  | `MemoryConfig` | `class MemoryConfig` | Episodic Memory layer settings. |
|  | `RepositoryContextSourceConfig` | `class RepositoryContextSourceConfig` | One configured Repository Context source file. |
|  | `RepositoryContextConfig` | `class RepositoryContextConfig` | Repository Context settings: read-only repository files, never persisted. |
|  | `MCPConfig` | `class MCPConfig` | MCP server lifecycle settings. |
|  | `ApprovalConfig` | `class ApprovalConfig` | Risk-based tool approval policy settings. |
|  | `ObservabilityConfig` | `class ObservabilityConfig` | OpenTelemetry tracing, audit logging, and structured log settings. |
|  | `DiagnosticsConfig` | `class DiagnosticsConfig` | Diagnostic storage encryption and retention settings. |
|  | `MessageRoleConfig` | `class MessageRoleConfig` | Valid message roles for SessionMessageRepository. |
|  | `AgentConfig` | `class AgentConfig` | Mutable runtime configuration shared by all agent components. |
| `scripts/agent/context.py` | `ConversationState` | `class ConversationState` | Per-session conversation fields. |
|  | `TurnState` | `class TurnState` | Per-turn transient state; reset each turn by Orchestrator. |
|  | `RuntimeStats` | `class RuntimeStats` | Accumulated session statistics. |
|  | `ToolCallRecorder` | `class ToolCallRecorder` | Structural seam for writing agent-side tool_call_state rows. |
|  | `WorkflowState` | `class WorkflowState` | Per-session workflow runtime state; transient, not persisted. |
|  | `AppServices` | `class AppServices` | Fully-initialized service references built by factory.py. |
|  | `AgentContext` | `class AgentContext` | Mutable runtime state shared between AgentREPL and CommandRegistry. |
| `scripts/agent/context_assembly.py` | `SummaryStep` | `class SummaryStep` | What the caller can still do about a summary. |
|  | `TokenCounter` | `class TokenCounter` | Exact token counts: of one whole request, and of a list of messages. |
|  | `AssemblyLimits` | `class AssemblyLimits` | Token budget of one call. |
|  | `AssemblyInputs` | `class AssemblyInputs` | Everything a payload is built from. |
|  | `AssemblyReport` | `class AssemblyReport` | Token counts per section and removals per stage; holds no content. |
|  | `AssemblyResult` | `class AssemblyResult` | The payload, the state it was built with, and what the caller must do next. |
|  | `compactable_rows` | `async def compactable_rows(history, state, protected_tokens, counter) -> list[LLMMessage]` | Return the rows ``/compact`` moves into the summary, between turns. |
|  | `assemble_context` | `async def assemble_context(inputs, limits, counter, summary_step) -> AssemblyResult` | Build one payload, reducing its variable content between the watermarks. |
| `scripts/agent/context_budget.py` | `BudgetCategory` | `class BudgetCategory` | One aggregate-count category of the final payload. |
|  | `ReductionStage` | `class ReductionStage` | One step of the deterministic reduction order. |
|  | `BudgetCounts` | `class BudgetCounts` | Per-category aggregate counts, plus the protected sub-counts the caller knows. |
|  | `StageReduction` | `class StageReduction` | What one stage contributed to fitting the payload. |
|  | `BudgetResult` | `class BudgetResult` | Aggregate outcome of one budget evaluation. No content field. |
|  | `evaluate_budget` | `def evaluate_budget(*, window, reserve, margin, counts, tokenizer_failed, model_limit_failed) -> BudgetResult` | Evaluate the final payload against the effective budget. |
| `scripts/agent/context_budget_gate.py` | `check_final_payload_budget` | `async def check_final_payload_budget(ctx, history, tool_defs) -> None` | Raise the typed error when the payload about to be sent does not fit. |
| `scripts/agent/context_payload.py` | `token_counter` | `def token_counter(ctx) -> TokenCounter` | Return the exact counter of this deployment's tokenizer. |
|  | `build_payload` | `async def build_payload(ctx, tool_defs, *, boundary, control_entry) -> list[LLMMessage]` | Return the messages to send, storing any reduction made on the way. |
|  | `compact` | `async def compact(ctx, boundary) -> int` | Move every unprotected earlier turn into the summary; return the row count. |
| `scripts/agent/conversation_state_manager.py` | `ConversationStateManager` | `class ConversationStateManager` | Manages conversation history state across turns. |
| `scripts/agent/diagnostic_store.py` | `DiagnosticStore` | `class DiagnosticStore` | Dedicated store for diagnostic messages, separate from conversation history. |
| `scripts/agent/factory.py` | `init_tracer` | `def init_tracer(ctx) -> TracerProtocol` | Build and return an OTel tracer; returns a NoOp stub when otel_enabled=False. |
|  | `build_agent_context` | `def build_agent_context(ctx, view, *, on_client_created) -> None` | Inject all services into ctx.services. |
| `scripts/agent/history.py` | `HistoryCompressionError` | `class HistoryCompressionError` | Raised when LLM-based history compression fails. |
|  | `HistoryManager` | `class HistoryManager` | Produces the conversation summary and measures history size. |
| `scripts/agent/history_selection_policy.py` | `group_turn_messages` | `def group_turn_messages(turn_msgs) -> list[list[LLMMessage]]` | Split turn messages into chronological turn units. |
|  | `reducible_units` | `def reducible_units(units, unit_tokens, protected_tokens) -> list[list[LLMMessage]]` | Units older than the protected tail, stopping at a pinned message. |
| `scripts/agent/http_lifecycle.py` | `HttpServerLifecycleManager` | `class HttpServerLifecycleManager` | Manages HTTP subprocess MCP servers: start, health-poll, restart, shutdown. |
| `scripts/agent/http_lifecycle_command_validator.py` | `CommandValidator` | `class CommandValidator` | Validates commands for HTTP subprocess MCP servers. |
| `scripts/agent/http_lifecycle_errors.py` | `StartupCode` | `class StartupCode` | Stable public error codes for lifecycle startup failures. |
|  | `StartupFailure` | `class StartupFailure` | Records the full stderr output and reason when an HTTP subprocess fails to start. |
|  | `HttpStartupError` | `class HttpStartupError` | Raised when an HTTP subprocess MCP server fails to start. |
|  | `TerminationOutcome` | `class TerminationOutcome` | What one MCP server termination attempt proved about the process. |
|  | `ShutdownSuppressedError` | `class ShutdownSuppressedError` | Base for non-retryable lifecycle refusals issued while shutting down. |
|  | `EnsureSuppressedError` | `class EnsureSuppressedError` | Non-retryable: ensure_ready() refused because the lifecycle is shutting down. |
|  | `RestartSuppressedError` | `class RestartSuppressedError` | Non-retryable: restart() refused because the lifecycle is shutting down. |
|  | `RestartBlockedError` | `class RestartBlockedError` | Non-retryable: restart() refused over an unconfirmed old exit; the record is retained. |
|  | `termination_step_outcome` | `def termination_step_outcome(outcomes, *, other_failures) -> ShutdownOutcome` | Map MCP termination results onto the shutdown step outcome vocabulary. |
| `scripts/agent/http_lifecycle_health_checker.py` | `HealthChecker` | `class HealthChecker` | Performs HTTP health checks against a running server. |
| `scripts/agent/http_lifecycle_launch_spec.py` | `LaunchSpec` | `class LaunchSpec` | Everything one subprocess spawn may use, fixed at one construction site. |
|  | `build_launch_spec` | `def build_launch_spec(server_key, cfg, resolved_path, expected_identity, stderr_fh) -> LaunchSpec` | Build the one specification a server's spawn may use. |
|  | `build_child_env` | `def build_child_env(server_key, cfg) -> dict[str, str]` | Build one server's minimal child environment. |
| `scripts/agent/http_lifecycle_process_record.py` | `ManagedProcessRecord` | `class ManagedProcessRecord` | Per-server process record; outcome and state update in place. |
| `scripts/agent/http_lifecycle_process_terminator.py` | `ProcessTerminator` | `class ProcessTerminator` | Manages process termination with SIGTERM → SIGKILL escalation. |
| `scripts/agent/http_lifecycle_shutdown_coordinator.py` | `ShutdownCoordinator` | `class ShutdownCoordinator` | Coordinates shutdown of HTTP server process and associated resources. |
| `scripts/agent/http_lifecycle_stderr_log_manager.py` | `StderrLogManager` | `class StderrLogManager` | Manages stderr log files for HTTP subprocess MCP servers. |
| `scripts/agent/http_lifecycle_subprocess_launcher.py` | `SubprocessLauncher` | `class SubprocessLauncher` | Creates and validates HTTP MCP subprocesses, releasing resources on failure. |
| `scripts/agent/lifecycle.py` | `LifecycleState` | `class LifecycleState` | Transport state for HTTP MCP servers. |
|  | `assert_valid_transition` | `def assert_valid_transition(from_state, to_state) -> None` | Raise ValueError when the transition from_state -> to_state is not legal. |
| `scripts/agent/lifecycle_protocol.py` | `LifecycleManagerProtocol` | `class LifecycleManagerProtocol` | Protocol for MCP server lifecycle managers. |
| `scripts/agent/lifecycle_router.py` | `is_http_subprocess_server` | `def is_http_subprocess_server(cfg) -> bool` | Return True when *cfg* is an HTTP server started as a subprocess. |
|  | `StartSuppressedError` | `class StartSuppressedError` | Raised when a start is refused because the lifecycle router is shutting down. |
| `scripts/agent/llm_turn_executor.py` | `LlmTurnExecutor` | `class LlmTurnExecutor` | Executes an LLM turn: streaming + inner tool-call loop. |
| `scripts/agent/llm_turn_runner.py` | `LLMTurnRunner` | `class LLMTurnRunner` | Manages the inner LLM streaming + tool-call loop for one agent turn. |
| `scripts/agent/mcp_call_recovery.py` | `RecoveryResolution` | `class RecoveryResolution` | Validated answer for one stale call. |
|  | `McpCallRecoveryService` | `class McpCallRecoveryService` | One control read per stale row, through the typed control client. |
| `scripts/agent/message_schema.py` | `ValidationResult` | `class ValidationResult` | Result of message schema validation. |
|  | `validate_message` | `def validate_message(msg) -> ValidationResult` | Validate *msg* against the strict schema. |
|  | `is_ephemeral_message` | `def is_ephemeral_message(msg) -> bool` | True when *msg* carries any ephemeral key of ``TRUSTED_SOURCES``. |
|  | `is_trusted_source` | `def is_trusted_source(source_id) -> bool` | Check if *source_id* is authorized to inject ephemeral keys. |
|  | `get_allowed_ephemeral_keys` | `def get_allowed_ephemeral_keys(source_id) -> set[str]` | Get ephemeral keys allowed for a trusted source. |
|  | `unexpected_message_keys` | `def unexpected_message_keys(msg) -> set[str]` | Return the keys of *msg* outside the role's allowed keys and the authorized ephemeral keys. |
| `scripts/agent/mode_classification.py` | `MdqRagMode` | `class MdqRagMode` | Mode for selecting between MDQ and RAG search strategies. |
|  | `classify_query` | `def classify_query(query) -> MdqRagMode` | Return MDQ if query contains Markdown-structural terms; RAG otherwise. |
|  | `resolve_mode` | `def resolve_mode(query, config_mode) -> MdqRagMode` | Config override takes precedence; AUTO falls back to classifier heuristics. |
|  | `classify_and_inject_mode` | `async def classify_and_inject_mode(query, ctx) -> None` | Inject MDQ/RAG routing hint into system prompt based on query classification. |
| `scripts/agent/orchestrator.py` | `Orchestrator` | `class Orchestrator` | Turn-level coordinator: compression -> LLM loop -> tool dispatch. |
| `scripts/agent/output_port.py` | `OutputPort` | `class OutputPort` | Interface for writing structured output from slash commands. |
|  | `CliOutputPort` | `class CliOutputPort` | Concrete OutputPort that writes to stdout via print(). |
| `scripts/agent/output_tags.py` | `OutputTag` | `class OutputTag` | Bracketed prefix tags for REPL/CLI status messages. |
| `scripts/agent/production_config_validator.py` | `ProductionConfigValidator` | `class ProductionConfigValidator` | Validate configuration against production security requirements. |
| `scripts/agent/prompt_source.py` | `PromptSourceError` | `class PromptSourceError` | Base error for any missing, unparseable, or malformed prompt source. |
|  | `PromptSource` | `class PromptSource` | Prompt name to content, as read from the single source (read-only). |
|  | `default_source_path` | `def default_source_path() -> Path` | Return the source file path for the resolved registry directory. |
|  | `load_prompt_source` | `def load_prompt_source(path) -> PromptSource` | Load and validate the single prompt source. |
| `scripts/agent/reduction_state.py` | `is_conversation_summary` | `def is_conversation_summary(message) -> bool` | Return True when *message* is a canonical conversation-summary row. |
|  | `is_reduction_state_row` | `def is_reduction_state_row(message) -> bool` | Return True when *message* is a stored reduction-state row. |
|  | `is_conversation_row` | `def is_conversation_row(message) -> bool` | Return True for a user, assistant, or tool message. |
|  | `ReductionState` | `class ReductionState` | What the payload omits from the conversation held in memory. |
|  | `summary_content` | `def summary_content(text) -> str` | Return the content of the summary row for the summary *text*. |
|  | `encode_state_row` | `def encode_state_row(state) -> LLMMessage` | Return the state row for *state*, with counts relative to the stored session. |
|  | `rows_to_persist` | `def rows_to_persist(before, after) -> list[LLMMessage]` | Return the rows to append so that the stored state becomes *after*. |
|  | `decode_state` | `def decode_state(rows) -> ReductionState` | Rebuild the state from the stored rows of a session. |
|  | `covered_length` | `def covered_length(rows, covered_rows) -> int` | Return how many of the conversation *rows* the covered count spans. |
|  | `stored_row_count` | `def stored_row_count(rows) -> int` | Count the conversation *rows* that are stored in the database. |
| `scripts/agent/repl.py` | `builtin_command_names` | `def builtin_command_names() -> frozenset[str]` | Return names of all built-in commands from _COMMANDS. |
|  | `reserved_repl_command_names` | `def reserved_repl_command_names() -> frozenset[str]` | Return names of REPL-reserved commands. |
|  | `completion_command_names` | `def completion_command_names() -> frozenset[str]` | Return all commands available for tab completion. |
|  | `AgentREPL` | `class AgentREPL` | Thin composition facade over extracted REPL concern classes. |
|  | `main` | `def main() -> None` | Start the interactive REPL. |
| `scripts/agent/repl_input_controller.py` | `PromptKind` | `class PromptKind` | What a request asks the operator for. |
|  | `InputOutcome` | `class InputOutcome` | How a request ended. |
|  | `InputState` | `class InputState` | What the REPL is doing; Ctrl-C acts by this state. |
|  | `InterruptAction` | `class InterruptAction` | What ``handle_interrupt`` did. |
|  | `InputBusyError` | `class InputBusyError` | A request was refused because another read is active or unresolved. |
|  | `InputRequest` | `class InputRequest` | One immutable prompt request. |
|  | `InputResult` | `class InputResult` | The outcome of one request; ``text`` is set only when it completed. |
|  | `ReplInputController` | `class ReplInputController` | Owns stdin: one active request at a time, results bound to their request. |
|  | `get_input_controller` | `def get_input_controller() -> ReplInputController` | Return the process-shared controller, creating it on first use. |
|  | `reset_input_controller` | `def reset_input_controller() -> None` | Drop the shared instance so the next get_input_controller() builds a fresh one. |
| `scripts/agent/repl_input_loop.py` | `ReplInputLoop` | `class ReplInputLoop` | Manages REPL input reading, dispatch, and exit conditions. |
| `scripts/agent/repository_gateway.py` | `RepositoryGateway` | `class RepositoryGateway` | Agent-side enforcement boundary for all repository mutation operations. |
| `scripts/agent/repository_reference.py` | `build_repository_reference` | `async def build_repository_reference(ctx, line) -> list[str]` | Return the framed Repository Context sections for this turn, best first. |
| `scripts/agent/resource_shutdown_coordinator.py` | `ResourceShutdownCoordinator` | `class ResourceShutdownCoordinator` | Coordinates resource shutdown as one bounded, reported step sequence. |
| `scripts/agent/secrets_masker.py` | `mask_secrets` | `def mask_secrets(text) -> str` | Mask sensitive values in text using regex patterns. |
|  | `detects_secrets` | `def detects_secrets(text) -> bool` | Return True when any SECRET_PATTERNS substitution would change the text. |
|  | `redact_url` | `def redact_url(url) -> str` | Strip userinfo, query, and fragment from a URL, keeping scheme, host, and path. |
|  | `redact_path` | `def redact_path(path) -> str` | Return a logical identifier for a filesystem path, never the absolute path. |
| `scripts/agent/session.py` | `AgentSession` | `class AgentSession` | Manages REPL session and message persistence in SQLite. |
| `scripts/agent/session_lifecycle.py` | `reset_session_stats` | `def reset_session_stats(ctx) -> None` | Reset every per-session counter (all ``RuntimeStats`` fields) to fresh values. |
|  | `refresh_session_correlation` | `def refresh_session_correlation(ctx) -> None` | Refresh the MCP transport correlation id after a session-id change. |
| `scripts/agent/session_message_repo.py` | `SessionMessageRepository` | `class SessionMessageRepository` | Repository for session message operations. |
| `scripts/agent/session_persister.py` | `WarningSink` | `class WarningSink` | Where non-fatal persistence warnings are written (``CLIView`` satisfies it). |
|  | `LogWarningSink` | `class LogWarningSink` | Logs session-finalization warnings when no presentation port is available. |
|  | `SessionStatsSnapshot` | `class SessionStatsSnapshot` | Immutable copy of the session statistics the persisted summary reads. |
|  | `SessionPersistenceSnapshot` | `class SessionPersistenceSnapshot` | Immutable view of the session state taken once for persistence. |
|  | `SessionPersister` | `class SessionPersister` | Handles persistence of session-level data at shutdown. |
| `scripts/agent/session_store_repo.py` | `SchemaMissingError` | `class SchemaMissingError` | Raised when required SQLite schema tables are missing. |
|  | `SessionStoreRepository` | `class SessionStoreRepository` | Repository for sessions-table lifecycle statements. |
| `scripts/agent/shutdown_budget.py` | `ShutdownPhase` | `class ShutdownPhase` | Whether the shutdown machine still accepts new work. |
|  | `ShutdownOutcome` | `class ShutdownOutcome` | What one shutdown step proved about itself. |
|  | `ShutdownStepRecord` | `class ShutdownStepRecord` | One step's outcome line. |
|  | `ShutdownReport` | `class ShutdownReport` | The whole sequence: one record per step plus the counts the report step |
|  | `ShutdownBudget` | `class ShutdownBudget` | One global shutdown deadline, armed by the first shutdown request. |
| `scripts/agent/signal_handler.py` | `SignalHandler` | `class SignalHandler` | Encapsulates platform-specific signal handling for the REPL. |
| `scripts/agent/startup.py` | `PromptSetup` | `class PromptSetup` | Owns the initial system prompt. System prompt setup: resolve the initial prompt from the typed source. |
|  | `StartupOrchestrator` | `class StartupOrchestrator` | Runs the full agent startup sequence before the REPL input loop begins. |
| `scripts/agent/startup_banner.py` | `StartupBanner` | `class StartupBanner` | Handles startup display and banner printing. |
| `scripts/agent/startup_component_init.py` | `ComponentInitializer` | `class ComponentInitializer` | Owns DI wiring, command registry init, orchestrator construction, and workflow preflight. |
| `scripts/agent/startup_mcp_starter.py` | `McpServerStarter` | `class McpServerStarter` | Owns MCP subprocess startup, health verification, and retry-once-with-delay. |
| `scripts/agent/startup_reporter.py` | `ReadinessReporter` | `class ReadinessReporter` | Owns pipeline result display and readiness reporting. |
| `scripts/agent/startup_validation.py` | `StartupValidationPipeline` | `class StartupValidationPipeline` | Owns the full service-validation pipeline. |
| `scripts/agent/stdin_reader.py` | `StdinReader` | `class StdinReader` | Owns one daemon thread that performs one blocking read per request. |
|  | `get_stdin_reader` | `def get_stdin_reader() -> StdinReader` | Return the process-shared reader, creating it on first use. |
|  | `reset_stdin_reader` | `def reset_stdin_reader() -> None` | Drop the shared instance so the next get_stdin_reader() builds a fresh reader. |
| `scripts/agent/tool_approval.py` | `PreviewResult` | `class PreviewResult` | An approval preview with its provenance. |
|  | `run_approval_checks` | `async def run_approval_checks(ctx, prepared_calls) -> tuple[list[PreparedToolCall], list[str]]` | Run plan-mode block and interactive approval for each prepared tool call. |
| `scripts/agent/tool_arg_validator.py` | `ValidationResult` | `class ValidationResult` | Result of validating tool call arguments against an MCP input schema. |
|  | `validate_tool_arguments` | `def validate_tool_arguments(tool_name, args, input_schema, allow_extra_fields) -> ValidationResult` | Validate tool call arguments against the MCP tool's input schema. |
|  | `register_custom_validator` | `def register_custom_validator(tool_name) -> Callable[[CustomValidator], CustomValidator]` | Decorator that registers a custom validation hook for tool_name. |
| `scripts/agent/tool_audit.py` | `audit_failure_count` | `def audit_failure_count() -> int` | Number of counted audit failures on the best-effort path. |
|  | `count_and_report` | `def count_and_report(reason, tool, writer) -> None` | Count a best-effort failure and report it, so a skip is never read as success (option C). |
|  | `decision_outcome` | `def decision_outcome(decision) -> str` | The contract outcome for an approval decision, in the closed vocabulary. |
|  | `detail_value` | `def detail_value(value) -> str` | A details_json value as a string; a boolean keeps the JSON-literal spelling. |
|  | `preview_fields` | `def preview_fields(masked) -> dict[str, str]` | The contract preview fields: original length, content hash, truncation flag. |
|  | `scope_value` | `def scope_value(scope) -> str` | `resource_scope` as one string value: canonical JSON of the scope mapping (owner decision). |
|  | `context_fields` | `def context_fields(ctx) -> dict[str, str]` | The context fields every Agent event carries; `task_id` is the workflow task. |
|  | `build_event` | `def build_event(ctx, event_type, outcome, details, *, tool_name, error_code, request_id, idempotency_key, args, write_outcome, source, context) -> AuditEvent` | Build the contract event from the fields this writer owns; the client stamps identity. |
|  | `append_executor` | `def append_executor() -> ThreadPoolExecutor` | The dedicated append worker, for turn-path call sites in other Agent modules. |
|  | `append_event` | `def append_event(ctx, event, *, mandatory) -> None` | Append one event through the client resolved from the service slot (Plan row 8). |
|  | `append_event_async` | `async def append_event_async(ctx, event, *, mandatory) -> None` | Append one event from the event loop, with the failure semantics of `append_event`. |
|  | `audit_approval` | `async def audit_approval(ctx, tool_name, risk, args, decision, idempotency_key, *, request_id, preview_source, fallback_reason) -> None` | Append a tool_approval event through the client. |
|  | `audit_workflow_start` | `def audit_workflow_start(ctx, task_id, workflow_version, workflow_id, session_id) -> None` | Append a workflow_start event through the client (best-effort, counted on refusal). |
|  | `audit_stage_completed` | `async def audit_stage_completed(ctx, task_id, stage_id, elapsed_ms, workflow_id, session_id) -> None` | Append a stage_completed event through the client (best-effort, counted on refusal). |
|  | `audit_tool_exec` | `def audit_tool_exec(ctx, tool_name, args, is_error, mcp_request_id, error_type, artifact_uri, source, idempotency_key, task_linkage, dedup_state, write_outcome) -> None` | Append a tool_exec event through the client. |
|  | `write_round_exec` | `def write_round_exec(ctx, *, round_id, tool_count, mode, has_side_effect, trigger_tool, elapsed_ms, affected_tools, serial_reason, estimated_parallel_ms, scheduling_mode) -> None` | Append a round-wide execution event through the client (best-effort, counted on refusal). |
| `scripts/agent/tool_enums.py` | `RiskLevel` | `class RiskLevel` | Risk level classification for tool operations. |
|  | `OperationType` | `class OperationType` | Categorization of tool operation kinds. |
|  | `ApprovalDecisionType` | `class ApprovalDecisionType` | Possible outcomes of an approval gate evaluation. |
|  | `ToolCallStopReason` | `class ToolCallStopReason` | Why a declared tool call was not executed in a round. |
| `scripts/agent/tool_exceptions.py` | `ToolExecutorUnavailableError` | `class ToolExecutorUnavailableError` | Raised when ctx.services.tools is None at execution time. |
|  | `PolicyViolationError` | `class PolicyViolationError` | Raised when a pre-flight policy check denies the tool call. |
|  | `ApprovalPreviewError` | `class ApprovalPreviewError` | Raised when dry-run preview execution fails. |
|  | `ApprovalPreviewBlockingError` | `class ApprovalPreviewBlockingError` | Raised when dry-run preview returns an explicit error result. |
|  | `IntentRecordUnavailableError` | `class IntentRecordUnavailableError` | Raised when the tool_call_state intent row cannot be written for a |
| `scripts/agent/tool_loop_guard.py` | `TurnLoopState` | `class TurnLoopState` | Mutable per-turn loop state passed through each inner turn. |
|  | `ToolLoopGuard` | `class ToolLoopGuard` | Guards the tool-call loop against dedup, cycle, retry, consecutive errors, and progress stagnation. |
| `scripts/agent/tool_models.py` | `ToolExecutionResult` | `class ToolExecutionResult` | Result of executing one tool call. |
| `scripts/agent/tool_output.py` | `emit_tool_call` | `def emit_tool_call(name, args_json, output) -> None` | Write a tool invocation line. |
|  | `emit_tool_result` | `def emit_tool_result(name, display, output) -> None` | Write a tool result summary line. |
|  | `emit_approval_prompt` | `def emit_approval_prompt(risk, tool_name, preview, output, *, request_id, preview_source) -> None` | Write the approval prompt header and preview (masked as a last defense). |
|  | `emit_denied` | `def emit_denied(reason, output) -> None` | Write the denial line for a tool call. `reason` must include the tool name. |
|  | `emit_plan_blocked` | `def emit_plan_blocked(tool_name, args_json, output) -> None` | Write plan-mode block notification. |
|  | `emit_skipped` | `def emit_skipped(tool_name, output) -> None` | Write the 'skipped' confirmation after user denies a tool call. |
| `scripts/agent/tool_policy.py` | `find_runtime_tool` | `def find_runtime_tool(registry, tool_name) -> RuntimeTool \| None` | Return the registered tool, or None when the registry is absent or the |
|  | `classify_operation_type` | `def classify_operation_type(tool_name, registry) -> OperationType` | Return the operation type for a tool. |
|  | `is_side_effecting` | `def is_side_effecting(tool_name, registry) -> bool` | True when the tool is side-effecting: classified as anything but READ. |
|  | `check_write_classification` | `def check_write_classification(registry) -> list[str]` | Return one finding per tool whose declared write classification disagrees with the reference sets. |
|  | `is_plan_mode_blocked` | `def is_plan_mode_blocked(cfg, tool_name, registry) -> bool` | Return True when plan mode must reject the tool call. |
|  | `classify_risk` | `def classify_risk(cfg, tool_name, args, registry) -> RiskLevel` | Return the risk level for a tool call. |
|  | `check_allowed_root` | `def check_allowed_root(cfg, tool_name, args, registry) -> bool` | Return False when any path argument is outside cfg.approval.allowed_root. |
|  | `check_allowed_repo` | `def check_allowed_repo(cfg, tool_name, args) -> bool` | Return False when a GitHub write tool targets a repo not in the allowlist. |
|  | `check_preflight` | `def check_preflight(cfg, tool_name, args, registry) -> None` | Raise PolicyViolationError when a pre-flight check denies the tool call. |
| `scripts/agent/tool_preparation.py` | `ReplayDirective` | `class ReplayDirective` | One-time Agent-managed replay directive for a reissued tool call. |
|  | `PreparedToolCall` | `class PreparedToolCall` | A raw tool call that has passed preparation and is ready for approval/execution. |
|  | `new_execution_context` | `def new_execution_context(tool, args, mode, call_id) -> ToolExecutionContext` | Build one prepared call's execution context: the single construction site. |
|  | `prepare_tool_calls` | `def prepare_tool_calls(ctx, tool_calls) -> tuple[list[PreparedToolCall], list[ToolExecutionResult]]` | Prepare a batch of raw tool calls, in order. |
| `scripts/agent/tool_result_audit.py` | `record_tool_intent` | `def record_tool_intent(ctx, name, args, call_id) -> None` | Append the intent record for one call through the client. |
|  | `classify_completion_audit_failure` | `def classify_completion_audit_failure(dispatch_stage) -> WriteOutcome` | Classify a completion-commit failure by the state reached, not by exception type. |
|  | `record_tool_exec` | `def record_tool_exec(ctx, name, args, result, call_id) -> None` | Write the tool_exec audit line for one executed call. |
|  | `record_transport_failure` | `async def record_transport_failure(ctx, name, result, call_id) -> None` | Persist a transport-level failure to diagnostics off the loop, when wired. |
| `scripts/agent/tool_result_formatter.py` | `turn_limit_hint` | `def turn_limit_hint(omitted_chars, omitted_lines, limit) -> str` | Build the hint shown to the LLM in place of a tool result dropped for |
|  | `build_execution_failure_text` | `def build_execution_failure_text(exc) -> str` | Build the LLM-facing text for a tool call whose execution raised. |
|  | `mask_args` | `def mask_args(args, masked_fields) -> dict[str, Any]` | Return a copy of args with masked_fields keys replaced by '***' at any depth. |
|  | `build_github_preview` | `def build_github_preview(args) -> str` | Build preview string for github_* tools showing repo and extra args. |
|  | `build_preview` | `def build_preview(tool_name, args) -> str` | Build a human-readable operation preview shown before approval prompts. |
| `scripts/agent/tool_result_pairing.py` | `pair_round_results` | `def pair_round_results(declared, answered, collected, stop_reason) -> tuple[list[LLMMessage], list[tuple[str, str, None, str]]]` | Return (history entries, tool rows) for declared ids that have no result. |
|  | `build_denied_messages` | `def build_denied_messages(denied_ids) -> tuple[list[LLMMessage], list[tuple[str, str, None, str]]]` | Build history entries and tool_msgs for denied tool calls. |
| `scripts/agent/tool_round_completion.py` | `RoundState` | `class RoundState` | What one round has produced so far, keyed by tool_call_id where it matters. |
|  | `complete_round` | `async def complete_round(ctx, state, tool_calls, turn, out_failed_keys, reason, collect, *, boundary) -> None` | Persist every row the round owes and answer each unanswered declared id. |
| `scripts/agent/tool_runner.py` | `execute_one_tool_call` | `async def execute_one_tool_call(ctx, pc, guard, *, state_key) -> ToolExecutionResult` | Execute and truncate one already-prepared tool call. |
|  | `execute_all_tool_calls` | `async def execute_all_tool_calls(ctx, tool_calls, turn, out_failed_keys, *, guard, boundary) -> None` | Execute all tool calls then append results in original order. |
| `scripts/agent/tool_scheduler.py` | `MissingToolSpecError` | `class MissingToolSpecError` | Raised when a tool call's call_id has no entry in the call_specs map |
|  | `DuplicateToolCallIdError` | `class DuplicateToolCallIdError` | Raised when the same tool call id appears more than once in one batch. |
|  | `SerializationEvent` | `class SerializationEvent` | Record of one serialization decision made while building an ExecutionPlan. |
|  | `ScheduledGroup` | `class ScheduledGroup` | One group of calls within a batch. |
|  | `ScheduledBatch` | `class ScheduledBatch` | One or more ScheduledGroups that run concurrently with each other. |
|  | `ExecutionPlan` | `class ExecutionPlan` | The full scheduling result for one batch of tool calls. |
|  | `build_execution_groups` | `def build_execution_groups(tool_calls, call_specs, *, force_serial) -> ExecutionPlan` | Build the single-engine DAG execution plan for *tool_calls*. |
| `scripts/agent/turn_persistence.py` | `CompensationStatus` | `class CompensationStatus` | Outcome of a turn's compensation, reported on the error and the result. |
|  | `ConversationPersistenceError` | `class ConversationPersistenceError` | Raised when a turn's session-DB persistence fails and is compensated. |
|  | `TurnPersistence` | `class TurnPersistence` | Owns all session-DB writes of one agent turn (all-or-nothing). |
| `scripts/agent/turn_result.py` | `ContextBudgetExceededError` | `class ContextBudgetExceededError` | Domain exception for a final payload that does not fit the context budget. |
|  | `TurnResult` | `class TurnResult` | Typed result of one LLM turn. |
| `scripts/agent/wal_checkpoint_manager.py` | `format_sqlite_error` | `def format_sqlite_error(exc) -> str` | Render a failure as the error type name plus a masked, path-reduced message. |
|  | `wal_step_outcome` | `def wal_step_outcome(errors) -> ShutdownOutcome` | Map the error labels these steps record onto the shutdown outcome vocabulary. |
|  | `WalCheckpointManager` | `class WalCheckpointManager` | WAL checkpoint and backup manager. |
| `scripts/agent/workflow_engine_adapter.py` | `WorkflowEngineWiringError` | `class WorkflowEngineWiringError` | Constructor wiring bug: the adapter was built without a WorkflowEngine. |
|  | `WorkflowEngineAdapter` | `class WorkflowEngineAdapter` | Wires workflow engine lifecycle around an LLM turn. |
<!-- END AUTO-GENERATED -->
