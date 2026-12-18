## Goal
- Move `_validate_lease_duration()`, `is_event_processed()` and `begin_stage_if_new()` into the attempt module verbatim (`REQ-001`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the three functions and the two imports they need (`uuid`, `AttemptRecord`). `get_owner_id()`, `lease_expires_from()` and `finish_attempt()` stay as they are (the flowrev005 and flowrev003 procedures edit other statements).

## Assumptions
- Execution preconditions: the flowrev005 procedures are executed first (`lease_expires_from()` then uses the shared timestamp helper); locate by content and stop and report if `attempt_ops.py` still hand-writes the timestamp literal. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 first (the moved functions exist in `attempt_ops.py` while `idempotency_ops.py` still exists), then 02 with its companion tests, 03, 06, then 08 with its companion test (repoint, then delete the module), then 09 and 10 (one regeneration), then 11, 12, 13 (docs); code and tests in one commit, docs and regeneration in the same commit.
- Step 3a re-run at HEAD: the three functions, the importers and the doc mentions are as the Plan lists them (the manifest and generated rows are located by content). Overlap judgments (Step 2): flowrev001 edits the same `state_store.py` import block, two of the same test files and the same generated files (compatible; whichever lands second rebases its import lines; regenerate the generated files last); flowrev003, 004, 006, 008, 010, 012, 017, 018 edit other regions of the shared files; `agent_03_03` is also edited by the flowrev010 Plan and the flowrev015 procedures (other sentences).


## Design decisions
- Copy the bodies, signatures, docstrings, return values and the `begin_immediate()` transaction shape (no explicit `commit()`) unchanged; `begin_stage_if_new()` calls the two lease helpers as same-module names, so its `from agent.workflow.attempt_ops import ...` line disappears with the move.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/attempt_ops.py`

### Procedure
1. Add the imports. 2. Paste the three functions after `finish_attempt()`. 3. Run the lease and status tests (the old module still exists and still passes).

### Method
- Add `import uuid` to the stdlib imports and `AttemptRecord` to `from agent.workflow.models import ATTEMPT_STATUSES`.
- Copy `_validate_lease_duration`, `is_event_processed`, `begin_stage_if_new` from `idempotency_ops.py` byte for byte, then adjust only the calls to `get_owner_id` and `lease_expires_from` (now same-module).

### Details
- The module grows by about 4 KB and stays far under the 32768 B gate.
- Executed at HEAD. Precondition confirmed before the move: `lease_expires_from()` already returns `format_iso_utc(expires)`, so no timestamp literal remained in the file.
- The three functions were copied byte for byte after `finish_attempt()`; only the cross-module import line disappears, and the calls to `get_owner_id` and `lease_expires_from` become same-module names with the same names unchanged. `_now` was already imported under the same alias.
- `import uuid` was placed after `import socket`, and `AttemptRecord` was added to `from agent.workflow.models import ATTEMPT_STATUSES` in ruff-isort order (`ATTEMPT_STATUSES, AttemptRecord`).
- Size 2082 B before the move, 5728 B after; `check_module_size.py` is OK.
- 245 tests in `tests/agent/workflow` pass with the old module still present, confirming the move is behavior-preserving.
- `TEST-2` mutation check run as prescribed (legacy `datetime('now')` format from `lease_expires_from()`): `tests/agent/workflow/test_stale_recovery_lease.py` did not fail, because that file seeds `lease_expires_at` with its own `_iso()` helper instead of calling the function. The mutation is caught by `test_workflow_state_store.py::TestAttempts::test_begin_stage_if_new_valid_positive_lease_computes_expiry`, `test_begin_stage_if_new_stamps_lease_columns` and `test_workflow_engine.py::TestWorkflowEngineLeaseStamping::test_attempt_start_stamps_lease` (5 failed, 387 passed). Finding: the Plan names the wrong file for this mutation check; the coverage gap is that no test in `test_stale_recovery_lease.py` exercises `lease_expires_from()`. Mutation reverted.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run ruff check`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The three functions are defined in `attempt_ops.py` with unchanged behavior (`REQ-001`, `REQ-007`).

## Out of Scope
- Lease configuration, margin or renewal; the engine.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the imports and move the three functions verbatim | Completed | 20261218-131546 | 20261218-131546 | Copied byte for byte after finish_attempt(); only the cross-module import line dropped. uuid after socket; AttemptRecord added. 2082 B to 5728 B. |
| 2 | Run the lease and status tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-131546 | 20261218-131546 | 245 passed before deletion. TEST-2 mutation: test_stale_recovery_lease.py did not fail (it seeds its own timestamps); the mutation is caught by three tests in test_workflow_state_store.py and test_workflow_engine.py. Reverted. |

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
- **Source issue**: issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202745_flowrev002_merge-attempt-lease-ops.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191856
- **Related target files**: `scripts/agent/workflow/attempt_ops.py`
