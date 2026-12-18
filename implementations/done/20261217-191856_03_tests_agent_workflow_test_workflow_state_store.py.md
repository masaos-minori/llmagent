## Goal
- Repoint the imports and the `get_owner_id` patch string to `attempt_ops` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `begin_stage_if_new` and `is_event_processed` import (merged with the existing `attempt_ops` import line) and the string patch target `agent.workflow.idempotency_ops.get_owner_id`.

## Assumptions
- Execution preconditions: the flowrev005 procedures are executed first (`lease_expires_from()` then uses the shared timestamp helper); locate by content and stop and report if `attempt_ops.py` still hand-writes the timestamp literal. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 first (the moved functions exist in `attempt_ops.py` while `idempotency_ops.py` still exists), then 02 with its companion tests, 03, 06, then 08 with its companion test (repoint, then delete the module), then 09 and 10 (one regeneration), then 11, 12, 13 (docs); code and tests in one commit, docs and regeneration in the same commit.
- Step 3a re-run at HEAD: the three functions, the importers and the doc mentions are as the Plan lists them (the manifest and generated rows are located by content). Overlap judgments (Step 2): flowrev001 edits the same `state_store.py` import block, two of the same test files and the same generated files (compatible; whichever lands second rebases its import lines; regenerate the generated files last); flowrev003, 004, 006, 008, 010, 012, 017, 018 edit other regions of the shared files; `agent_03_03` is also edited by the flowrev010 Plan and the flowrev015 procedures (other sentences).


## Design decisions
- Import repoint only; no assertion changes.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`tests/agent/workflow/test_workflow_state_store.py`

### Procedure
1. Change the import. 2. Run the file.

### Method
- Import both names from `agent.workflow.attempt_ops`; the patch string becomes `agent.workflow.attempt_ops.get_owner_id`.

### Details
- After the move `begin_stage_if_new` resolves `get_owner_id` in `attempt_ops` globals, so the origin-module patch is the correct one.
- Executed at HEAD, located by content: the import line and the patch string were at lines 21 and 244 at execution (the Plan cited 245). The import is merged into the existing `attempt_ops` line as three names in isort order.
- The patch was observed to reach the code under test: `check_mock_patch_targets.py` reports no findings, and the 58 tests in the file pass unchanged.
- `TEST-3` confirmed at execution: with the string left at `agent.workflow.idempotency_ops.get_owner_id` after the module deletion, `test_begin_stage_if_new_atomic_when_owner_generation_fails` errors with `AttributeError: module 'agent.workflow' has no attribute 'idempotency_ops'`, so the repointed target is the one that takes effect. The mutation was reverted.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run ruff check tests/agent/workflow`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No import of `idempotency_ops` remains in the file and it passes (`REQ-003`).

## Out of Scope
- Assertions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repoint the import | Completed | 20261218-131546 | 20261218-131546 | Import merged into the attempt_ops line; patch string repointed (line 244 at execution, plan cited 245). |
| 2 | Run the workflow tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-131546 | 20261218-131546 | 58 passed. TEST-3 confirmed: the old patch target errors with AttributeError after deletion; reverted. |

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
- **Source issue**: issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202745_flowrev002_merge-attempt-lease-ops.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191856
- **Related target files**: `tests/agent/workflow/test_workflow_state_store.py`
