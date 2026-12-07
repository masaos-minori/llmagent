# security(shell-mcp): replace raw shell audit files with typed Audit Writer events

## Priority
High

## Summary
Emit one typed audit event per authenticated `shell_run` call through the common Audit Writer, recording only non-sensitive identifiers, hashes, policy decisions, and typed outcomes, and make an audit-persistence failure visible to the caller and workflow state. This is the Shell-specific slice of the audit migration: redaction, early-rejection coverage, and the intent and completion boundary. Work package 3 of 6 of the Shell MCP consolidation.

## Background
Evidence (Explicit in code, verified against master on 2026-12-02):
- The shell server calls the shared `_audit_log` helper from `scripts/mcp_servers/audit.py` for the common record, and `ShellService` additionally appends a line to a dedicated file configured by `audit_log_path`. The dedicated line format contains the raw command, the raw `argv`, the CWD, the effective UID, the exit status, and timing (the method's docstring lists `cmd`, `argv`, `cwd`, `uid`, `exit`).
- `ShellConfig` and the `ShellPolicy` protocol carry `audit_log_path`; `config/shell_mcp_server.toml` sets it; the server module docstring still states that executions are audit-logged to the dedicated file.
- The shared helper writes through the application logger, which gives no durable commit acknowledgment.
- Needs confirmation: the source note reports that early rejection paths can return before the common record is written; this was not traced in the shell server handler.

Overlap with open audit issues (read in full on 2026-12-02):
- `issues/20261201-182228_auditsql003_audit-emission-migration.md` migrates the MCP shared audit path and, after verification, also the per-server direct writers including Shell and GitHub, but states that legacy writers and configuration are deleted only in the final issue.
- `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md` deletes `audit_log_path`, the dedicated writers, and the matching documentation in one final cutover.
- `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md` defines the intent-before-dispatch contract and the Agent-versus-server intent rule.
This issue must not duplicate their shared work; it owns what is specific to the shell tool.

## Problem
The shell server maintains two competing audit records, and the dedicated one stores raw command lines, raw arguments, and absolute paths that can contain credentials, URLs, and personal data. Early rejection paths can return without a common record. Neither path gives a durable acknowledgment, and a failure of the dedicated writer does not change the tool result. This conflicts with the architecture in which one Audit Writer and `audit.sqlite` are the audit system of record.

## Reason for Change
After the Writer, event contract, and emission migration exist, the shell tool is the tool with the highest data-sensitivity in its audit fields and the one whose side effects cannot be proven afterwards. Priority High: security-sensitive audit and privacy behavior.

## Implementation Intent
- One typed audit event per authenticated call, emitted through the shared `AuditClient` and the exactly-once emission guard used by the other MCP servers; no second shell-specific audit writer.
- Redaction at the source: the event carries the validated executable identity or hash, an argument hash and policy classification, and an authorized-root-relative CWD identifier or hash; it never carries raw command text, raw arguments, absolute CWD, or environment values.
- Audit-persistence failure is part of the result contract from issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md, not an ordinary success or ordinary failure.
- Correlate by logical call ID, request ID, session ID, and operation ID so shell events join with Agent and dedup state.

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_server.py`, `shell_service.py`
- `scripts/mcp_servers/audit.py`, `scripts/shared/write_outcome.py`, `scripts/shared/transport_dto.py`
- `config/shell_mcp_server.toml`
- `tests/mcp_servers/shell/test_shell_server_endpoints.py`, `test_shell_mcp_service.py`
- Audit client, Writer, canonical event DTO, and integration tests from the audit issues (read-only dependency; locations `Unknown` until they exist)

## Required Changes
- Stop writing audit JSON through application logging for shell calls and create the audit-emission context at authenticated call entry.
- Audit disabled, malformed-context, validation, authorization, timeout, and unexpected-error outcomes (early rejection included).
- Record executable identity or hash, argument hash, and policy classification; convert the CWD to a relative identifier or hash; never persist environment values.
- Propagate Audit Writer commit failure through the result contract from issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md.
- Determine and implement the intent and completion boundary for shell execution, aligned with the Agent-level intent rule decided in the `auditsql004` issue.
- Correlate events by logical call ID, request ID, session ID, and operation ID.
- Replace the raw-log tests with typed audit-event integration tests.
- Remove the dedicated shell audit writer and `audit_log_path` (see Unresolved Questions for the timing against the final cutover).

## Constraints
- Raw command text, raw `argv`, absolute CWD, environment values, and secrets must not be persisted.
- No cross-store transaction; ordering provides correlation, not atomicity.
- Keep application logs, MCP stderr, and session diagnostics unchanged.
- Do not delete the other servers' legacy writers here.

## Acceptance Criteria
- Raw command, raw arguments, absolute CWD, and secrets are absent from audit records.
- Every authenticated call emits exactly one terminal event, and early rejection paths are audited.
- There is one audit system of record for shell calls; no dedicated shell audit file is written.
- Audit-persistence failure is never reported as ordinary success.
- Shell audit events correlate with Agent and dedup state by operation ID.

## Testing Expectations
- Typed audit-event integration tests for each outcome class and each early-rejection path, a secret-leakage test over the persisted event, an exactly-once test, a Writer-outage test (the call reports the audit failure outcome), and a correlation test joining shell, Agent, and dedup records.
- Remove obsolete raw-log tests with the writer. Full validation per `rules/toolchain.md`.

## Documentation Impact
Update the shell and MCP audit documentation for the single audit path, the redaction rules, the intent and completion boundary, and the audit-failure outcome; record Needs Confirmation items for any open boundary decision. Do not describe the removed file or a migration history in current documentation.

## Out of Scope
- Audit Writer, event contract, IPC, and the shared emission migration (the `auditsql002` and `auditsql003` issues).
- Retention, backup, query, and export of audit data.
- Deleting audit configuration and writers for other servers and the documentation synchronization (the `auditsql006` issue).

## Dependencies
- Depends on issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md and issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md.
- Depends on `issues/20261201-182227_auditsql002_audit-event-store-contract.md` and `issues/20261201-182228_auditsql003_audit-emission-migration.md`; do not start before the Writer and `AuditClient` are available.
- Coordinate with `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md` (intent and completion rule) and `issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md` (final deletion of `audit_log_path`).
- Blocks issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md.

## Unresolved Questions
- 不明: whether the dedicated shell writer and `audit_log_path` are removed in this issue (the memo instruction) or in the single final cutover of the `auditsql006` issue (the sibling instruction says legacy deletion happens there). Recommendation: stop writing to the dedicated file in this issue and let the final cutover delete the configuration key, so one removed-name check covers all servers; the owner must confirm.
- 不明: whether early rejection paths currently skip the common record (needs a trace of the shell server handler).
- 不明: the exact shell intent and completion event boundary, given the Agent-level intent rule is not decided yet.
- 不明: the authorized-root-relative CWD identifier format (relative path versus hash).

## AI Implementation Instruction
- Change only the shell tool's emission path and its redaction; reuse the shared `AuditClient` and emission guard.
- Do not add a shell-specific audit schema or writer.
- Stop and report if the Writer, event contract, or emission migration is not available.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-145117
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/shell_service.py`, `scripts/mcp_servers/audit.py`, `scripts/shared/write_outcome.py`, `scripts/shared/transport_dto.py`, `config/shell_mcp_server.toml`
