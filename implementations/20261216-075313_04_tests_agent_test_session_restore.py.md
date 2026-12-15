## Goal

- Replace the three `n_messages` assertions in tests/agent/test_session_restore.py with `fetched` assertions - `:70` becomes `fetched == 1`, `test_n_messages_reflects_fetched_count` (:166-170) is renamed `test_fetched_reflects_message_count` (new) asserting `fetched == 5`, and `:573` is deleted because the preceding four-count tuple assertion at :572 already pins `fetched` - test count unchanged at 31 (REQ-003).

## Scope

**Release unit**: field deletions with their construction and test sites

## Assumptions

- Verified at HEAD 146f02001 (781 lines): `assert state.result.n_messages == 1` at :70; the equality test at :166-170; `assert r.n_messages == r.fetched` at :573 directly under `assert (r.fetched, r.synthesized, r.dropped, r.restored) == (4, 0, 0, 4)` at :572. Four total `n_messages` occurrences (verified count). 31 collected (re-measured).
- Rename is coverage-preserving (Plan Assumptions): same fixture, same assertion value; no in-repo test-name pins exist (verified) - if an owner surfaces one, revert to a body-only edit and record it.
- Commit order is the Plan's Release units: commit 1 (phases 1-2) deletes both fields with their construction sites and all five test sites as one atomic unit - a deleted dataclass field with a surviving construction kwarg is a TypeError at test time; commit 2 (phases 3-4) is the docs prose edit plus the regeneration check, closed by the gates.
- Verified at HEAD 146f02001 during revalidation: `SessionRestoreResult` field at scripts/agent/services/models.py:138 with the docstring sentence at :133-134; construction at scripts/agent/services/session_restore.py:249 (fetched at :250); snapshot field `correlation_id` at scripts/agent/services/session_transition.py:63 and its `_capture()` assignment at :75; the agent_14 rows sit at :215/:246 (shifted from the plan's :214/:245 by predecessor index regeneration); the REQ-006 export-collision citations were corrected (cli_view.py has no write_file - the seam is scripts/agent/services/io_ports.py:18 and scripts/agent/commands/output_port.py:99/:229); 31/19/84 = 134 collected re-measured.

## Design decisions

- Replace, not drop (Constraint bullet 1): count coverage survives through `fetched`; the :573 line is the only deletion because its value is pinned one line above - after the change no assertion compares two names for the same count (Acceptance Criteria 3).

## Alternatives considered

- Delete the equality test outright (rejected - Constraint bullet 1 requires replacing coverage); keep the old test name (rejected - a test named for a deleted field is stale documentation).

## Implementation

### Target file
`tests/agent/test_session_restore.py`

### Procedure

1. In commit 1 (Plan phase 2): edit the three sites exactly as above; every other pin - including the :572 tuple and all `fetched`/`synthesized`/`dropped`/`restored` assertions - stays byte-identical (Behavior locks).
2. Run `uv run pytest tests/agent/test_session_restore.py -q`: 31 collected before and after, identical outcomes.

### Method

- Three assertion replacements (one with a test-name change); zero tests added or removed.

### Details

- AC-3 grep gate: `rg -n "n_messages" tests/agent/test_session_restore.py` reports no match after the change.

## Compatibility considerations

- Test-only; collections identical (31/31).

## Security considerations

- Test-only.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- 31 collected, identical outcomes (AC-3, AC-6).
- `test_plain_rows_are_fetched_and_restored_only` still asserts the four-count tuple (AC-3).

## Completion criteria

- Count coverage survives the field deletion with one name per count asserted (REQ-003; AC-3).

## Out of Scope

- the kwarg site in the commands test (sibling procedure 05) and the source deletions (sibling procedures 01-03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the three n_messages assertions and rename the equality test | Pending | — | — | REQ-003; commit 1; Plan step 2 |
| 2 | Run the suite at 31 collected green | Pending | — | — | AC-3, AC-6 |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/done/20261214-111832_sessrev008_drop-unread-dto-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193953_sessrev008_drop-unread-dto-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-075313
- **Related target files**: `tests/agent/test_session_restore.py`
