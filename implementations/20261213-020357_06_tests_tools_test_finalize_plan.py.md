## Goal
- Add the pass-through tests that are red before the source change: the post-freeze call gains `--show-rows` when
  the flag is set and stays the pinned tuple when it is not (REQ-006, REQ-007; AC-5, AC-6).

## Scope
**Release unit**: red tests, shared field, and option

- In scope: `tests/tools/test_finalize_plan.py` — the two pass-through tests.
- Out of scope: the 9 existing tests, the pinned call tuple assertions themselves, and the tool implementation
  (row 5).

## Assumptions
- The module's pattern is a stubbed runner: the existing tests call `run()` positionally at 41, 55, 64, 72, 86, 102,
  111, so the new calls keep the positional form and pass `show_rows` (new) as the keyword.
- `test_post_freeze_reports_overlaps_without_failing` at 95-105 pins the exact call tuple
  `("check_plan_target_overlaps.py", "--plan", PLAN)`; the flag-unset test asserts that tuple unchanged, and the
  flag-set test asserts the tuple with `--show-rows` appended, so the existing test is not edited, a new test is
  added alongside it.
- The tests do not read the live `plans/` tree; they use the module's fixture pattern.
- The tests are red before row 5 lands because `run()` has no `show_rows` parameter; the red result is recorded with
  the command and the exit code.

## Design decisions
- Assert the recorded call arguments rather than the printed text, since the contract is the forwarding, and the stub
  already records the call.

## Alternatives considered
- Extending the pinned tuple test in place: rejected, that test pins today's default behavior and the Plan keeps it
  green as the flag-unset case.

## Implementation
### Target file
`tests/tools/test_finalize_plan.py`

### Procedure
- Add `test_post_freeze_forwards_show_rows_when_set` (new): call `run()` with `show_rows` (new) set to True on the post-freeze
  stage and assert the recorded call tuple is the pinned tuple plus `--show-rows`.
- Add `test_post_freeze_omits_show_rows_when_unset` (new): call `run()` with the default and assert the pinned tuple
  unchanged, keeping the stage's exit code 0.
- Keep every existing test unchanged.

### Method
- Reuse the module's existing stubbed-runner helper, one case per test.

### Details
- The recorded red run is `uv run pytest tests/tools/test_finalize_plan.py -q` before row 5 lands.

## Compatibility considerations
- The seven positional call sites in the module pass unchanged once row 5 adds the keyword-defaulted parameter; the
  tests are red at collection time before it lands, which is the recorded red state.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- Revert the commit; the tests return to the red state, which is the state the release unit exists to leave.

## Validation plan
- `uv run pytest tests/tools/test_finalize_plan.py` — red before row 5, green after it
- Mutation check: revert the pass-through, then the flag-set test fails
- `uv run ruff check tests/tools/test_finalize_plan.py`, `uv run mypy tests/tools/test_finalize_plan.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The two pass-through tests exist, are red before row 5 and green after it, and the 9 existing tests still pass.

## Out of Scope
- The tool implementation and the live smoke run (row 5 and the Plan's Phase 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two pass-through tests and record the red results against the unfixed tool | Pending | — | — | |
| 2 | Re-run the module after row 5 lands and run the mutation check | Pending | — | — | |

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
- **Requirement ID**: `REQ-006` (the pass-through pinned by the tests), `REQ-007` (red-before/green-after tests)
- **Source issue**: issues/20261211-104225_ovlap001_show-overlap-row-details.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-192638_ovlap001_show-overlap-row-details.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-020357
- **Related target files**: `tests/tools/test_finalize_plan.py`
