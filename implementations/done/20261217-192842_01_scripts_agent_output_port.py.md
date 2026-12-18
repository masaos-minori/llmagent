## Goal
- Create the agent-root home of the output port by moving the old module's content unchanged (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: a new module holding the protocol and its concrete class, copied from the old module. Only the module header path line and the three wording mentions of the dead export protocol change (two comments and one class docstring). Every method, signature, docstring and printed format stays.

## Assumptions
- Owner decisions recorded on 2026-12-16 in the Plan and taken here: the port lives at the agent root next to the tag vocabulary; the single wide protocol is kept; no import-linter contract is added; no compatibility re-export. No other Plan must land first. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (create the new module), 02 to 11 (script importers), 12 to 16 (tests), 17 and 18 (delete the old modules, only after every importer is rewritten), 19 (docstring baseline), then 20, 21 and 22 last (regenerated files, shared with other Plans: regenerate after every other Plan has landed or re-run the generator at that point); one commit.
- Step 3a re-run at HEAD: the 14 importers (10 in scripts, 4 in tests) and the three wording mentions in the old module, the test-double docstring and the test docstring are as the Plan lists them; the session-title importer line is 17 (the Plan says 10, locate by content); the manifest rows moved by a few lines (generated, not hand-edited). Overlap judgments (Step 2): other flowrev Plans touch none of these modules; compatible. Owner-side constraint: printed strings stay byte-identical.


## Design decisions
- The single wide `runtime_checkable` protocol stays (owner decision). The module imports only the tag vocabulary.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/output_port.py` (new)

### Procedure
1. Copy the old module's content to the new path. 2. Change the header path line. 3. Reword the three mentions. 4. Run the port tests against the new path (the old module still exists at this point).

### Method
- File `scripts/agent/output_port.py` (new); the module imports `agent.output_tags`.
- Header line becomes the new path; the two section comments that name the export protocol say that the members are the export-side members, and the class docstring drops the name.
- Afterwards `rg "ExportOutputPort" scripts` has no match once document 18 has run.

### Details
- Output is byte-identical: only comments and docstrings change.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/test_output_port.py tests/test_cli_view.py tests/agent -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports` (10 contracts kept, 0 broken); `rg "agent\.commands\.output_port" scripts tests`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The new module exists with the same classes and behavior (`REQ-001`).

## Out of Scope
- Splitting the protocol; moving to `shared/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Copy the module and change the header and the three mentions | Completed | 20261218-201610 | 20261218-201610 | Confirmed. Four lines differ from the old module: the header path line, the two section comments and the class-docstring mention. Output is byte-identical, verified by diffing the new file against git HEAD of the old path. The generator reads the first docstring line of each class, which is unchanged, so no summary drift. |
| 2 | Run the port and view tests against the new path and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-201610 | 20261218-201610 | 61 tests green in tests/test_output_port.py and 42 in tests/test_cli_view.py against the new path while the old module still existed; isinstance(CliOutputPort(), OutputPort) still holds through the unchanged protocol. Full sequence run once for the run unit at batch end. |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261214-135120_flowrev020_move-port-below-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-211934_flowrev020_move-port-below-commands.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192842
- **Related target files**: `scripts/agent/output_port.py`
