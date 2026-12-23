## Goal
- Startup no longer wires a session intent store that workflow activation replaces before any tool runs.

## Priority
Low

## Scope
- **In-Scope**: `_wire_plain_repl_intent_store`, `AppServices.session_intent_close`, its shutdown step and their tests.
- **Out-of-Scope**: Workflow activation and deactivation; the adapter's recorder.
- **Dependencies**: N/A: none. Other Plans edit other parts of `factory.py`, `context.py` and `test_agent_factory.py`.

## Background
- `plans/done/20261120-222144_mcpdl001_approval-grant-intent.md` (REQ-007, AC-5) added the wiring for a plain REPL session without a workflow.
- The workflow engine is now mandatory.

## Problem
- `_wire_plain_repl_intent_store` sets a recorder and a `repl-session-*` task id; `_activate_workflow` overwrites both and `deactivate_workflow` sets them to `None`.
- A `workflow.sqlite` connection stays open for the process lifetime and the first audit events carry the placeholder task id.

## Reason for Change
Dead wiring with its own shutdown step and tests suggests a non-workflow execution path.

## Implementation Intent
Remove the wiring, the field and the shutdown step.

## Requirements
- `REQ-001`: `build_agent_context` wires no recorder, placeholder task id or intent store, and `_wire_plain_repl_intent_store` is removed.
- `REQ-002`: `AppServices.session_intent_close` and its shutdown step are removed.
- `REQ-003`: Every tool call that records intent still has a recorder, set by workflow activation.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/factory.py` | Modify: delete `_wire_plain_repl_intent_store`, its call and the `StateStore` import. | Activation replaces its effect. | REQ-001 / AC-1, AC-3 | `_wire_plain_repl_intent_store(ctx)` call and definition; `StateStore` is used only there (checked in Step 3). | `tests/agent/test_agent_factory.py` | Verified |
| `scripts/agent/context.py` | Modify: delete the `session_intent_close` attribute, its comment and a then unused `Callable` import. | No writer remains. | REQ-002 / AC-1 | `self.session_intent_close: Callable[[], None] | None = None` in `AppServices` (checked in Step 3). | `tests/agent/test_agent_factory.py` | Verified |
| `scripts/agent/resource_shutdown_coordinator.py` | Modify: delete the `session_intent_close` block. | No writer remains. | REQ-002 / AC-1 | `if svc.session_intent_close is not None:` and `_reason("intent_store_close", e)` (checked in Step 3). | `tests/agent/test_resource_shutdown_coordinator.py` | Verified |
| `tests/agent/test_agent_factory.py` | Modify: delete `TestPlainReplIntentStoreWiring`. | It tests the removed wiring. | REQ-001 / AC-1 | Class `TestPlainReplIntentStoreWiring` (checked in Step 3). | itself | Verified |
| `tests/agent/test_resource_shutdown_coordinator.py` | Modify: delete the intent-store close test class. | It tests the removed step. | REQ-002 / AC-1 | `test_intent_store_close_runs_when_wired`, `test_unwired_store_is_a_noop`, `test_raising_close_is_recorded_not_propagated` (checked in Step 3). | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | `_activate_workflow` sets the recorder for every turn. | REQ-003 |
| `scripts/agent/llm_turn_runner.py` | Only caller of `execute_all_tool_calls`. | REQ-003 |
| `tests/agent/workflow/test_adapter_guards.py` | Workflow activation coverage. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `rg -n '_wire_plain_repl_intent_store|session_intent_close|repl-session|intent_store_close' scripts tests` returns nothing.
- `AC-2` (REQ-003): The caller search shows `execute_all_tool_calls` called only from `llm_turn_runner.py`, built only by `llm_turn_executor.py`, reached only through the workflow adapter.
- `AC-3` (REQ-003): The factory, shutdown, tool-runner and adapter tests pass.

## Tests
- `REQ-001`, `REQ-002`: delete the two test classes; the other factory and shutdown tests pass.
- `REQ-003`: existing tool-runner tests cover the fail-closed refusal without a recorder.

## Documentation Impact
N/A: `agent_06_01` already describes only the adapter's recorder; no document mentions the plain-REPL store.

## Assumptions
- Removal supersedes mcpdl001 REQ-007 / AC-5. Options: (a) remove the wiring; (b) keep it as a guard for a future non-workflow path. Chosen: (a). Reason: no such path exists, activation overwrites it, and a future path would be refused by the fail-closed recorder check rather than run unrecorded. Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not an individually given approval.
- Events emitted before the first activation carrying an empty task id instead of the placeholder is acceptable.
- Overlaps with other Frozen Plans on these files change other symbols and are compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/factory.py` | Modify | Low | 13 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/context.py` | Modify | Low | 16 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/resource_shutdown_coordinator.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_resource_shutdown_coordinator.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (five files; `AppServices` loses an attribute). Caller search at plan time: `execute_all_tool_calls` is called at `llm_turn_runner.py` only; `LlmTurnExecutor` is constructed only in `orchestrator.py` and invoked by the adapter, whose `execute_turn` activates the workflow first. Consumer scan: `session_intent_close` is read by the shutdown coordinator and the two test classes only. Audit fields use `current_task_id or ""`. Fallout check: files only shrink; no pinned shutdown step count was found, because the block is inside `STEP_TERMINATE_LIFECYCLES`.

## Implementation steps
1. **Phase 1: Remove the wiring and field**
   - [ ] Delete the helper in `scripts/agent/factory.py` (REQ-001)
   - [ ] Delete the attribute in `scripts/agent/context.py` (REQ-002)
   - [ ] Delete the shutdown block in `scripts/agent/resource_shutdown_coordinator.py` (REQ-002)
2. **Phase 2: Remove the tests and verify**
   - [ ] Delete the classes in `tests/agent/test_agent_factory.py` and `tests/agent/test_resource_shutdown_coordinator.py` (REQ-001, REQ-002)
   - [ ] Re-run the caller search for `execute_all_tool_calls` and stop if a non-workflow path has appeared (REQ-003)
   - [ ] Run `ruff`, `mypy`, `lint-imports`, the tests, the section 7 coverage check and `tools/run_validation_gates.py` (REQ-003)
   - [ ] Hand off the deploy of the three `scripts/agent/` files to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-001)

### Release units
**Unit**: wiring and tests | **Phases**: 1, 2 | **Reason**: the deleted classes reference the removed symbols

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Factory, shutdown, tool runner | Unit | `uv run pytest tests/agent/test_agent_factory.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_tool_runner.py -q` | All pass | Pass (228 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |
| Acceptance `rg` check | Static | `rg -n '_wire_plain_repl_intent_store\|session_intent_close\|repl-session\|intent_store_close' scripts tests` | No match after the change | 18 matching lines before the change (fails as expected) |

## Risks
- **Risk**: A non-workflow tool path appears before implementation → **Mitigation**: Step 2 re-runs the caller search and stops.
- **Risk**: A side-effecting call without activation is refused → **Mitigation**: That is the existing fail-closed behavior, not a silent unrecorded call.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove wiring | Completed | — | 20261223-153404 |  |
| 2 | Tests, gates, deploy hand-off | Completed | — | 20261223-153404 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-151619_01_scripts_agent_factory.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151619_02_scripts_agent_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151619_03_scripts_agent_resource_shutdown_coordinator.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003112_wfref005_plain-repl-intent-store.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-021754
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/factory.py`, `scripts/agent/context.py`, `scripts/agent/resource_shutdown_coordinator.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_resource_shutdown_coordinator.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: remove wiring | `scripts/agent/factory.py` | 1 | AC-1, AC-3 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: field and step | `scripts/agent/context.py` | 1 | AC-1 | shutdown tests | Explicit in issue |
| REQ-002 | Required Changes: field and step | `scripts/agent/resource_shutdown_coordinator.py` | 1 | AC-1 | `tests/agent/test_resource_shutdown_coordinator.py` | Explicit in issue |
| REQ-001 | Required Changes: remove wiring | `tests/agent/test_agent_factory.py` | 2 | AC-1 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: field and step | `tests/agent/test_resource_shutdown_coordinator.py` | 2 | AC-1 | `tests/agent/test_resource_shutdown_coordinator.py` | Explicit in issue |
| REQ-003 | Acceptance Criteria: recorder | N/A: verification only, no file row | 2 | AC-2, AC-3 | caller search | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-151619 -->
