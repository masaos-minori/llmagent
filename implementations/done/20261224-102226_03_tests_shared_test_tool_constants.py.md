## Goal
Pin `edit_file` as explicitly non-retryable (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
- `TestRetryClassDriftConsistency`.

## Assumptions
- The class helper `_declared_policies` returns the declared policy per tool name.

- The Plan `adrrev001` is Frozen at evidence revision 89741823f; unchanged files were not re-verified (check_evidence_freshness exit 0).

## Design decisions
- Follow the shape of `test_trigger_workflow_is_explicitly_non_retryable`.

## Alternatives considered
- A degraded-path-only exclusion in `dispatch.py`: rejected in the Plan (second authority; healthy-path replay remains).

## Implementation
### Target file
`tests/shared/test_tool_constants.py`

### Procedure
- Add `test_edit_file_is_explicitly_non_retryable` (new) to `TestRetryClassDriftConsistency`.

### Method
- Assert `edit_file` is in `_declared_policies()`, `retry_policy_is_retryable` is False for it, it is absent from `RETRYABLE_TOOLS`, and present in `ALL_SIDE_EFFECTING_TOOLS`.

### Details
- All names used are already imported at the top of the module.

## Compatibility considerations
- Wire schema and healthy single-call behavior are unchanged; only replay of an interrupted or degraded `edit_file` call changes.

## Security considerations
N/A: no input handling, authentication, or secret change.

## Rollback considerations
- Revert the commit; the declaration returns to its previous value.

## Validation plan
- `uv run pytest tests/shared/test_tool_constants.py -q`; flip the declaration locally to `same_logical_call_only` and confirm the test fails, then restore.

## Completion criteria
- The new test passes and fails when the declaration is reverted.

## Out of Scope
- Existing tests.

- Dedup key, TTL, healthy-path acquisition semantics, other tools' classification, and any ADR-004 text change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add or update tests per Validation plan | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-24 | 2026-12-24 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261224-095249_adrrev001_dedup-edit-fail-closed.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-095814_adrrev001_dedup-edit-fail-closed.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102226
- **Related target files**: `tests/shared/test_tool_constants.py`
