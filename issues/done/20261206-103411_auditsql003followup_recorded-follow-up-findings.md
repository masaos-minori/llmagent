# Follow-up findings recorded during the auditsql003 implementation

## Priority
Medium

## Summary
Record the findings that the `auditsql003` implementation deliberately did not fix: stale documentation claims outside the plan's frozen documentation-update scope, two code-duplication findings, the deferred error-code decision, and the one inherited test failure from the upstream memory-surface removal. Take each finding into its own plan when it is picked up.

## Background
Plan `plans/done/20261203-092459_auditsql003_audit-emission-migration.md` froze its documentation scope to six rows (Phase 8): `agent_10_02`, `mcp_02_03`, `mcp_06_05`, `governance_03`, `ADR-018`, `mcp_06_10`. Findings outside those rows were recorded as follow-ups, not changed. Commit `feat(audit): route audit emission through the contract client` lists them; this issue is the record. The upstream commit `34e285b12` removed the legacy Agent memory surface, and the follow-up test failure below is inherited from that cutover (it also fails on `origin/master` alone).

## Problem
Documentation outside the frozen scope still describes the pre-migration audit model (three-layer writers, per-server JSON-lines audit log files) after the consumers were migrated to the contract client. Two smaller code findings and one deferred decision remain open.

## Reason for Change
The migrated model is now the code reality, so a reader of the unfixed docs gets a description that contradicts the code; the duplicate exception class and the unused config fields are dead surfaces that can mislead a consumer.

## Implementation Intent
Reword the stale docs to the contract-record model, remove the duplicate exception definition, drop or re-scope the unused config fields, and record the error-code decision in `auditsql004`. Do not re-register `/memory`.

## Target Files or Areas
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
- `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
- `docs/91_security/security_01_architecture-and-trust-boundaries.md`
- `docs/91_security/security_02_high-risk-tool-common-policy.md`
- `docs/24_eventbus/eventbus_08_reference_api.md`
- `docs/21_rag/rag_05_03-logging.md`
- `docs/23_agent/agent_10_03_operations-and-observability-workflow-observability.md`
- `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`
- `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
- `scripts/agent/tool_exceptions.py`
- `scripts/mcp_servers/file/` (config-layer `audit_log_path` fields and the `server.audit_log_writable` posture check)
- `tests/docs/test_command_docs_sync.py`

## Required Changes
- Reword the stale claims in the nine docs above to the contract-record emission model (single client entry point, no per-server audit log file), keeping each doc's task-scope mapping.
- Remove the duplicate `AuditUnavailableError` in `scripts/agent/tool_exceptions.py`; consumers should catch the class defined in `scripts/audit_store/client.py` (single definition).
- Remove or re-scope the unused config-layer `audit_log_path` fields and the `server.audit_log_writable` posture check in `scripts/mcp_servers/file/`; ADR-018 INV-02 forbids a client store path key, so the owner decides before any value is reintroduced.
- Add an `audit_unavailable` code to `ERROR_CODES` only when plan `auditsql004` freezes the naming vocabulary; `validate_event()` currently rejects out-of-vocabulary codes, so the boundary refusal has no code of its own until then.
- Align `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry` with the post-cutover registry once `SHARED-003` resolves the retired `/memory` command; the test currently fails because it requires `/memory` to still be registered.

## Constraints
- The frozen audit event contract (29 `AuditEvent` fields, `OUTCOMES`, `DETAIL_KEYS`, `MAX_EVENT_BYTES`) must not change under this issue.
- Docs changes must stay inside each doc's `docs/00_index.md` task-scope mapping.

## Acceptance Criteria
- `uv run python tools/check_compat_shims.py --check-removed-names --check-doc-symbols` is clean.
- `tests/docs/test_command_docs_sync.py` passes.
- `AuditUnavailableError` has exactly one definition under `scripts/`.
- No `scripts/mcp_servers/file/` config field is unread by any consumer, or the field is documented with an owner decision.
- The full suite has no failure inherited from `34e285b12`.

## Testing Expectations
- Docs consistency gates (`check_docs_quality`, `check_compat_shims`, `generate_reference_table --check`).
- `tests/docs/test_command_docs_sync.py` and `tests/tools/test_check_compat_shims.py` pass.
- No new behavior tests are required unless the config-field removal changes the health posture output, in which case `tests/mcp_servers/file/` posture tests are updated.

## Documentation Impact
The nine docs listed above are the documentation impact itself. `SHARED-003` in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` already covers the memory document-code mismatch; no new governance entry is added by this issue.

## Out of Scope
- Re-implementing the memory surface removed by `34e285b12`.
- Changing the audit event contract or the `ERROR_CODES` vocabulary before `auditsql004` freezes it.

## Dependencies
- `SHARED-003` (Agent memory model retired; the `/memory` command registration decision).
- Plan `auditsql004` (error-code naming decisions).
- ADR-018 INV-02 (no client store path key).

## Unresolved Questions
- `rules/path-convention.md` in the procedure severity table was recorded as a probable miswriting of `rules/filename-collision.md` during verification; the reference is no longer present in the current tree, so it is not actionable until it reappears.

## AI Implementation Instruction
Do not implement here; this issue is the record. When planned, keep docs edits inside the task-scope mapping, keep the single exception definition in `scripts/audit_store/client.py`, and do not re-register `/memory` before `SHARED-003` is resolved.

## Traceability
- **Workflow phase**: N/A: manually filed (recorded during the `code-implementation` phase of Plan `auditsql003`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261206-103411
- **Related target files**: the nine docs, `scripts/agent/tool_exceptions.py`, `scripts/mcp_servers/file/`, `tests/docs/test_command_docs_sync.py` listed in Target Files or Areas
