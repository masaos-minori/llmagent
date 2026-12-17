## Goal
Make `test_notes_replace_is_idempotent` independent of the wall clock (`REQ-002`: both calls carry fixed stamps, and a second case proves the notes cell survives differing stamps) and record its characterization and mechanism (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `tests/tools/test_set_step_status_batch.py` only. `tools/set_step_status_batch.py` MUST NOT change (Plan Out-of-Scope).

## Assumptions
- Mechanism: with `status` `Completed` and no `started`/`completed`, the tool stamps both cells from `_ts()` (`tools/set_step_status_batch.py:80-86`), which reads `datetime.now()` (`:57`); two calls that straddle a second write different stamps and the byte comparison fails. Label: `Explicit in code`, Confidence High.
- The Plan's Issue text prescribes a fixed `--date`; the tool has no such option. The fix uses the record's `started`/`completed` fields instead (Plan Assumptions).
- `update_status_table` overwrites the `Started`/`Completed` cells when `started`/`completed` are given (`tools/_workitem_status_table.py:184-189`), so the second call's stamps replace the first call's.

## Design decisions
- Pass explicit stamps in the record; do not set `SOURCE_DATE_EPOCH` and do not patch `_ts`, so the tool's default clock path stays untouched.
- The new case asserts on cells, not on file bytes, so it cannot return to a byte comparison that includes stamps.

## Alternatives considered
- Setting `SOURCE_DATE_EPOCH` with `monkeypatch.setenv`: works, but mutates process environment and leaves the explicit-field path unexercised; rejected.
- Asserting only that the notes cell is equal, without pinning: still reads the wall clock twice; rejected.

## Implementation
### Target file
`tests/tools/test_set_step_status_batch.py`

### Procedure
1. Before editing, run the node serially and with `--rerun-alone`; record the label in this document's Execution Status notes.
2. In `test_notes_replace_is_idempotent` (`tests/tools/test_set_step_status_batch.py:60-67`), add `"started": STAMP_A` and `"completed": STAMP_A` to the record, so both `_run` calls are clock-free.
3. Add the new test after it.

### Method
- Add module constants `_STAMP_A = "20261217-090000"` and `_STAMP_B = "20261217-090001"` (new) next to `TABLE`.
- Edited node: record is `{"path": str(procedure), "step": 1, "status": "Completed", "notes": "done", "started": _STAMP_A, "completed": _STAMP_A}`; the rest of the node is unchanged.

### Details
- New test `test_notes_replace_keeps_the_notes_when_the_stamps_differ` (new): build the record with `_STAMP_A` (new), call `_run`; build the same record with `_STAMP_B` (new), call `_run`; read `_cells(procedure, 1)` after each call. Assert the notes cell (index 5) equals `"done"` after both calls, the `Started` and `Completed` cells (indices 3 and 4) equal `_STAMP_A` (new) after the first call and `_STAMP_B` (new) after the second, and the status cell is `Completed`.
- Cell indices follow `_cells`: Step, Description, Status, Started, Completed, Notes.

## Compatibility considerations
N/A: test-only change; no public contract moves and the tool's default behavior is unchanged.

## Security considerations
N/A: test-only change; no runtime, credential or trust-boundary effect.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_set_step_status_batch.py -p no:randomly -q` (all pass, including the new case).
- `uv run python tools/compare_test_baseline.py <junit-xml> --rerun-alone` characterization before the edit (`Explicit in code`, no reproduction needed).
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on the file.
- `git diff --stat` shows no change to `tools/set_step_status_batch.py`.

## Completion criteria
- Neither call of `test_notes_replace_is_idempotent` reads the wall clock.
- The two-stamp case passes and asserts on cells.
- `tools/set_step_status_batch.py` is unchanged and still stamps the current time when no stamp is given.

## Out of Scope
- Changing `_ts()` or adding a `--date` option; the five-run series (Plan step 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterize `test_notes_replace_is_idempotent` serially and with `compare_test_baseline.py --rerun-alone`; record the label | Completed | 20261217-111727 | 20261217-111727 |  |
| 2 | Pin `started` and `completed` in the record of `test_notes_replace_is_idempotent` | Completed | 20261217-111727 | 20261217-111727 |  |
| 3 | Add `test_notes_replace_keeps_the_notes_when_the_stamps_differ` (new) | Completed | 20261217-111727 | 20261217-111727 |  |
| 4 | Run the targeted validation commands and ruff/mypy on the file | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-002`, `REQ-001`
- **Source issue**: issues/done/20261215-064740_flaky001_flaky-full-suite-nodes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-100628_flaky001_flaky-full-suite-nodes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102731
- **Related target files**: `tests/tools/test_set_step_status_batch.py`
