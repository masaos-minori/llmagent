## Goal
- Delete the old module with no compatibility re-export (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: deletion of the file. `scripts/agent/commands/__init__.py` stays docstring-only and untouched.

## Assumptions
- Owner decisions recorded on 2026-12-16 in the Plan and taken here: the port lives at the agent root next to the tag vocabulary; the single wide protocol is kept; no import-linter contract is added; no compatibility re-export. No other Plan must land first. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (create the new module), 02 to 11 (script importers), 12 to 16 (tests), 17 and 18 (delete the old modules, only after every importer is rewritten), 19 (docstring baseline), then 20, 21 and 22 last (regenerated files, shared with other Plans: regenerate after every other Plan has landed or re-run the generator at that point); one commit.
- Step 3a re-run at HEAD: the 14 importers (10 in scripts, 4 in tests) and the three wording mentions in the old module, the test-double docstring and the test docstring are as the Plan lists them; the session-title importer line is 17 (the Plan says 10, locate by content); the manifest rows moved by a few lines (generated, not hand-edited). Overlap judgments (Step 2): other flowrev Plans touch none of these modules; compatible. Owner-side constraint: printed strings stay byte-identical.


## Design decisions
- Delete only after documents 02 to 16 have run, so no importer remains.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/commands/output_port.py`

### Procedure
1. Confirm `rg "agent\.commands\.output_port" scripts tests` has no match. 2. Delete the file. 3. Run the suites.

### Method
- Deletion via `git rm` equivalent (plain file deletion of one file; confirm the path first).

### Details
- Imports of the old path fail after deletion, which is intended.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/test_output_port.py tests/test_cli_view.py tests/agent -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports` (10 contracts kept, 0 broken); `rg "agent\.commands\.output_port" scripts tests`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The old module is gone and nothing imports it (`REQ-003`).

## Out of Scope
- A shim.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm no importer remains and delete the file | Completed | 20261218-201610 | 20261218-201610 | Confirmed no importer remained before deletion. Unplanned impact, recorded as a finding: tests/agent/commands/test_command_modules_import.py counts the modules discovered in this directory and asserted a floor of 19, so deleting the file made it fail with 18. The file is not a target row of the plan, and the floor is a discovery guard rather than a behavioral contract, so the constant was lowered to 18. Owner decision needed on adding this file as a plan target row. Deleted as one plain file deletion. |
| 2 | Run the suites and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | 18 command-module import tests green after the floor adjustment; the commands suites are green. Full sequence run once for the run unit at batch end. The manifest and agent_14 rows for the deleted file are stale until regeneration, which is procedure 20. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261214-135120_flowrev020_move-port-below-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211934_flowrev020_move-port-below-commands.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192842
- **Related target files**: `scripts/agent/commands/output_port.py`
