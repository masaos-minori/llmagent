## Goal
- Update the docstring baseline for the moved and the deleted modules (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: two rows. The old output-port row becomes the new path in sorted position (before the tag-vocabulary row), and the deleted protocol module's row is removed.

## Assumptions
- Owner decisions recorded on 2026-12-16 in the Plan and taken here: the port lives at the agent root next to the tag vocabulary; the single wide protocol is kept; no import-linter contract is added; no compatibility re-export. No other Plan must land first. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (create the new module), 02 to 11 (script importers), 12 to 16 (tests), 17 and 18 (delete the old modules, only after every importer is rewritten), 19 (docstring baseline), then 20, 21 and 22 last (regenerated files, shared with other Plans: regenerate after every other Plan has landed or re-run the generator at that point); one commit.
- Step 3a re-run at HEAD: the 14 importers (10 in scripts, 4 in tests) and the three wording mentions in the old module, the test-double docstring and the test docstring are as the Plan lists them; the session-title importer line is 17 (the Plan says 10, locate by content); the manifest rows moved by a few lines (generated, not hand-edited). Overlap judgments (Step 2): other flowrev Plans touch none of these modules; compatible. Owner-side constraint: printed strings stay byte-identical.


## Design decisions
- A stale baseline row fails the docstring checker; the violation (`missing separator`) is unchanged for the moved file.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure
1. Rename the first row. 2. Remove the second row. 3. Run the docstring checker.

### Method
- Tab-separated rows; keep the file sorted.

### Details
- If the new file's header satisfies the checker the row is removed instead; follow the checker output.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/check_docstrings.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The checker passes with no stale row (`REQ-006`).

## Out of Scope
- Other rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename and remove the two rows | Completed | 20261218-201610 | 20261218-201610 | Confirmed. Row 18 was renamed to agent/output_port.py rather than removed, because the checker follows the header path and the new header still lacks the em-dash separator, so the violation is still present; row 59 was removed with the deleted file. The replacement row sorts before agent/services, so the file order changed, as the procedure requires the file to stay sorted. Rows 18 and 59 in the plan are lines 18 and 59 of the file, matching. |
| 2 | Run the docstring checker and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | check_docstrings.py reports no new violations, 239 grandfathered, down from 240. Full sequence run once for the run unit at batch end. |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261214-135120_flowrev020_move-port-below-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211934_flowrev020_move-port-below-commands.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192842
- **Related target files**: `tools/check_docstrings_baseline.txt`
