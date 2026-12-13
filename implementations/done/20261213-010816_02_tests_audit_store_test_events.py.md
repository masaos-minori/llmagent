## Goal
- Move the pinned `maintenance_op` key set to seven keys, and prove the link key is accepted for `maintenance_op`
  and refused for every other event type (REQ-001; AC-1).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `TestDetailsAllowList` in `tests/audit_store/test_events.py`, the run-key pin at lines 160-170, and one
  new test.
- Out of scope: the field-shape tests above the class, the preview-key test.

## Assumptions
- The pin is the only place the six run keys are written as a literal set, so it is the assertion that must change;
  the coverage test at line 156 already proves every event type has its own entry.
- Follow the existing single-key pattern at line 175 (`test_termination_result_passes_only_for_mcp_tool_exec`),
  which registers one key for one type and asserts the others refuse it.

## Design decisions
- Assert both directions in one test: pass for `maintenance_op`, refuse for two other types, so a key added to the
  wrong entry cannot pass the pin alone.

## Alternatives considered
- N/A: this row only moves a pinned set and adds one case for row 1.

## Implementation
### Target file
`tests/audit_store/test_events.py`

### Procedure
- Add `resolved_operation` (new) to the `run_keys` literal at lines 160-167 and keep the equality assertion at line 168.
- Reword the docstring at line 159 so it says the six run keys plus the link key plus the preview keys.
- Add `test_link_key_passes_only_for_maintenance_op` (new) in `TestDetailsAllowList`: validate a `maintenance_op`
  event with `details_json={"resolved_operation": "op-1"}`, and assert `validate_event` raises for `mcp_tool_exec`
  and `memory_op` with the same key.

### Method
- Reuse the module's `_event` helper rather than a new fixture.

### Details
- The pinned set stays an explicit literal set so a removed key is visible as a failure of the contract.

## Compatibility considerations
- Row 1 must land in the same commit; with the module unchanged the pin fails.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_events.py -v`
- `uv run ruff format --check tests/audit_store/test_events.py`, `uv run ruff check tests/audit_store/test_events.py`,
  `uv run mypy tests/audit_store`

## Completion criteria
- The pin includes `resolved_operation` (new); the new test passes; the coverage test still passes.

## Out of Scope
- A test that appends through the Writer (row 4 covers the append path).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the run-key pin and its docstring | Completed | — | 20261213-103330 | Files: tests/audit_store/test_events.py; stale check clean; pin moved to seven keys, docstring reworded |
| 2 | Add the pass-only-for-maintenance_op test | Completed | — | 20261213-103336 | new link-key test added; 29 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-103330 | 20261213-113354 | 5 failed, all baselined in tools/known_test_failures_baseline.txt (tests/tools/test_legacy_memory_surface_inventory.py, owned by issues/done/20261127-085936_amem008_legacy-memory-removal.md, unrelated to this batch), 19630 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |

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
- **Requirement ID**: `REQ-001` (the link key is accepted for `maintenance_op` only)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `tests/audit_store/test_events.py`
