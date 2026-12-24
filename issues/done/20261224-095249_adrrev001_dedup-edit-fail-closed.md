# Make edit_file fail closed when the MCP dedup store is unavailable

## Priority
High

## Summary
ADR-004 approves a dedup fail-open exception for retryable tools on the premise that a replayed call causes no duplicate effect. `edit_file` does not satisfy that premise. Narrow the exception so `edit_file` is refused when the dedup store is unavailable.

## Background
- The `docs/10_adr/` review (memo-issue.md policy) found that the exception was approved in ADR-004's Approval Record on 2026-12-06 ("The three Exceptions are approved as written"). Its rationale is that a retryable tool can be replayed without duplicate risk.
- `scripts/mcp_servers/dispatch.py` `_degraded_decision` lets a retryable tool proceed with `dedup_state="store_error"` and refuses a non-retryable tool (`dedup_store_error`).
- `scripts/shared/tool_constants.py` `RETRYABLE_TOOLS` contains write_file, edit_file, create_directory, move_file, delete_file, delete_directory, rag_delete_document.
- `scripts/mcp_servers/file/write_service.py` `_apply_text_edits` raises when `old_text` is absent and replaces only the first occurrence (`modified.replace(op.old_text, op.new_text, 1)`). Replaying a succeeded edit is therefore rejected when `new_text` does not contain `old_text`, but is applied a second time when `new_text` contains `old_text` (an anchor-preserving insertion).
- The file tools declare `retry_policy: same_logical_call_only` and `idempotency_required: True` (`scripts/mcp_servers/file/write_tools.py`).
- Adversarial verification result (corrects the first draft): the retry authority is each tool's declared `retry_policy` (`scripts/shared/tool_metadata.py` `retry_policy_is_retryable`; `scripts/mcp_servers/dispatch.py` `_retryable` and `configure_tool_retry_policies`), not `RETRYABLE_TOOLS`, which is reference data pinned equal to the declarations by `tests/shared/test_tool_constants.py` `test_retryable_reference_equals_declared_retryable`. The Agent side uses the same declaration (`scripts/agent/tool_call_identity.py` `_classify_retry_class`).
- The same classification also drives healthy-store recovery: `scripts/mcp_servers/dedup_gate.py` passes `allow_interrupted_recovery=retryable`, so an interrupted `edit_file` row whose lease expired is reacquired and replayed. The double-application risk therefore is not limited to the degraded path.
- Evidence labels: dispatch and write_service behavior are Confirmed by reading the code. The double-application case is Derived from the code and has not been reproduced by a test.

## Problem
When the dedup store is unavailable or being recreated and the same `edit_file` call is resent, the edit can be applied twice. The ADR rationale and the declared `idempotency_required: True` do not hold for this tool.

## Reason for Change
The exception silently changes file content in a failure window. The ADR rationale is wrong for one member of the approved set, so the approved scope must be corrected rather than left as a latent data-integrity risk.

## Implementation Intent
Keep the approved exception for tools whose replay is harmless or rejected. Treat `edit_file` as fail-closed in the degraded path only; do not change the healthy-store dedup behavior. Because this narrows the approved exception, the ADR change needs an owner approval record in the same change (the implementer must not write approval text).

## Target Files or Areas
- `scripts/mcp_servers/dispatch.py` (degraded-path decision; read-only under option (a))
- `scripts/mcp_servers/file/write_tools.py` (declared `retry_policy` of `edit_file`)
- `scripts/shared/tool_constants.py` (`RETRYABLE_TOOLS` reference data, kept equal to the declarations)
- `tests/shared/test_tool_constants.py` (drift test), `tests/mcp_servers/test_mcp_dispatch.py`
- `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` (exception wording and rationale)
- `tests/mcp_servers/` dispatch and dedup tests

## Required Changes
- Decide, with the owner, between (a) declaring `edit_file` non-retryable in `write_tools.py` (one authority; fail-closed in the degraded path and no interrupted-row replay in the healthy path; recommended) and (b) a degraded-path-only exclusion in `dispatch.py` (leaves the healthy-path replay).
- Under (a), keep `RETRYABLE_TOOLS` equal to the declarations and check that Agent-side retry orchestration for `edit_file` is acceptable.
- Make `edit_file` refuse with `dedup_store_error` when the store is unavailable.
- Update the ADR-004 exception rationale to state that the exception covers only tools whose replay is harmless or rejected; list which tools qualify.
- Add a test that replays an anchor-preserving `edit_file` and shows the double application is prevented in the degraded path.

## Constraints
- Healthy-store dedup behavior and the response contract of the other retryable tools must not change.
- The ADR change alters an approved exception: it needs an owner Approval Record entry (role, date, reference) written by the owner, not by the implementer.

## Acceptance Criteria
- With the dedup store forced to raise, a non-dry `edit_file` call returns the `dedup_store_error` refusal and the file is unchanged.
- With the dedup store forced to raise, write_file, create_directory, move_file, delete_file, delete_directory, and rag_delete_document keep their current behavior.
- A regression test covers an edit whose `new_text` contains `old_text`.
- ADR-004's exception text matches the implementation; `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- Unit tests for the degraded decision per tool; a dispatch-level test with a failing dedup store.
- `uv run pytest tests/mcp_servers -q`, ruff, and mypy on touched modules.

## Documentation Impact
Update ADR-004 (exception scope and rationale, failure behavior) and any dependent description of the dedup degraded path in `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`. Record the replay-safety classification per tool.

## Out of Scope
- Changing the dedup key, TTL, or healthy-path semantics.
- Adding content-hash preconditions to the `edit_file` API (a possible later alternative, not part of this issue).

## Dependencies
- N/A: none (no open sibling issue or plan touches these files; checked with `uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "edit_file"`).

## Unresolved Questions
- Whether `move_file` and `rag_delete_document` replay safely is Needs confirmation (read, not tested). `rag_delete_document` declares `same_logical_call_only` in `rag_pipeline_tools.py` (line near 87).
- Whether Agent-side retry of an interrupted `edit_file` is relied on anywhere: 不明.
- Whether the owner prefers a content-precondition design over fail-closed is 不明.

## AI Implementation Instruction
Keep the change minimal. Do not write approval records. Do not alter healthy-path dedup. Stop and report if the retryable classification is used by other consumers than dispatch.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095249
- **Related target files**: `scripts/mcp_servers/dispatch.py`, `scripts/shared/tool_constants.py`, `scripts/mcp_servers/file/write_service.py`, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`
