## Goal

- Delete the write-only `SessionRestoreResult.n_messages` field (scripts/agent/services/models.py:138) and the docstring sentence "``n_messages`` mirrors ``fetched``." (:133-134); the field is a second name for `fetched` built by an identical expression and no production code reads it (REQ-001).

## Scope

**Release unit**: field deletions with their construction and test sites

## Assumptions

- Verified at HEAD 146f02001 (453 lines): `SessionRestoreResult` is the dataclass at :128-142; the docstring sentence spans :133-134; `n_messages: int` sits at :138 with defaults on the four surviving counts (:139-142); `ExportResult.n_messages` is at :362 - the live export-API collision REQ-006 protects.
- Production census (re-verified at HEAD): the only construction is scripts/agent/services/session_restore.py:247-254; the only production consumer, scripts/agent/commands/cmd_session.py::_load_session, prints just `session_id`/`fetched`/`synthesized`/`dropped`/`restored` (:548-550); `rg n_messages scripts/` outside the DTO hits only the export API (io_ports.py:18, output_port.py:99/:229/:233, export_formatter.py:72/:81, cmd_session.py:243) and scripts/agent/session.py:140-142 - all Out-of-Scope.
- Commit order is the Plan's Release units: commit 1 (phases 1-2) deletes both fields with their construction sites and all five test sites as one atomic unit - a deleted dataclass field with a surviving construction kwarg is a TypeError at test time; commit 2 (phases 3-4) is the docs prose edit plus the regeneration check, closed by the gates.
- Verified at HEAD 146f02001 during revalidation: `SessionRestoreResult` field at scripts/agent/services/models.py:138 with the docstring sentence at :133-134; construction at scripts/agent/services/session_restore.py:249 (fetched at :250); snapshot field `correlation_id` at scripts/agent/services/session_transition.py:63 and its `_capture()` assignment at :75; the agent_14 rows sit at :215/:246 (shifted from the plan's :214/:245 by predecessor index regeneration); the REQ-006 export-collision citations were corrected (cli_view.py has no write_file - the seam is scripts/agent/services/io_ports.py:18 and scripts/agent/commands/output_port.py:99/:229); 31/19/84 = 134 collected re-measured.

## Design decisions

- Delete, not keep-and-document (Plan Design decision 1): no keep-reason exists - the duplicate name is maintained only by test equality assertions; keeping it while sessrev007 forces count maintenance discipline would double the maintenance for zero readers.
- No rename (Issue instruction): `fetched` is the printed production name; the field is deleted, not repurposed.

## Alternatives considered

- Keep `n_messages` as the public name and drop `fetched` (rejected - renaming is explicitly forbidden; `fetched` is what `_load_session` prints).

## Implementation

### Target file
`scripts/agent/services/models.py`

### Procedure

1. In commit 1 (Plan phase 2): delete line :138 and splice the sentence out of the docstring so the remaining sentences (`fetched`/`synthesized`/`dropped`/`restored`) stay verbatim; touch nothing else in the file - `ExportResult` (:360-364) and every other class stay byte-identical (REQ-006).
2. Run `uv run ruff check scripts/agent` and `uv run mypy scripts/agent` with the sibling construction/test edits landed in the same commit; any surviving read of the deleted field fails mypy (Testing Expectations bullet 2).

### Method

- One field line deleted, one docstring sentence spliced; zero other edits.

### Details

- AC-1 grep gate: `rg -n "n_messages" scripts/agent/services/` after the change hits only the export API (`ExportResult` at :362, export_formatter.py:72/:81) - no DTO field, no construction arg.
- Docstring baseline: sentence removal adds no entries to the docstring test suite (tests/agent/test_docstrings.py) (Predictable fallout check).

## Compatibility considerations

- Internal DTO only: both dataclasses are in-repo with no external importers (rg census); no persisted format changes (Persisted schema check: N/A).

## Security considerations

- DTO shape change only; no I/O.

## Rollback considerations

- Commit 1 reverts as one unit (with the sibling construction/test edits).

## Validation plan

- `rg -n "n_messages" scripts/agent/services/`: export-API hits only (AC-1).
- `git diff -- scripts/agent/services/models.py` limited to the `SessionRestoreResult` field/docstring; `ExportResult` untouched (AC-5).

## Completion criteria

- The restore DTO has one name per count and its docstring describes only the counts it carries (REQ-001; AC-1).

## Out of Scope

- the construction arg (sibling procedure 02), the snapshot field (sibling procedure 03), the test sites (sibling procedures 04-05), and the export API (REQ-006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the n_messages field line and the mirrors-fetched docstring sentence | Completed | — | 2026-12-17 | REQ-001; commit 1; Plan step 2 |
| 2 | Run ruff/mypy with the sibling edits landed | Completed | — | 2026-12-17 | AC-1, AC-5 |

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
- **Requirement ID**: REQ-001, REQ-006
- **Source issue**: issues/done/20261214-111832_sessrev008_drop-unread-dto-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-193953_sessrev008_drop-unread-dto-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-075313
- **Related target files**: `scripts/agent/services/models.py`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD b5f1d5b63 (predecessors confirmed landed: `plans/done/20261215-190403_sessrev004_...` and `plans/done/20261215-191808_sessrev006_...` in `plans/done/`, the sessrev007 procedures closed in commit b5f1d5b63): the file is 467 lines, not the census'd 453 - `SessionRestoreResult` sits at :130 with the docstring sentence spanning :135-136 and `n_messages: int` at :140, and `ExportResult` moved to :373-379 (`n_messages` at :374); every pinned shape held, only the line numbers shifted. `rg -n n_messages scripts/` confirmed the production census - outside the DTO only the export API (`io_ports.py:18`, `output_port.py:99`/`:229`/`:233`, `export_formatter.py:72`/`:81`, `cmd_session.py:227` - the pinned `:243` citation shifted) and `session.py:120-122`.
- Executed in commit 324552af0: the field line and the "``n_messages`` mirrors ``fetched``." sentence were deleted; the remaining sentences (`fetched`/`synthesized`/`dropped`/`restored`) are verbatim in the diff and every other class in the file is byte-identical - `git diff` shows exactly the docstring splice and one field line (REQ-001, REQ-006). Execution-time drift vs the doc baselines (predecessor line shifts, all anchors content-held): models.py 453 -> 467 lines (class at :130, the docstring sentence :133-134 -> :135-136, field :138 -> :140, ExportResult :360-364 -> :373-379); session_restore.py 257 -> 256 (construction :247-254 -> :246-253, kwarg :249 -> :248, `fetched` :250 -> :249); session_transition.py 223 lines unchanged with the :63 and :75 pins exact, while the `refresh_session_correlation` import moved :29 -> :31 (the sessrev006 repoint) and `_rollback()` reads :197-207 (pinned :197-208); test_session_restore.py 781 -> 733 (sites :70 -> :72, :166-170 -> :168-172, :572-573 -> :574-575); test_agent_cmd_session.py 1729 -> 1827 (construction :390-392 -> :394-395); agent_14 rows :215/:246 -> :213/:245; cmd_session.py consumer prints :548-550 -> :534-536 and the export call :243 -> :227.
- Gates in the commit: `rg -n "n_messages" scripts/agent/services/` reports only the export API (`models.py:374` in `ExportResult`, `io_ports.py:18`, `export_formatter.py:72`/`:81`) - no DTO field and no construction arg (AC-1); `git diff -- .../models.py` shows no `ExportResult` change and the export-seam files are absent from the diff entirely (AC-5); `ruff`/`mypy scripts/agent` green, and `tests/agent/test_docstrings.py` stayed green with the sentence removed. Full gates Pass at base b5f1d5b63ec46984e909bdc983ac6a8cce7eec62 (tests/agent 5787 = the sessrev007 closeout count, zero delta as the Plan predicted; lint-imports 10 kept / 0 broken; ruff/mypy/pre-commit/reference-drift green).
