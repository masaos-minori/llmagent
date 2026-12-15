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
| 1 | Delete the n_messages field line and the mirrors-fetched docstring sentence | Pending | — | — | REQ-001; commit 1; Plan step 2 |
| 2 | Run ruff/mypy with the sibling edits landed | Pending | — | — | AC-1, AC-5 |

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
