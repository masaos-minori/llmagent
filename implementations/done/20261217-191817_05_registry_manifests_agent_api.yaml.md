## Goal
- Regenerate the manifest so the `artifact_ops.py` entry disappears (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the generated file only; never hand-edited. Run together with document 06 after document 04, and after any other Plan's module deletion that lands before it.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 02 and 03 first (repoint the tests to the facade; they pass against the current delegating facade), then 01 (inline the body), then 04 (delete the module once `rg "artifact_ops" scripts tests` shows no importer), then 05 and 06 (one regeneration: run `uv run python tools/generate_reference_table.py --manifests --type agent`, then `--check`); one commit.
- Step 3a re-run at HEAD: `artifact_ops.py` still holds the one function; `StateStore.record_artifact()` still delegates; the importers are the same two test files; the manifest and generated doc still list the module. Overlap judgments (Step 2): the flowrev002, 003, 004, 005, 008, 012, 018 and other Plans edit other regions of `state_store.py`, the two test files and the generated reference rows; compatible: locate by content, and regenerate the generated files last in the whole batch (a regeneration reflects whatever has landed). The flowrev002 Plan (attempt and lease merge) edits the same import block of `state_store.py`; either order works, the later edit rebases its import lines.


## Design decisions
- One regeneration produces both this file and the generated block of document 06.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
1. Run the generator for the agent manifests. 2. Run the check. 3. Review the diff: only the `artifact_ops.py` entry (and other landed deletions) differs.

### Method
- `uv run python tools/generate_reference_table.py --manifests --type agent`; then `uv run python tools/generate_reference_table.py --check`.
- If the generator re-renders the guarded doc block from the committed manifest, stage the regenerated manifest first (or run `--manifests` without `--type`) so the block re-renders in the same pass.

### Details
- The diff removes the four-line entry for `scripts/agent/workflow/artifact_ops.py` and nothing else attributable to this Plan.
- Executed at HEAD: the diff is a six-line deletion (the entry plus its continuation line), located at the former line 2376.
- Procedure refinement recorded at execution: `--manifests --type agent` writes the manifest but re-renders the guarded doc block from the committed manifest, so it reported drift for `agent_14_reference-api-subpackages-generated.md` until the regenerated manifest was staged; the doc block then needed a full `uv run python tools/generate_reference_table.py --manifests` run (no `--type`, which has no contract manifests for `agent_subpackages`). After that `--check` reports no drift.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The entry is gone and the check reports no drift (`REQ-005`).

## Out of Scope
- Hand edits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the agent manifests | Completed | 20261218-124605 | 20261218-124605 | Regenerated; diff is the six-line entry deletion only. Needed the manifest staged, then a full --manifests run to re-render the guarded doc block. |
| 2 | Run the reference check and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-124605 | 20261218-124605 | generate_reference_table.py --check reports no drift; full sequence run once for the batch. |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261214-135101_flowrev001_merge-artifact-ops-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202422_flowrev001_merge-artifact-ops-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191817
- **Related target files**: `registry/manifests/agent_api.yaml`
