## Goal

- Delete the `n_messages=len(messages)` construction argument at scripts/agent/services/session_restore.py:249 - the sole construction site of the removed DTO field; the `fetched=len(messages)` line at :250 stays (REQ-001, no rename).

## Scope

**Release unit**: field deletions with their construction and test sites

## Assumptions

- Verified at HEAD 146f02001 (257 lines): the single `SessionRestoreResult(` construction spans :247-254 with `n_messages=len(messages)` at :249 and `fetched=len(messages)` at :250 - identical expressions, which is the proof the field duplicates by definition; the result is carried into `RestoredSessionState` at :255-257 (type-level only).
- Sequencing: the sessrev009 procedure (pass 20261215-181516 family) owns lazy-import rows in this file; this Plan edits only the construction arg - disjoint rows (Plan Assumptions step 8b).
- Commit order is the Plan's Release units: commit 1 (phases 1-2) deletes both fields with their construction sites and all five test sites as one atomic unit - a deleted dataclass field with a surviving construction kwarg is a TypeError at test time; commit 2 (phases 3-4) is the docs prose edit plus the regeneration check, closed by the gates.
- Verified at HEAD 146f02001 during revalidation: `SessionRestoreResult` field at scripts/agent/services/models.py:138 with the docstring sentence at :133-134; construction at scripts/agent/services/session_restore.py:249 (fetched at :250); snapshot field `correlation_id` at scripts/agent/services/session_transition.py:63 and its `_capture()` assignment at :75; the agent_14 rows sit at :215/:246 (shifted from the plan's :214/:245 by predecessor index regeneration); the REQ-006 export-collision citations were corrected (cli_view.py has no write_file - the seam is scripts/agent/services/io_ports.py:18 and scripts/agent/commands/output_port.py:99/:229); 31/19/84 = 134 collected re-measured.

## Design decisions

- Same-commit atomicity (Release unit 1): the field deletion here and in the dataclass cannot be split - one side alone raises TypeError/missing-field at import time.

## Alternatives considered

- Keep the kwarg reading from `fetched` (`n_messages=fetched`) (rejected - preserves the duplicate the Plan deletes).

## Implementation

### Target file
`scripts/agent/services/session_restore.py`

### Procedure

1. In commit 1 (Plan phase 2): delete the single line :249; leave the log line :246, the remaining kwargs, and the `RestoredSessionState` return untouched.
2. Run `uv run pytest tests/agent/test_session_restore.py -q` with the siblings: 31 collected, identical outcomes (Behavior suites row).

### Method

- One kwarg line deleted.

### Details

- The :246 log line already prints `len(messages)` directly - operator-visible output unchanged (Operational dependency inspection).

## Compatibility considerations

- DTO construction only; the restore path's behavior is byte-identical.

## Security considerations

- No I/O change.

## Rollback considerations

- Commit 1 reverts as one unit.

## Validation plan

- `rg -n "n_messages" scripts/agent/services/session_restore.py`: no match (AC-1).
- `uv run mypy scripts/agent` green (no surviving read of the deleted field).

## Completion criteria

- The construction site no longer feeds the deleted duplicate name (REQ-001; AC-1).

## Out of Scope

- the dataclass field (sibling procedure 01) and the test sites (sibling procedures 04-05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the n_messages kwarg line at :249 | Completed | — | 2026-12-17 | REQ-001; commit 1; Plan step 2 |
| 2 | Run the restore suite at 31 collected with the siblings landed | Completed | — | 2026-12-17 | AC-3 |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/done/20261214-111832_sessrev008_drop-unread-dto-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193953_sessrev008_drop-unread-dto-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-075313
- **Related target files**: `scripts/agent/services/session_restore.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD b5f1d5b63: the file is 256 lines (census 257) - the single `SessionRestoreResult(` construction spans :246-253 with `n_messages=len(messages)` at :248 and the identical `fetched=len(messages)` at :249, so the duplicate-by-definition proof held exactly as recorded; `RestoredSessionState` carries the result at :254-256, and the sessrev009-owned lazy-import rows are absent from this Plan's hunk (step 8b disjointness held).
- Executed in commit 324552af0: the one kwarg line was deleted; the :246 log line (`"Session %s loaded: %s messages"`, printing `len(messages)` directly - operator-visible output unchanged), the remaining kwargs and the return are byte-identical (REQ-001, no rename). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): models.py 453 -> 467 lines (class at :130, the docstring sentence :133-134 -> :135-136, field :138 -> :140, ExportResult :360-364 -> :373-379); session_restore.py 257 -> 256 (construction :247-254 -> :246-253, kwarg :249 -> :248, `fetched` :250 -> :249); session_transition.py 223 lines unchanged with the :63 and :75 pins exact, while the `refresh_session_correlation` import moved :29 -> :31 (the sessrev006 repoint) and `_rollback()` reads :197-207 (pinned :197-208); test_session_restore.py 781 -> 733 (sites :70 -> :72, :166-170 -> :168-172, :572-573 -> :574-575); test_agent_cmd_session.py 1729 -> 1827 (construction :390-392 -> :394-395); agent_14 rows :215/:246 -> :213/:245; cmd_session.py consumer prints :548-550 -> :534-536 and the export call :243 -> :227.
- Gates in the commit: `rg -n "n_messages" scripts/agent/services/session_restore.py` reports no match (AC-1); `uv run mypy scripts/agent` green, which is the static proof no read of the deleted field survived anywhere in `scripts/agent`; `tests/agent/test_session_restore.py` ran with the siblings at 31 collected, identical outcome. Full gates Pass at base b5f1d5b63ec46984e909bdc983ac6a8cce7eec62 (tests/agent 5787 = the sessrev007 closeout count, zero delta as the Plan predicted; lint-imports 10 kept / 0 broken; ruff/mypy/pre-commit/reference-drift green).
