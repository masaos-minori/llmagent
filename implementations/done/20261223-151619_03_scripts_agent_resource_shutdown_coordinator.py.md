## Goal
- Modify: delete the `session_intent_close` block.

## Scope
**Release unit**: wiring and tests
- One file: `scripts/agent/resource_shutdown_coordinator.py`.

## Assumptions
- Removal supersedes mcpdl001 REQ-007 / AC-5. Options: (a) remove the wiring; (b) keep it as a guard for a future non-workflow path. Chosen: (a). Reason: no such path exists, activation overwrites it, and a future path would be refused by the fail-closed recorder check rather than run unrecorded. Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not an individually given approval.
- Events emitted before the first activation carrying an empty task id instead of the placeholder is acceptable.
- Overlaps with other Frozen Plans on these files change other symbols and are compatible.

## Design decisions
- Path B (five files; `AppServices` loses an attribute). Caller search at plan time: `execute_all_tool_calls` is called at `llm_turn_runner.py` only; `LlmTurnExecutor` is constructed only in `orchestrator.py` and invoked by the adapter, whose `execute_turn` activates the workflow first. Consumer scan: `session_intent_close` is read by the shutdown coordinator and the two test classes only. Audit fields use `current_task_id or ""`. Fallout check: files only shrink; no pinned shutdown step count was found, because the block is inside `STEP_TERMINATE_LIFECYCLES`.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/resource_shutdown_coordinator.py`
### Procedure
- Delete the shutdown block in `scripts/agent/resource_shutdown_coordinator.py` (REQ-002)
### Method
- No writer remains.
### Details
- No writer remains.
- `REQ-002`: `AppServices.session_intent_close` and its shutdown step are removed.

### Companion test files
- `tests/agent/test_resource_shutdown_coordinator.py`
  - Procedure: Modify: delete the intent-store close test class.
  - Validation: `uv run pytest tests/agent/test_resource_shutdown_coordinator.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_agent_factory.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_tool_runner.py -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`
- `rg -n '_wire_plain_repl_intent_store|session_intent_close|repl-session|intent_store_close' scripts tests`

## Completion criteria
- `AC-1` (REQ-001, REQ-002): `rg -n '_wire_plain_repl_intent_store|session_intent_close|repl-session|intent_store_close' scripts tests` returns nothing.

## Out of Scope
- Workflow activation and deactivation; the adapter's recorder.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153404 | 20261223-153404 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-153404 | 20261223-153404 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153404 | 20261223-153404 | Implemented; validation gates and tests passed |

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
- **Source issue**: issues/20261223-003112_wfref005_plain-repl-intent-store.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021754_wfref005_plain-repl-intent-store.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151619
- **Related target files**: `scripts/agent/resource_shutdown_coordinator.py`, `tests/agent/test_resource_shutdown_coordinator.py`
