## Goal

Make the module's `_state_row()` fixture construct `ToolCallState` with `args_hash`, so the
7 tests in this module that currently fail with `TypeError` reach their crash-injection
assertions again (REQ-002: the fixture matches the dataclass contract).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- `args_hash` has no default on `ToolCallState` (`tool_call_state_ops.py:38`), so the helper
  must supply it: that is the current `TypeError` in this module's `_state_row()`.
- Nothing reads the fixture's value. `resolve_state()` delegates to `resolve()` → `_read()`, and
  `reconcile()` (line 494) also delegates to `_read()`, which uses `row.tool`
  (`mcp_call_recovery.py:173`) and `row.idempotency_key` (`mcp_call_recovery.py:187-189`) only.
  The only `args_hash` comparison in the store is `mcp_dedup_claim.py:171`, which compares the
  persisted row against the value the child's own `try_acquire_execution()` passes (line 104),
  not against the fixture value. So matching `_ARGS_HASH` keeps the fixture describing the same
  logical call the child recorded — a consistency choice, not a condition any test enforces.
- Verified 20261201 against current source (Plan revision `ff249aafa860`, all cited files
  unchanged): 7 failures in this module, all this helper's `TypeError`, and 1 test (c06, line 384)
  that does not call it.

## Design decisions

- Source the value from the module constant `_ARGS_HASH` (line 46, `crash-args-hash`) rather
  than a new literal, keeping the fixture bound to the value the child-side write path already uses.
- Add it as a trailing keyword argument after `retry_class`, matching the dataclass field order;
  no existing call site or assertion is touched.

## Alternatives considered

N/A: single-helper fixture change with no public-contract, persistence, or security impact.

## Implementation
### Target file
`tests/integration/test_call_state_crash_injection_across_processes.py`

### Procedure
- In `_state_row()` (lines 198-209), add `args_hash=_ARGS_HASH,` to the `ToolCallState`
  construction, after `retry_class="none",`.

### Method
Direct edit of the one helper body. `ToolCallState` is already imported and `_ARGS_HASH` is
already defined and used by the child-side INSERT, so no import or module-level change is needed.

### Details
The 7 failing tests in this module all fail inside this helper — directly or through
`_assert_three_sources()` (line 242) — before the crash-effect assertions run; the one passing
test (c06) does not call it. Call sites: 267, 372, 494, 495 plus the helper itself. The change is
one added argument — no test body, fixture value, or assertion is altered (REQ-003).

## Compatibility considerations

N/A: test-side fixture shape only; the production contract is not modified and no consumer reads
the fixture value.

## Security considerations

N/A: test fixture constant.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/integration/test_call_state_crash_injection_across_processes.py -m integration -q`
  — 8 tests, exit 0 (AC-001, run together with the sibling module per the plan).
- `uv run ruff format --check tests/integration/test_call_state_crash_injection_across_processes.py` and
  `uv run ruff check tests/integration/test_call_state_crash_injection_across_processes.py`.
- Full suite: no new failure attributable to this change (AC-003).
- Diff-scope check: the added argument is the only change in this file (AC-002).

## Completion criteria

The 8 tests in this module pass (exit 0), the supplied value is the module constant rather than a
literal, and the diff contains only the added `args_hash` argument in `_state_row()`.

## Out of Scope

- `scripts/agent/workflow/tool_call_state_ops.py` and `scripts/agent/mcp_call_recovery.py`:
  reference only, not modified.
- The sibling module `tests/integration/test_call_state_matrix_across_processes.py`
  (covered by procedure 01 of the same plan).
- No new tests, no `xfail` or skip markers, no weakened assertions, no deploy step.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `args_hash=_ARGS_HASH,` to `_state_row()` per Procedure | Completed | — | — | Changed: tests/integration/test_call_state_crash_injection_across_processes.py (_state_row: +args_hash=_ARGS_HASH) |
| 2 | Run the targeted pytest run (AC-001) | Completed | — | — | 8 passed (-m integration, -p no:randomly); diff-scope: 1 insertion only |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Fast gates pass; end-of-batch run passed (shared with procedure 01): full suite 17197 passed / 4 skipped, diff-cover no lines in diff; docs N/A |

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
- **Requirement ID**: REQ-002 (crash-injection fixture helper matches the `ToolCallState` contract)
- **Source issue**: issues/20261130-204215_mcpdl007_fix-call-state-tests.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261130-211220_mcpdl007_fix-call-state-tests.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-145130
- **Related target files**: `tests/integration/test_call_state_crash_injection_across_processes.py`
