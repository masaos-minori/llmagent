## Goal
- Re-render the generated block so the `artifact_ops.py` row disappears (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the generated block only, produced by the same regeneration as document 05. No prose edit.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 02 and 03 first (repoint the tests to the facade; they pass against the current delegating facade), then 01 (inline the body), then 04 (delete the module once `rg "artifact_ops" scripts tests` shows no importer), then 05 and 06 (one regeneration: run `uv run python tools/generate_reference_table.py --manifests --type agent`, then `--check`); one commit.
- Step 3a re-run at HEAD: `artifact_ops.py` still holds the one function; `StateStore.record_artifact()` still delegates; the importers are the same two test files; the manifest and generated doc still list the module. Overlap judgments (Step 2): the flowrev002, 003, 004, 005, 008, 012, 018 and other Plans edit other regions of `state_store.py`, the two test files and the generated reference rows; compatible: locate by content, and regenerate the generated files last in the whole batch (a regeneration reflects whatever has landed). The flowrev002 Plan (attempt and lease merge) edits the same import block of `state_store.py`; either order works, the later edit rebases its import lines.


## Design decisions
- Generated file; validated by `--check`.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Procedure
1. Use the regeneration of document 05. 2. Run the check and the docs gates.

### Method
- After `generate_reference_table.py` the row for `scripts/agent/workflow/artifact_ops.py` is gone.

### Details
- No narrative doc mentions `artifact_ops` (`rg` over `docs`).
- Executed at HEAD as part of the same regeneration as document 05: the row was at line 268 before the regeneration and is gone after it; the file is the only docs change in this batch, which is allowed because it is the guarded generated block, not prose.
- `check_docs_quality.py` passes and `generate_reference_table.py --check` reports no drift.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/generate_reference_table.py --check`; `uv run python tools/check_docs_quality.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The row is gone and the check reports no drift (`REQ-006`).

## Out of Scope
- Prose.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the regenerated block drops the row | Completed | 20261218-124605 | 20261218-124605 | Row at line 268 removed by the same regeneration; generated block only, no prose edit. |
| 2 | Run the docs checks and the validation sequence (`rules/tool-gates.md`) | Completed | 20261218-124605 | 20261218-124605 | check_docs_quality.py and generate_reference_table.py --check pass; full sequence run once for the batch. |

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
- **Source issue**: issues/20261214-135101_flowrev001_merge-artifact-ops-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202422_flowrev001_merge-artifact-ops-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191817
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
