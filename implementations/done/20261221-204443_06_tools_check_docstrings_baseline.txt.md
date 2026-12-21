## Goal
- Remove the stale `db/store_impl.py` entry from `tools/check_docstrings_baseline.txt` (REQ-004).

## Scope
**Release unit**: Code and inventory deletion

- In scope: the single baseline line `:100` (`db/store_impl.py` + tab + `empty description`); no other line.
- Plan: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, row 6.
- `docs/00_index.md` task-scope mapping: N/A, tool inventory file; no `docs/` file is edited by this procedure.

## Assumptions
- A baseline entry whose file no longer exists fails the checker (`tools/check_docstrings.py` reports stale baseline entries), so the removal lands in the same commit as the file deletion (Plan row 1, step 1, earlier in the same unit).

## Design decisions
- Delete the line; do not move the file to a new baseline state — the file is gone.

## Alternatives considered
- N/A: the keep route is the Plan's rejected route (UNK-01 resolved as delete).

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure
- Delete the line `:100`. Keep the tab-separated format of the surrounding lines unchanged.

### Method
- Inventory line removal only; no tool logic change.

### Details
- HEAD line `:100`: `db/store_impl.py\tempty description`.

## Compatibility considerations
- N/A: inventory data only.

## Security considerations
- N/A: no security-relevant change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py` — Pass, no stale entries (AC-004).
- `uv run python tools/run_validation_gates.py` — Pass.

## Completion criteria
- The baseline contains no entry for the deleted file and `check_docstrings.py` passes (AC-004).

## Out of Scope
- Any other baseline entry; the `scripts/`↔`TOOL_DESCRIPTIONS.md` drift rule is unaffected (this row changes no tool implementation).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-073735 | 20261222-073735 | Files: tools/check_docstrings_baseline.txt (line :100 deleted; surrounding tab-separated format unchanged) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-073735 | 20261222-073735 | check_docstrings Pass, no stale baseline entries; gates Pass; end-of-batch full suite Pass, diff-cover Pass |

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
- **Requirement ID**: `REQ-004` (inventories stop referencing the deleted files)
- **Source issue**: `issues/20261221-055132_dbrev004_store-impl-unused-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-204443
- **Related target files**: `tools/check_docstrings_baseline.txt`
