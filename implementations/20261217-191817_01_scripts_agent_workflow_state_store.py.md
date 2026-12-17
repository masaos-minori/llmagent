## Goal
- Make `StateStore.record_artifact()` perform the `artifacts` INSERT itself and drop the `artifact_ops` import (`REQ-001`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the body and docstring of `record_artifact()`, `import uuid` and the `artifact_ops` name in the `from agent.workflow import (...)` block. The signature, the stored columns, the self-commit and the `ArtifactRef` fields stay.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 02 and 03 first (repoint the tests to the facade; they pass against the current delegating facade), then 01 (inline the body), then 04 (delete the module once `rg "artifact_ops" scripts tests` shows no importer), then 05 and 06 (one regeneration: run `uv run python tools/generate_reference_table.py --manifests --type agent`, then `--check`); one commit.
- Step 3a re-run at HEAD: `artifact_ops.py` still holds the one function; `StateStore.record_artifact()` still delegates; the importers are the same two test files; the manifest and generated doc still list the module. Overlap judgments (Step 2): the flowrev002, 003, 004, 005, 008, 012, 018 and other Plans edit other regions of `state_store.py`, the two test files and the generated reference rows; compatible: locate by content, and regenerate the generated files last in the whole batch (a regeneration reflects whatever has landed). The flowrev002 Plan (attempt and lease merge) edits the same import block of `state_store.py`; either order works, the later edit rebases its import lines.


## Design decisions
- Use the store's own `self._db`; keep `now_iso` (already imported as `_now`) for `created_at` so every produced value is unchanged.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/state_store.py`

### Procedure
1. Add `import uuid`. 2. Replace the delegation by the inlined body. 3. Remove `artifact_ops` from the import block. 4. Run the workflow tests.

### Method
- Body: `artifact_id = str(uuid.uuid4())`; `now = _now()`; `self._db.execute(` the INSERT into `artifacts` with the seven columns `artifact_id, task_id, stage_id, uri, created_at, workflow_id, attempt_number` and the same parameter order; `self._db.commit()`; return `ArtifactRef(artifact_id=..., task_id=..., stage_id=..., uri=..., created_at=now)`.
- Docstring: the store inserts the artifact reference on its own connection and commits.

### Details
- `rg -n "artifact_ops" scripts/agent/workflow/state_store.py` returns nothing; the module stays far under the 32768 B gate.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run ruff check`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The facade owns the insert with identical columns and return, and the module no longer mentions `artifact_ops` (`REQ-001`, `REQ-007`).

## Out of Scope
- The engine call site; `ArtifactRef`; other facade methods.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Inline the insert and update the imports | Pending | — | — | |
| 2 | Run the workflow tests and the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001`, `REQ-007`
- **Source issue**: issues/20261214-135101_flowrev001_merge-artifact-ops-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202422_flowrev001_merge-artifact-ops-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191817
- **Related target files**: `scripts/agent/workflow/state_store.py`
