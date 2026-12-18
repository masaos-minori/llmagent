## Goal
- Rewrite the output-port import to the new agent-root module (`REQ-002`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one import statement (the deploy-time validator's stderr and stdout port; keep the imports sorted). Nothing else changes.

## Assumptions
- Owner decisions recorded on 2026-12-16 in the Plan and taken here: the port lives at the agent root next to the tag vocabulary; the single wide protocol is kept; no import-linter contract is added; no compatibility re-export. No other Plan must land first. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (create the new module), 02 to 11 (script importers), 12 to 16 (tests), 17 and 18 (delete the old modules, only after every importer is rewritten), 19 (docstring baseline), then 20, 21 and 22 last (regenerated files, shared with other Plans: regenerate after every other Plan has landed or re-run the generator at that point); one commit.
- Step 3a re-run at HEAD: the 14 importers (10 in scripts, 4 in tests) and the three wording mentions in the old module, the test-double docstring and the test docstring are as the Plan lists them; the session-title importer line is 17 (the Plan says 10, locate by content); the manifest rows moved by a few lines (generated, not hand-edited). Overlap judgments (Step 2): other flowrev Plans touch none of these modules; compatible. Owner-side constraint: printed strings stay byte-identical.


## Design decisions
- Pure import rewrite; no re-export is kept.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/validate.py`

### Procedure
1. Change the import module path to `agent.output_port`. 2. Keep the import block sorted. 3. Run the module's tests.

### Method
- the import statement uses module path `agent.output_port` with the same imported names, in place of the old module path.
- For the validator: `python -m agent.workflow.validate <path>` keeps exit 0 with the `OK:` line on a valid definition and exit 1 with the `[fatal] Invalid workflow definition ...` stderr line on a load error; run both as evidence.

### Details
- No behavior change; the old module is deleted later in this Plan, so this must land before document 17.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/test_output_port.py tests/test_cli_view.py tests/agent -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports` (10 contracts kept, 0 broken); `rg "agent\.commands\.output_port" scripts tests`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The file no longer imports from the command layer for output (`REQ-002`).

## Out of Scope
- Any other change in the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the import | Completed | 20261218-201610 | 20261218-201610 | Confirmed, the import block stayed sorted, no re-sort needed. |
| 2 | Run the module's tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | 63 tests green in tests/agent/workflow/test_workflow_loader.py. Deploy-path proof: the valid definition exits 0 with the OK line, a scratch invalid JSON exits 1 with the [fatal] Invalid workflow definition stderr line. Full sequence run once for the run unit at batch end. |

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
- **Requirement ID**: `REQ-002`, `REQ-007`
- **Source issue**: issues/20261214-135120_flowrev020_move-port-below-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211934_flowrev020_move-port-below-commands.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192842
- **Related target files**: `scripts/agent/workflow/validate.py`
