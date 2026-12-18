## Goal
- Repoint the two artifact tests from the private ops function to `StateStore.record_artifact()` (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `artifact_ops` import, a local `store` fixture, and the two artifact tests. Every other test stays; `test_begin_stage_if_new_idempotent` (cited by an ADR index) must keep its name.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 02 and 03 first (repoint the tests to the facade; they pass against the current delegating facade), then 01 (inline the body), then 04 (delete the module once `rg "artifact_ops" scripts tests` shows no importer), then 05 and 06 (one regeneration: run `uv run python tools/generate_reference_table.py --manifests --type agent`, then `--check`); one commit.
- Step 3a re-run at HEAD: `artifact_ops.py` still holds the one function; `StateStore.record_artifact()` still delegates; the importers are the same two test files; the manifest and generated doc still list the module. Overlap judgments (Step 2): the flowrev002, 003, 004, 005, 008, 012, 018 and other Plans edit other regions of `state_store.py`, the two test files and the generated reference rows; compatible: locate by content, and regenerate the generated files last in the whole batch (a regeneration reflects whatever has landed). The flowrev002 Plan (attempt and lease merge) edits the same import block of `state_store.py`; either order works, the later edit rebases its import lines.
- The file has only a raw in-memory `SQLiteHelper` fixture (`db`), so the facade needs its own fixture here; mirror the `DbConfig` plus `create_workflow_schema` pattern of `test_workflow_state_store.py`.

## Design decisions
- Keep the asserted stored values identical (`workflow_id` and `attempt_number`, and the NULL defaults).

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/agent/workflow/test_workflow_stage_persistence.py`

### Procedure
1. Add the `store` fixture. 2. Rewrite the two tests to `store.record_artifact(...)` and read rows through `store._db`. 3. Remove the import. 4. Run the file.

### Method
- Fixture: build a `DbConfig` with the three tmp paths, call `create_workflow_schema(db_config=cfg)` and yield `StateStore(db_config=cfg)`, closing it on teardown (copy the shape of the fixture in `test_workflow_state_store.py`).
- Tasks for the foreign keys are inserted through `store._db` with the file's existing `_insert_task` helper (adapt its first argument).

### Details
- `rg -n "artifact_ops" tests/agent/workflow/test_workflow_stage_persistence.py` returns nothing.
- Executed at HEAD. The `store` fixture was added with the shape described in the Plan; the `db` fixture is kept because the other tests in the file still use it with `finish_attempt` and `begin_stage_if_new`, so both fixtures coexist.
- `_insert_task` keeps its `SQLiteHelper` parameter and is called with `store._db`; the two artifact tests read the row through `store._db`.
- 7 tests pass. `check_mock_patch_targets.py` reports no findings for the repointed imports.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow/test_workflow_stage_persistence.py -q`; `uv run ruff check tests/agent/workflow`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Both tests pass against the facade with unchanged assertions and the ADR-cited test is untouched (`REQ-002`).

## Out of Scope
- Other tests of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the fixture and rewrite the two artifact tests | Completed | 20261218-124605 | 20261218-124605 | store fixture added; the two artifact tests call the facade. db fixture kept for the other tests. |
| 2 | Run the file and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-124605 | 20261218-124605 | 7 passed; no artifact_ops import; check_mock_patch_targets.py reports no findings. Full sequence run once for the batch. |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261214-135101_flowrev001_merge-artifact-ops-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202422_flowrev001_merge-artifact-ops-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191817
- **Related target files**: `tests/agent/workflow/test_workflow_stage_persistence.py`
