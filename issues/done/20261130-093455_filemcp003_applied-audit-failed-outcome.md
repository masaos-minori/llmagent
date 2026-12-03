# Propagate the applied_audit_failed outcome from the File delete service to the Agent

## Priority
Medium

## Summary
Carry an applied deletion whose completion audit could not be written as a structured no-auto-retry write outcome from the delete service, through the MCP response and shared transport, to Agent result handling and audit.

## Background
Filed from the local note `memo-issue.md` (Issue 3). Verified against current master on 2026-11-30:
- Confirmed (`Explicit in code`): `delete_service.py` and `delete_server.py` produce and count an `applied_audit_failed` outcome when the completion audit fails after the deletion landed.
- Confirmed (`Explicit in code`): `CallToolResponse` in `scripts/mcp_servers/models.py` carries only the result text, error flag, dedup state, and execution mode; it has no write-outcome field.
- Confirmed (`Explicit in code`): `scripts/shared/write_outcome.py` defines the vocabulary and `NO_AUTO_RETRY_OUTCOMES`, but no module other than its own definition references `NO_AUTO_RETRY_OUTCOMES`, so the set is not connected to any retry or reconciliation path.
- `Needs confirmation`: whether `delete_formatter.py` reduces the outcome to a plain success string (the note says it can); not re-read.
Related archived work: `issues/done/20261119-140513_mcpai006_github-write-retry-policy.md` (shared write-audit contract and the GitHub path) and `issues/done/20261119-140516_mcpai009_file-mcp-hardening.md` (fail-closed intent audit and `applied_audit_failed` in the delete service).

## Problem
The Agent cannot reliably distinguish an ordinary success from an applied side effect whose completion evidence is missing, because the outcome exists only inside the service and in display text. A retry or reconciliation decision made from display text is unsafe.

## Reason for Change
The vocabulary and the delete-side production exist but are not connected end to end, so the no-auto-retry rule cannot be enforced for this outcome. Priority Medium: correctness-adjacent reliability of an audit/retry contract, without an observed incident.

## Implementation Intent
Make the structured outcome authoritative and keep display text secondary. Preserve the fact that the side effect was applied and must not be replayed automatically, and give audit and operators enough information to reconcile. The outcome field is optional and closed-vocabulary so existing responses stay valid; normal success carries none.

## Target Files or Areas
- scripts/shared/write_outcome.py
- scripts/mcp_servers/models.py
- scripts/mcp_servers/file/delete_formatter.py, delete_server.py, delete_service.py
- scripts/shared/transport_dto.py, scripts/shared/http_transport.py
- scripts/agent/tool_runner.py, scripts/agent/tool_result_audit.py
- Direct callers to read before editing: scripts/agent/tool_call_identity.py, scripts/agent/tool_preparation.py
- tests/mcp_servers/file/, tests/shared/ (including `test_http_transport.py`), tests/agent/
- MCP control response and transport DTO documentation (exact files: Unknown)

## Required Changes
- Add an optional closed-vocabulary write outcome to the MCP response and the shared transport DTOs.
- Populate `applied_audit_failed` from file and directory completion-audit failures.
- Parse and retain the outcome in HTTP transport and Agent result handling.
- Record it in the Agent audit.
- Connect `NO_AUTO_RETRY_OUTCOMES` to the actual retry and reconciliation path.
- Update the formatter output without relying on text parsing for control flow.

## Constraints
- An applied side effect must never be turned into an automatically retryable failure.
- Backward compatible: an absent outcome means no classified write outcome.
- Do not weaken authorization, approval, dedup, or fail-closed behavior.
- Type the new transport field with the shared `WriteOutcome` type, not a File-specific copy, so a later extension of the vocabulary (planned in `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`) needs no transport change. Keep the existing outcome values and their spelling unchanged; any rename belongs to that issue.

## Acceptance Criteria
- [ ] The outcome reaches the Agent for file and directory deletion.
- [ ] The Agent audit records that the side effect was applied.
- [ ] The outcome never triggers automatic retry or replay.
- [ ] Normal success carries no classified write outcome.
- [ ] Transport, formatter, audit, and retry tests cover the end-to-end path.

## Testing Expectations
- File and directory propagation tests; transport DTO and parser tests.
- No-auto-retry and audit-correlation tests.
- Run the focused tests under `tests/mcp_servers/file/`, `tests/shared/`, and `tests/agent/`, then ruff, mypy, and import-linter (`PYTHONPATH=scripts uv run lint-imports`), since the change crosses the shared, MCP, and Agent layers.

## Documentation Impact
Documentation must be updated where the MCP control response and transport DTO are described, and the final `applied_audit_failed` wording in issues/20261130-093454_filemcp002_file-protection-docs-correction.md and issues/20261130-093457_filemcp005_audit-docs-write-policy.md depends on this change. Record the outcome contract and its no-retry meaning.

## Out of Scope
- Regenerating or modifying the combined `22_mcp_all` document.
- Other write outcomes' propagation beyond what the shared vocabulary needs.
- Changing the delete service's intent-audit fail-closed behavior.

## Dependencies
- Complete before finalizing the `applied_audit_failed` wording in issues/20261130-093454_filemcp002_file-protection-docs-correction.md and issues/20261130-093457_filemcp005_audit-docs-write-policy.md.
- Related archived work: `issues/done/20261119-140513_mcpai006_github-write-retry-policy.md`, `issues/done/20261119-140516_mcpai009_file-mcp-hardening.md`. No open issue or in-flight plan covered the transport propagation when this issue was filed (checked on 2026-11-30).
- Blocks `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`: that issue extends the vocabulary and adds the audit intent and completion flow on top of the field and Agent handling added here, and does not add the field again. This issue does not depend on the Audit Writer and can proceed now (coordination decision, 2026-12-01).

## Unresolved Questions
- `不明`: whether `delete_formatter.py` currently reduces the outcome to a plain success string.
- `不明`: where the Agent's retry and reconciliation path that should consume `NO_AUTO_RETRY_OUTCOMES` lives; it was not located.
- `不明`: the exact documentation files describing the MCP control response and transport DTO.

## AI Implementation Instruction
Read the listed files, their callers, and tests before editing. Keep the change minimal and layer-clean (shared must not import agent). Do not invent a new outcome vocabulary; use the existing closed set. Add tests before declaring completion and report every criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-093455
- **Related target files**: `scripts/shared/write_outcome.py`, `scripts/mcp_servers/models.py`, `scripts/mcp_servers/file/delete_formatter.py`, `scripts/shared/transport_dto.py`, `scripts/shared/http_transport.py`, `scripts/agent/tool_runner.py`, `scripts/agent/tool_result_audit.py`
