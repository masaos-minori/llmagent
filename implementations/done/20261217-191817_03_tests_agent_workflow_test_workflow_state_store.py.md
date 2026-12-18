## Goal
- Repoint the artifact tests to the facade and fold the facade-versus-ops test into `test_record_artifact` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `artifact_ops` import, `test_record_artifact`, `test_store_facade_record_artifact_delegates` (deleted after folding) and `test_get_artifact_uris`.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 02 and 03 first (repoint the tests to the facade; they pass against the current delegating facade), then 01 (inline the body), then 04 (delete the module once `rg "artifact_ops" scripts tests` shows no importer), then 05 and 06 (one regeneration: run `uv run python tools/generate_reference_table.py --manifests --type agent`, then `--check`); one commit.
- Step 3a re-run at HEAD: `artifact_ops.py` still holds the one function; `StateStore.record_artifact()` still delegates; the importers are the same two test files; the manifest and generated doc still list the module. Overlap judgments (Step 2): the flowrev002, 003, 004, 005, 008, 012, 018 and other Plans edit other regions of `state_store.py`, the two test files and the generated reference rows; compatible: locate by content, and regenerate the generated files last in the whole batch (a regeneration reflects whatever has landed). The flowrev002 Plan (attempt and lease merge) edits the same import block of `state_store.py`; either order works, the later edit rebases its import lines.
- The deleted test's premise (comparison with the ops function) disappears; its assertions on the `ArtifactRef` type, the stored row and `get_artifact_uris` visibility move into `test_record_artifact`.

## Design decisions
- `test_get_artifact_uris` keeps its `characterization` marker and expected sorted URIs.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/agent/workflow/test_workflow_state_store.py`

### Procedure
1. Remove the import. 2. Call `store.record_artifact(task.task_id, "execute", uri)` in the three places. 3. Fold and delete the delegation test. 4. Run the file.

### Method
- `test_record_artifact`: call the facade and also assert `isinstance(ref, ArtifactRef)`, the row (`SELECT` on `artifacts`) and `store.get_artifact_uris(task.session_id)` contains the uri.
- `test_get_artifact_uris`: seed both rows through `store.record_artifact(...)`.

### Details
- `rg -n "artifact_ops|record_artifact\(store\._db" tests/agent/workflow/test_workflow_state_store.py` returns nothing.
- Executed at HEAD, located by content: the file had no `store._db` call sites left; the three facade calls are `test_record_artifact` and the two seeds in `test_get_artifact_uris`.
- `test_store_facade_record_artifact_delegates` is deleted; its assertions (`isinstance(ref, ArtifactRef)`, the stored row read with a `SELECT` on `artifacts`, and `get_artifact_uris` visibility) are now in `test_record_artifact`, which keeps its name and the `characterization` marker on `test_get_artifact_uris`.
- The file still uses `create_task` from `task_ops` and the shared `store` fixture; nothing else changed. 58 tests in the file pass.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow/test_workflow_state_store.py -q`; `uv run ruff check tests/agent/workflow`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The three tests call the facade; no ops import remains (`REQ-003`).

## Out of Scope
- Other test classes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the tests and fold the delegation test | Completed | 20261218-124605 | 20261218-124605 | Import removed; three facade call sites; delegation test folded into test_record_artifact and deleted. |
| 2 | Run the file and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-124605 | 20261218-124605 | 58 passed; rg shows no ops import and no record_artifact(store._db call. Full sequence run once for the batch. |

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
- **Source issue**: issues/20261214-135101_flowrev001_merge-artifact-ops-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202422_flowrev001_merge-artifact-ops-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191817
- **Related target files**: `tests/agent/workflow/test_workflow_state_store.py`
