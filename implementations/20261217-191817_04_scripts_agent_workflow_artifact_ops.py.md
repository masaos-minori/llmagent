## Goal
- Delete the one-function module (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the file only. Run after documents 01, 02 and 03 so no importer remains.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 02 and 03 first (repoint the tests to the facade; they pass against the current delegating facade), then 01 (inline the body), then 04 (delete the module once `rg "artifact_ops" scripts tests` shows no importer), then 05 and 06 (one regeneration: run `uv run python tools/generate_reference_table.py --manifests --type agent`, then `--check`); one commit.
- Step 3a re-run at HEAD: `artifact_ops.py` still holds the one function; `StateStore.record_artifact()` still delegates; the importers are the same two test files; the manifest and generated doc still list the module. Overlap judgments (Step 2): the flowrev002, 003, 004, 005, 008, 012, 018 and other Plans edit other regions of `state_store.py`, the two test files and the generated reference rows; compatible: locate by content, and regenerate the generated files last in the whole batch (a regeneration reflects whatever has landed). The flowrev002 Plan (attempt and lease merge) edits the same import block of `state_store.py`; either order works, the later edit rebases its import lines.


## Design decisions
- Delete outright; the function now lives in the facade.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/artifact_ops.py`

### Procedure
1. Confirm no importer remains. 2. `git rm` the file. 3. Run the suites.

### Method
- `rg -n "artifact_ops" scripts tests` shows only this file before deleting and nothing afterwards.

### Details
- `rg "artifact_ops" scripts tests docs registry` returns only the generated reference rows until documents 05 and 06 are regenerated.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit (the module is restored by the revert).

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run ruff check`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The module is deleted and nothing imports it (`REQ-004`).

## Out of Scope
- The generated rows (documents 05 and 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm no importer remains and delete the module | Pending | — | — | |
| 2 | Run the suites and the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Source issue**: issues/20261214-135101_flowrev001_merge-artifact-ops-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202422_flowrev001_merge-artifact-ops-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191817
- **Related target files**: `scripts/agent/workflow/artifact_ops.py`
