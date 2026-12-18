## Goal
- Make `StateStore.begin_stage_if_new()` delegate to `attempt_ops` and drop the `idempotency_ops` import (`REQ-002`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `idempotency_ops` name in the import block, the delegating call and its docstring sentence. Public signatures stay.

## Assumptions
- Execution preconditions: the flowrev005 procedures are executed first (`lease_expires_from()` then uses the shared timestamp helper); locate by content and stop and report if `attempt_ops.py` still hand-writes the timestamp literal. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 first (the moved functions exist in `attempt_ops.py` while `idempotency_ops.py` still exists), then 02 with its companion tests, 03, 06, then 08 with its companion test (repoint, then delete the module), then 09 and 10 (one regeneration), then 11, 12, 13 (docs); code and tests in one commit, docs and regeneration in the same commit.
- Step 3a re-run at HEAD: the three functions, the importers and the doc mentions are as the Plan lists them (the manifest and generated rows are located by content). Overlap judgments (Step 2): flowrev001 edits the same `state_store.py` import block, two of the same test files and the same generated files (compatible; whichever lands second rebases its import lines; regenerate the generated files last); flowrev003, 004, 006, 008, 010, 012, 017, 018 edit other regions of the shared files; `agent_03_03` is also edited by the flowrev010 Plan and the flowrev015 procedures (other sentences).


## Design decisions
- The facade keeps its name and its arguments; only the delegate module changes.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/state_store.py`

### Procedure
1. Remove `idempotency_ops` from the import block. 2. Call `attempt_ops.begin_stage_if_new(...)`. 3. Rewrite the docstring sentence. 4. Run the workflow tests.

### Method
- `attempt_ops` is already imported (it is used for `finish_attempt`); the docstring says `Delegates to attempt_ops.begin_stage_if_new`.

### Details
- `rg -n "idempotency_ops" scripts/agent/workflow/state_store.py` returns nothing.
- Executed at HEAD. The import block now lists two names because flowrev001 document 01 removed `artifact_ops` from the same block first; the two plans converge as the Assumptions predict.
- The docstring sentence now reads `Delegates to attempt_ops.begin_stage_if_new with the store's own connection`; the signature, arguments and the transaction note are unchanged.
- Companion tests executed: `tests/agent/workflow/test_workflow_engine.py` (45 tests) and the function-local import inside `test_state_store.py::test_resumed_stage_reexecutes_after_recovery` (the file's 24 tests pass).
- `check_mock_patch_targets.py` reports no findings after the repointing.

### Companion test files
- `tests/agent/workflow/test_workflow_engine.py`
  - Procedure: replace `from agent.workflow.idempotency_ops import is_event_processed` with the same name from `agent.workflow.attempt_ops`.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_engine.py -q` passes.
- `tests/agent/workflow/test_state_store.py`
  - Procedure: change the function-local `begin_stage_if_new` import in `test_resumed_stage_reexecutes_after_recovery` to `agent.workflow.attempt_ops`.
  - Validation: `uv run pytest tests/agent/workflow/test_state_store.py -q` passes.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run ruff check`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The facade delegates to `attempt_ops` and no longer names the deleted module (`REQ-002`, `REQ-007`).

## Out of Scope
- Other facade methods.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the delegation and the docstring | Completed | 20261218-131546 | 20261218-131546 | idempotency_ops dropped from the import block (two names remain after flowrev001 removed artifact_ops); call and docstring repointed to attempt_ops. |
| 2 | Run the workflow tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-131546 | 20261218-131546 | Companions executed: test_workflow_engine.py (45) and the local import in test_state_store.py (24). check_mock_patch_targets no findings. Full sequence run once for the batch. |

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
- **Source issue**: issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202745_flowrev002_merge-attempt-lease-ops.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191856
- **Related target files**: `scripts/agent/workflow/state_store.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_state_store.py`