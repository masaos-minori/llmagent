## Goal
- Delete the unused export protocol module (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: deletion of the file. Its only references are comments, two docstrings and a manifest row, handled by other documents of this Plan.

## Assumptions
- Owner decisions recorded on 2026-12-16 in the Plan and taken here: the port lives at the agent root next to the tag vocabulary; the single wide protocol is kept; no import-linter contract is added; no compatibility re-export. No other Plan must land first. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (create the new module), 02 to 11 (script importers), 12 to 16 (tests), 17 and 18 (delete the old modules, only after every importer is rewritten), 19 (docstring baseline), then 20, 21 and 22 last (regenerated files, shared with other Plans: regenerate after every other Plan has landed or re-run the generator at that point); one commit.
- Step 3a re-run at HEAD: the 14 importers (10 in scripts, 4 in tests) and the three wording mentions in the old module, the test-double docstring and the test docstring are as the Plan lists them; the session-title importer line is 17 (the Plan says 10, locate by content); the manifest rows moved by a few lines (generated, not hand-edited). Overlap judgments (Step 2): other flowrev Plans touch none of these modules; compatible. Owner-side constraint: printed strings stay byte-identical.


## Design decisions
- The protocol has no production consumer.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/services/io_ports.py`

### Procedure
1. Confirm `rg "ExportOutputPort" scripts tests` shows only the wording mentions handled earlier. 2. Delete the file. 3. Run the suites.

### Method
- Plain deletion of one file after confirming its path.

### Details
- The generated manifest row disappears at regeneration (document 20).

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/test_output_port.py tests/test_cli_view.py tests/agent -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports` (10 contracts kept, 0 broken); `rg "agent\.commands\.output_port" scripts tests`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The module is gone and `rg "ExportOutputPort" scripts tests` has no match (`REQ-004`).

## Out of Scope
- Other protocols.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm no consumer remains and delete the file | Completed | 20261218-201610 | 20261218-201610 | Confirmed: after documents 01 and 12 to 16 the only ExportOutputPort mentions left were the wording edits already recorded in procedure 01, plus the generator rows handled by documents 20 to 22. Deleted as one plain file deletion after confirming the path. |
| 2 | Run the suites and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | The services suites are green with no consumer of the deleted protocol; rg ExportOutputPort over scripts, tests, docs and registry has no match after regeneration. Full sequence run once for the run unit at batch end. |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261214-135120_flowrev020_move-port-below-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211934_flowrev020_move-port-below-commands.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192842
- **Related target files**: `scripts/agent/services/io_ports.py`
