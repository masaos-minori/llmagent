## Goal

- Delete the never-restored `correlation_id` field (scripts/agent/services/session_transition.py:63) and its `_capture()` assignment at :75; `_rollback()` (:197-208) never reads it - `_refresh_correlation()` (:80-83) recomputes the correlation from the restored identity (REQ-002).

## Scope

**Release unit**: field deletions with their construction and test sites

## Assumptions

- Verified at HEAD 146f02001 (223 lines): field `correlation_id: str | None` at :63; assignment `correlation_id=None if session_id is None else str(session_id)` at :75; `_capture()` spans :67-77; `_rollback()` :197-208 restores history, undo_floor, identity, then the stats loop (:204-205) and calls `_refresh_correlation()` (:80-83, importing `refresh_session_correlation` at :29 - the import line the sessrev006 procedure repoints, a disjoint row this Plan leaves).
- Sequencing (Plan Dependencies): the sessrev007 procedures land first - the snapshot's stats field interacts with 007's `reset_session()`/rollback work; after 007 + this deletion the dataclass has exactly five fields, each captured, committed, and restored (Architecture analysis).
- Commit order is the Plan's Release units: commit 1 (phases 1-2) deletes both fields with their construction sites and all five test sites as one atomic unit - a deleted dataclass field with a surviving construction kwarg is a TypeError at test time; commit 2 (phases 3-4) is the docs prose edit plus the regeneration check, closed by the gates.
- Verified at HEAD 146f02001 during revalidation: `SessionRestoreResult` field at scripts/agent/services/models.py:138 with the docstring sentence at :133-134; construction at scripts/agent/services/session_restore.py:249 (fetched at :250); snapshot field `correlation_id` at scripts/agent/services/session_transition.py:63 and its `_capture()` assignment at :75; the agent_14 rows sit at :215/:246 (shifted from the plan's :214/:245 by predecessor index regeneration); the REQ-006 export-collision citations were corrected (cli_view.py has no write_file - the seam is scripts/agent/services/io_ports.py:18 and scripts/agent/commands/output_port.py:99/:229); 31/19/84 = 134 collected re-measured.

## Design decisions

- Snapshot invariant (Plan Design decision 1): a snapshot type's fields are the set its rollback restores; `correlation_id` violates it - snapshotting the id would invite restoring a stale id, while the recomputation via `refresh_session_correlation()` is the designed path (also used by the startup flow).
- Docstring stays: "Immutable copy of every field a transition commit changes." is byte-identical and, after the deletion, exactly true (Acceptance Criteria 4).

## Alternatives considered

- Keep `correlation_id` and add a rollback assertion (rejected - the recomputation is the design; the Issue's keep alternative found no keep-reason).

## Implementation

### Target file
`scripts/agent/services/session_transition.py`

### Procedure

1. In commit 1 (Plan phase 2): delete the field line :63 and the kwarg line :75; `_capture()`'s remaining arguments, `_rollback()` and its restore order, and the class docstring stay byte-identical (Constraint bullet 2).
2. Run `uv run pytest tests/agent/services/test_session_transition.py -q` with the siblings: 21 collected post-007 (19 at HEAD, re-measured), identical outcomes; the failure-restore tests at :229/:276 are the behavior lock for the untouched rollback order.

### Method

- Two lines deleted (field + assignment); zero other edits.

### Details

- AC-2 grep gate: `rg -n "correlation_id" scripts/agent/services/session_transition.py` reports no match (the `_refresh_correlation()` wrapper name contains 'correlation', not correlation_id, and stays).
- No test references `SessionTransitionSnapshot` directly (constructed only inside `_capture()`) - the transition-side deletion needs no test rewrite (Background).

## Compatibility considerations

- Internal dataclass; the load flow types `SessionRestoreResult` via `restore_session()` at type level only - field reads unaffected.

## Security considerations

- No I/O change.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `rg -n "correlation_id" scripts/agent/services/session_transition.py`: no match (AC-2).
- `git diff`: two deletions only; `_rollback()` byte-identical (Validation plan row 3).

## Completion criteria

- The snapshot describes exactly what `_capture()` captures and `_rollback()` restores - five fields after the predecessor chain (REQ-002; AC-2).

## Out of Scope

- the import line at :29 (sessrev006-owned), the stats-field reset (sessrev007-owned), and the sessrev012 import-block work that follows this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the correlation_id field and its _capture() assignment | Completed | — | 2026-12-17 | REQ-002; commit 1; Plan step 2 |
| 2 | Run the transition suite (21 post-007) with the siblings landed | Completed | — | 2026-12-17 | AC-2, AC-6 |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/done/20261214-111832_sessrev008_drop-unread-dto-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193953_sessrev008_drop-unread-dto-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-075313
- **Related target files**: `scripts/agent/services/session_transition.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD b5f1d5b63: the file is still 223 lines and both pins were exact - `correlation_id: str | None` at :63 and the `_capture()` assignment at :75; `_capture()` :67-76, `_rollback()` at :197-207 (the pinned `:197-208` window), its restore order history -> `undo_floor` -> identity -> the `dataclasses.fields(snapshot.stats)` loop at :204-205 -> `_refresh_correlation()` (:80-83, now importing from `agent.session_lifecycle` at :31 - the sessrev006 repoint of the pinned `:29` line). A repo-wide `rg correlation_id` outside this file hits only the unrelated `scripts/shared/events.py:15`, confirming the field was unread; no test constructs `SessionTransitionSnapshot` (constructed only inside `_capture()`).
- Executed in commit 324552af0: the two lines were deleted; `git diff` shows exactly two deletions, with the remaining `_capture()` arguments, `_rollback()` and the class docstring "Immutable copy of every field a transition commit changes." byte-identical - after the deletion the snapshot has five fields (session_id, generation, history, undo_floor, stats), each captured, committed and restored (REQ-002; AC-2/AC-4). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): models.py 453 -> 467 lines (class at :130, the docstring sentence :133-134 -> :135-136, field :138 -> :140, ExportResult :360-364 -> :373-379); session_restore.py 257 -> 256 (construction :247-254 -> :246-253, kwarg :249 -> :248, `fetched` :250 -> :249); session_transition.py 223 lines unchanged with the :63 and :75 pins exact, while the `refresh_session_correlation` import moved :29 -> :31 (the sessrev006 repoint) and `_rollback()` reads :197-207 (pinned :197-208); test_session_restore.py 781 -> 733 (sites :70 -> :72, :166-170 -> :168-172, :572-573 -> :574-575); test_agent_cmd_session.py 1729 -> 1827 (construction :390-392 -> :394-395); agent_14 rows :215/:246 -> :213/:245; cmd_session.py consumer prints :548-550 -> :534-536 and the export call :243 -> :227.
- Gates in the commit: `rg -n "correlation_id" scripts/agent/services/session_transition.py` reports no match while the `_refresh_correlation()` wrapper and its "correlation id" docstring stay (AC-2); `tests/agent/services/test_session_transition.py` ran at 21 collected (post-007, as the procedure predicted) with identical outcomes, its failure-restore tests leaving the untouched rollback order pinned. Full gates Pass at base b5f1d5b63ec46984e909bdc983ac6a8cce7eec62 (tests/agent 5787 = the sessrev007 closeout count, zero delta as the Plan predicted; lint-imports 10 kept / 0 broken; ruff/mypy/pre-commit/reference-drift green).
