# feat(shell-mcp): propagate typed process, write, and error outcomes end to end

## Priority
High

## Summary
Define one typed execution-result contract for `shell_run` and carry it from the subprocess runner through `ShellService`, MCP dispatch, HTTP transport, the Agent, deduplication state, and audit: bounded partial output on timeout, explicit termination evidence, a write outcome based on execution evidence, and a closed vocabulary of stable error codes. Work package 2 of 6 of the Shell MCP consolidation.

## Background
Evidence (Explicit in code, verified against master on 2026-12-02):
- `SubprocessRunner.run_subprocess` returns empty stdout and stderr when the wait times out, so partial output is discarded.
- The private `_kill_timed_out_process` in `subprocess_runner.py` swallows the final `wait` timeout (the exception is caught and ignored), so a process that did not exit is indistinguishable from one that did. `ShellService` also keeps its own `_kill_timed_out_process` wrapper that delegates to a second, unconditional-SIGKILL method on the runner; the two kill paths coexist.
- `ShellRunResponse` carries `exit_code`, `timed_out`, and `truncated`, so a timeout and a non-zero exit are expressed through fields and text, not a typed outcome.
- `DispatchResult`, the MCP response model, and `ToolCallResult` carry `side_effect_applied` but no write-outcome field (searched `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/models.py`, `scripts/shared/transport_dto.py`). The dispatcher derives `side_effect_applied` from the tool being side-effecting and the handler returning without raising.
- `scripts/shared/write_outcome.py` defines only `outcome_unknown`, `applied_audit_failed`, and `confirmed-not-applied` (hyphenated); `NO_AUTO_RETRY_OUTCOMES` is referenced by no module outside its own file.
- The tool metadata declares `retry_policy="never"` for `shell_run`.

Needs confirmation: how the Agent tool runner and workflow `tool_call_state` transitions consume a shell result today; whether this issue overlaps `issues/20261125-093149_ragrem004_rag-pipeline-outcomes.md` on the shared result models (that issue was not read).

## Problem
Callers cannot distinguish a zero exit, a non-zero exit, a signal exit, a timeout, a resource-limit kill, a spawn failure, a partially applied command, or an unconfirmed termination. A returned string can be recorded as an applied side effect. Validation and authorization failures use free-form messages, so callers parse text, and the error vocabularies differ between response, audit, health, and Agent handling.

## Reason for Change
For a tool whose commands cannot be replayed safely, the state after a timeout is the safety evidence. Without typed outcomes the dedup ledger, workflow state, and audit store record the wrong terminal state. Priority High: correctness of the side-effect and retry contract.

## Implementation Intent
- One typed result describing how the process ended, produced at the subprocess runner and passed unchanged through every layer; human-readable messages stay separate from stable codes.
- Preserve bounded partial output; record each termination step (graceful signal, forced kill, final wait) and mark an unconfirmed exit explicitly.
- `side_effect_applied` and the write outcome are derived from execution evidence, not from a handler returning a value; the mapping table lives in one place.
- Reuse and extend the shared write-outcome vocabulary rather than adding a second one; keep `retry_policy="never"` and forbid automatic re-execution after an uncertain result.

## Target Files or Areas
- `scripts/mcp_servers/shell/subprocess_runner.py`, `shell_models.py`, `shell_service.py`
- `scripts/mcp_servers/dispatch.py`, `dedup_gate.py`, `models.py`
- `scripts/shared/transport_dto.py`, `write_outcome.py`, `http_transport.py`
- Agent tool runner and the `ToolCallResult` consumer; workflow tool-call-state transition implementation (exact files `Unknown`)
- `tests/mcp_servers/shell/test_subprocess_runner.py`, `test_shell_mcp_service.py`, Agent transport and result-consumer tests

## Required Changes
### A. Capture process outcomes
- Keep bounded partial stdout and stderr on timeout; record graceful-signal, forced-kill, and final-wait outcomes.
- Represent an unconfirmed exit as `termination_unconfirmed`; distinguish zero exit, non-zero exit, signal exit, timeout, resource-limit termination, spawn failure, and unconfirmed termination.
- Clean up `communicate()` tasks, pipes, and process-group resources on every path.

### B. Propagate write outcomes
- Populate the write-outcome field on `DispatchResult` and the shell result; the optional field on the MCP response model and the shared transport DTOs, its HTTP parsing, and the Agent consumption of `NO_AUTO_RETRY_OUTCOMES` are owned by `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md` and are reused, not re-added.
- Define the mapping from shell outcomes to `applied`, `confirmed_not_applied`, `partially_applied`, `outcome_unknown`, `termination_unconfirmed`, and `applied_audit_failed`.
- Persist terminal outcomes correctly in dedup state; keep `retry_policy="never"`.

### C. Define stable error codes
- One closed vocabulary across response, audit, health, and Agent handling, containing at least: `command_not_allowed`, `argument_shape_not_allowed`, `cwd_not_allowed`, `environment_not_allowed`, `sandbox_unavailable`, `execution_user_unavailable`, `idempotency_key_required`, `dedup_store_error`, `timeout`, `termination_unconfirmed`, `resource_limit_exceeded`, `spawn_failed`, `nonzero_exit`, `audit_persist_failed`, `unexpected_error`.
- Never return raw exception text or secrets.

## Constraints
- Preserve `retry_policy="never"`; an uncertain result is never replayed automatically.
- Do not add a second write-outcome vocabulary or a second transport field; extend the shared definitions.
- The spelling of the not-applied outcome (`confirmed-not-applied` today, `confirmed_not_applied` in the proposal) is decided in `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`; this issue consumes the decision and must not pick a spelling on its own.
- Persisted workflow or dedup schema changes follow `rules/persisted-schema-change.md`.

## Acceptance Criteria
- A timeout and an ordinary success are machine-distinguishable.
- Partial output is retained within the configured bound.
- Unconfirmed process termination is reported explicitly and recorded as such.
- Agent, deduplication, audit, and workflow use the same outcome vocabulary.
- Stable codes replace message parsing in tests and consumers.
- `side_effect_applied` is based on execution evidence.
- No subprocess, pipe, or task remains after completion on any path.
- Tests cover every terminal result and every stable error code.

## Testing Expectations
- Unit tests for each terminal result in `test_subprocess_runner.py` (timeout with partial output, signal exit, final-wait timeout, spawn failure, resource limit).
- Dispatcher and transport tests for outcome propagation; dedup terminal-state persistence tests; Agent tool-result consumer tests; a leak check (no remaining process, pipe, or task).
- Full validation per `rules/toolchain.md`; run the dedup, workflow, and transport test directories.

## Documentation Impact
Update the write-outcome, dedup, transport, and shell documentation for the outcome mapping, the error-code vocabulary, and the no-auto-retry rule; record Needs Confirmation items for unresolved consumer behavior. Describe the contract, not field-by-field tables (`skills/DESIGN.md`).

## Out of Scope
- Command, environment, CWD, and identity policy (issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md).
- Audit persistence and the intent and completion events (issues/20261202-145117_shellmcp003_shell-audit-writer-events.md).
- Dedup gate fail-open behavior for retryable non-shell tools.
- Adding the optional field to `CallToolResponse` and the shared DTOs (owned by the `filemcp003` issue named above).

## Dependencies
- Depends on issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md.
- Depends on `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md` (open) for the transport write-outcome field and the Agent retry wiring; do not start the propagation steps before it lands.
- Coordinate with `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`, which extends the shared vocabulary with the same new values (`partially_applied`, `termination_unconfirmed`, `applied_postcondition_failed`, `rejected`, `denied`) and owns the spelling decision; add each value once, in one change.
- Blocks issues/20261202-145117_shellmcp003_shell-audit-writer-events.md.

## Unresolved Questions
- 不明: the final spelling of the not-applied outcome (owned by the `auditsql004` issue).
- 不明: how a shell command that exits non-zero maps to a write outcome (`partially_applied` versus `applied` with a failure code); the shell cannot prove what a command changed, so a conservative rule (a spawned side-effecting command is never `confirmed_not_applied` unless it failed before spawn) must be confirmed by the owner.
- 不明: where the Agent consumes the shell result and how workflow `tool_call_state` transitions use it.
- 不明: whether the second, unconditional kill method is used by anything besides the `ShellService` wrapper (decide whether it is removed here or in issues/20261202-145120_shellmcp006_shell-test-docs-cleanup.md).

## AI Implementation Instruction
- Extend `shared/write_outcome.py`; do not create a parallel vocabulary.
- Do not change dedup semantics beyond persisting the terminal outcome and honoring no-auto-retry.
- Stop and report if the `filemcp003` field is not available when the propagation steps begin.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-145116
- **Related target files**: `scripts/mcp_servers/shell/subprocess_runner.py`, `scripts/mcp_servers/shell/shell_models.py`, `scripts/mcp_servers/shell/shell_service.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/dedup_gate.py`, `scripts/shared/transport_dto.py`, `scripts/shared/write_outcome.py`
