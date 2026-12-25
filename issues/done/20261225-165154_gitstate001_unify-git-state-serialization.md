# Remove the unread git pipeline audit record and other dead git request code

## Priority
Medium

## Summary
Delete `PipelineResult.audit_record` and `RepositoryState.audit()`, which no record reads, with the unreachable statement in the latter and the unused `RepositoryStateMixin`, and re-point ADR-012 verification at the record git-mcp actually writes.

## Background
The audit record for a git call is assembled in `git_server.call_tool`, which serializes pre and post snapshots with `_serialize_state()`. `PipelineResult.reject()` and `ok_result()` separately fill `audit_record` from `RepositoryState.audit()`.

## Problem
`rg -n "\.audit_record" scripts tests` finds no reader, so the field is computed and discarded on every pipeline result. `RepositoryState.audit()` is otherwise called only by tests and ends with a `return Rejection(...)` after its `return` (unreachable; `uv run vulture` reports it). `git_models.RepositoryStateMixin` has no subclass or reference (`rg -n RepositoryStateMixin scripts tests`). The ADR-012 verification row for INV-07/INV-10 names three `TestAuditLogVerification` tests that only assert `audit()` returns a dict, so they do not verify the written record, which also carries the path identifier rather than the raw path `audit()` returns.

## Reason for Change
Two serializations of the same state exist and the documented verification covers the unused one.

## Implementation Intent
Keep `_serialize_state()` as the single serialization. Delete the unused one and replace the three weak tests with assertions on the appended record's repository identity, pre-condition and post-condition.

## Target Files or Areas
- `scripts/mcp_servers/git/write_protection_pipeline.py`
- `scripts/mcp_servers/git/repository_state.py`
- `scripts/mcp_servers/git/git_models.py`
- `tests/mcp_servers/git/test_repository_state.py`
- `tests/mcp_servers/git/test_mcp_git.py`
- `tests/mcp_servers/git/test_git_service_dispatch.py` and `tests/mcp_servers/git/test_git_security_compliance.py` (they also stub `audit`)
- `tests/mcp_servers/git/test_git_live_enforcement.py` (record tests)
- `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`

## Required Changes
- Remove `audit_record` from `PipelineResult` and its two assignments.
- Remove `RepositoryState.audit()` including the trailing unreachable statement.
- Remove `RepositoryStateMixin` and its then-unused `RepositoryState` import.
- Drop the `snap.audit.return_value` stubs.
- Replace `TestAuditLogVerification` with tests of the written record and update the ADR-012 verification row.

## Constraints
The audit record written by git-mcp, rejection responses and pipeline stage order (ADR-012 DD-09) must not change. INV-07 and INV-10 must keep automated verification.

## Acceptance Criteria
- `rg -n "audit_record=|def audit\(self\)|RepositoryStateMixin" scripts/mcp_servers/git` finds nothing.
- New tests fail when the written record lacks the pre or post condition or the repository identity.
- The ADR-012 verification row names existing tests and `uv run python tools/check_docs_quality.py` passes.
- `uv run pytest tests/mcp_servers/git` passes.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/mcp_servers/git/`.

## Documentation Impact
Required: the ADR-012 verification table (test names only; no decision or invariant changes).

## Out of Scope
`_serialize_state()` behavior, `PipelineResult.rejected_at_stage` and the `stages` accessors used by tests.

## Dependencies
N/A: none. `plans/done/20261224-152626_mcpsrv002_git-server-rejection-helper.md` (unimplemented) changes `git_server.py`, which this issue does not edit.

## Unresolved Questions
Resolved in planning: only test paths in the verification row change; no decision or invariant text changes.

## AI Implementation Instruction
Write the replacement tests before deleting the old ones. Do not change ADR decisions or invariants.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165154
- **Related target files**: `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/git_models.py`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_mcp_git.py`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
