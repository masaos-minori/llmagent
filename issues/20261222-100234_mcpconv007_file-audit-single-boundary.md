# Emit the file-write and file-delete per-call audit record from one guarded boundary

## Priority
Medium

## Summary
`file/write_server.py` and `file/delete_server.py` each emit the per-call `mcp_tool_exec` record from six separate call sites in `call_tool`, through their own copies of `_emit_audit_event`, `_emit_call_tool_audit`, and `_requested_target`. Emit it once, from a single `finally` path, through the shared `AuditEmission` guard that the other auditing servers use, keeping the current outcomes and policies.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 2026-12-22.

- `Explicit in code`: in both servers `_emit_call_tool_audit(` is called six times in `call_tool` (the disabled-tool, argument-validation, and execution-context rejections, the authorization and unexpected-error handlers, and the final result; `file/delete_server.py` lines 256 to 290, the write server has the same shape). `_emit_audit_event` builds the event with `build_event()` and appends it through `append_event()`; a refusal is counted through `count_and_report()`.
- `Explicit in code`: `AuditEmission` (`scripts/mcp_servers/audit.py`) is the per-call guard: one emission per call, a second one is ignored with a warning, and a refusal is the typed `AuditUnavailableError`. cicd, github, mdq, rag_pipeline, shell, web_search, and git use it. Git wraps it in its own `_emit_audit_event` and emits from one `finally`.
- `Documentation only`: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` states the exactly-once guarantee for web-search, cicd, mdq, shell, and git, and says "Other servers record what their server documents state", so file-write and file-delete are not covered by the guarantee.
- `Strongly implied by code`: one record per call holds today by construction (each branch emits once and then returns or re-raises), not structurally. An exception raised outside the dispatch `try` block, for example one other than `ValueError` from `req.validate_args()` or other than `ExecutionContextError` from the context extraction, is not caught by any branch and would emit no record.
- `Documentation only`: the service-level records are separate from this one. `file/delete_service.py::_write_audit_log` writes an intent record before the destructive call with fail-closed behavior and a completion record reported as `applied_audit_failed`; `file/write_service.py::_write_audit_log` is best-effort, per owner decisions of 2026-12-03 and 2026-12-05 recorded in `mcp_02_03`.
- Prior art: `issues/done/20261207-121309_gitreview005_git-audit-exactly-once.md` made the same change for the Git server.

## Problem
Exactly-once emission is not structural in the two file servers, the emission code is duplicated across them, and the documentation has to exclude them from the guarantee.

## Reason for Change
Every other auditing server already uses the shared guard, and the two file servers are the only ones with side-effecting tools outside it, apart from the service-level records which are a different event. No lost record is known; the case is consistency and maintainability, so it is not time-sensitive.

## Implementation Intent
- In each `call_tool`, create one `AuditEmission` at the start of the call and emit from a single `finally` block, covering success, disabled tool, validation, authorization, and unexpected failure.
- Keep the outcome and `error_code` values, the `target_id` path identity, and the `details` keys the existing records carry.
- Move the shared parts (`_requested_target`, the request-to-event mapping) to one place both servers use, since the two copies differ only in the tool names they handle.
- Do not touch the service-level intent and completion records or their failure policies.

## Target Files or Areas
- `scripts/mcp_servers/file/write_server.py`
- `scripts/mcp_servers/file/delete_server.py`
- `scripts/mcp_servers/file/common.py` or `scripts/mcp_servers/audit.py` for the shared part (decided in the Plan)
- `tests/mcp_servers/file/test_file_server_audit_records.py`, `tests/mcp_servers/test_write_dangerous_audit.py`

## Required Changes
- Replace the six branch emissions with one guarded emission per server.
- Deduplicate `_requested_target` and the event mapping.
- Add a test per server that an unexpected exception still yields exactly one record, and that a second emission attempt is ignored.
- Update `mcp_02_03` to include the two servers in the exactly-once statement if the change lands.

## Constraints
- The recorded fields, `outcome` values, and `error_code` values must not change for any existing path.
- An audit refusal must be reported through `count_and_report()` and must not propagate over an in-flight exception, as today.
- The intent-phase fail-closed behavior of file-delete and the best-effort policy of file-write must not change.
- `file-read` stays without audit records.

## Acceptance Criteria
- Each server's `call_tool` contains one emission site.
- For every branch in the existing audit tests, the record is unchanged.
- An unexpected exception raised anywhere in `call_tool`, including before dispatch, yields exactly one record with `outcome="error"`.
- `mcp_02_03` lists the two servers under the exactly-once guarantee, or states why not.

## Testing Expectations
- Characterization first: record the exact events of each branch for both servers before editing.
- Then the existing audit tests unchanged, plus the two new tests; `tests/mcp_servers/file/`, `tests/mcp_servers/test_audit_*`, and the dedup boundary tests.
- ruff, mypy, bandit, import-linter.

## Documentation Impact
Yes: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (the exactly-once statement) and, if it describes the per-branch emission, `mcp_04_02_file-write-file-delete-shell.md`. Record the guarantee and failure behavior, not the code layout.

## Out of Scope
- The service-level intent and completion records and their policies.
- Changing the audit event contract or `audit_store`.
- The `AuditEmission` class itself.
- Other servers.

## Dependencies
- Related: issues/20261222-100235_mcpconv008_tool-annotation-helper.md (the `_annotate_tool` duplication touches the same two server files). Land one first and rebase the other; no hard dependency.
- Prior work not to duplicate: `issues/done/20261207-121309_gitreview005_git-audit-exactly-once.md`.

## Unresolved Questions
- Decision needed: whether the exactly-once guarantee should be extended to the file servers at all, or whether the per-branch form is accepted. The issue assumes it should, matching the other auditing servers.
- Needs confirmation: that no caller depends on the module-level `_emit_audit_event` / `_emit_call_tool_audit` names of these files (tests patching them).

## AI Implementation Instruction
- Record the current per-branch events as a characterization test before editing.
- Do not change service-level audit code or any policy.
- Stop and report if the single-boundary form changes the outcome or error code of any branch.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-100234
- **Related target files**: `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/audit.py`, `tests/mcp_servers/file/test_file_server_audit_records.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
