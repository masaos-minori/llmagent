## Goal
- `HistoryManager` has no production-unused reload or test-only member, no unreachable return, and calls only public methods of its selection policy.

## Priority
Low

## Scope
- **In-Scope**: `apply_config`, `_reset_for_testing`, the unreachable return in `compress()`, the public rename of the tail-start method, their tests and the API reference line.
- **Out-of-Scope**: `compress_turns`, `on_compress`, the compression result fields, `LLMClient.apply_config`.
- **Dependencies**: N/A: none

## Background
- Every history value is startup-only (`services/config_reload.py`, REQ-003, AC-2), so no reload step calls `HistoryManager.apply_config`.

## Problem
- `apply_config` is called only by tests; `_reset_for_testing` only by its own test.
- `return ... error="compression returned None"` is unreachable because an earlier return covers the negated condition.
- `_build_protected_ids` calls the private `_selection_policy._protect_tail_start`.

## Reason for Change
The reload method implies runtime reconfiguration that does not happen.

## Implementation Intent
Delete the unused members, flatten the branch and make the tail-start method public.

## Requirements
- `REQ-001`: `HistoryManager.apply_config` and `_reset_for_testing` and the tests that only exercise them are removed.
- `REQ-002`: `compress()` returns the unit-drop fallback unconditionally when the summary is `None`, with unchanged behavior.
- `REQ-003`: `HistorySelectionPolicy.protect_tail_start` is public and is what `HistoryManager` calls.
- `REQ-004`: The API reference no longer lists `apply_config` for `HistoryManager`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/history.py` | Modify: delete `apply_config` and `_reset_for_testing`, flatten the `summary_text is None` branch and call `protect_tail_start`. | Dead members, dead branch and a private call. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `def apply_config`, `def _reset_for_testing`, `compression returned None`, `_selection_policy._protect_tail_start` (checked in Step 2). | `tests/agent/test_history_manager.py` | Verified |
| `scripts/agent/history_selection_policy.py` | Modify: rename `_protect_tail_start` to `protect_tail_start` and its internal call. | Another module calls it. | REQ-003 / AC-3 | `def _protect_tail_start` and its call in `select_turns_to_compress` (checked in Step 3). | `tests/agent/test_history_selection_policy.py` | Verified |
| `tests/agent/test_history_manager.py` | Modify: delete `TestApplyConfig` and `test_reset_for_testing_clears_counters`. | They exercise only removed members. | REQ-001 / AC-1 | `class TestApplyConfig`, `mgr._reset_for_testing()` (checked in Step 3). | itself | Verified |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify: in `test_startup_only_history_limits_are_not_synced` assert that the history manager received no method call. | `apply_config.assert_not_called()` would pass vacuously on a mock after the removal. | REQ-001 / AC-4 | `hist_mgr.apply_config.assert_not_called()` (checked in Step 3). | itself | Verified |
| `docs/23_agent/agent_12_reference-api.md` | Modify: remove `apply_config(...)` from the `HistoryManager` primary API line. | The method no longer exists. | REQ-004 / AC-5 | Line `**Primary API:** ... mgr.count_tokens(...), `apply_config(...)`` under `## HistoryManager` (checked in Step 3). | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/config_reload.py` | States that history values are startup-only. | REQ-001 |
| `docs/23_agent/agent_05_llm-and-streaming.md` | Its `apply_config` belongs to the LLM client and stays. | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n 'def apply_config|_reset_for_testing' scripts/agent/history.py` returns nothing.
- `AC-2` (REQ-002): `rg -n 'compression returned None' scripts/agent` returns nothing and every remaining compression test passes.
- `AC-3` (REQ-003): `rg -n '_protect_tail_start' scripts tests` returns nothing.
- `AC-4` (REQ-001): The reload test passes with the method-call assertion.
- `AC-5` (REQ-004): The `HistoryManager` section of the API reference does not mention `apply_config`.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`: existing history manager, selection policy and reload tests; no new behavior.

## Documentation Impact
Update `docs/23_agent/agent_12_reference-api.md` (REQ-004).

## Assumptions
- No caller outside `scripts/` and `tests/` uses the removed members.
- The `On Failure` sentence of the same reference section describes the token-only case differently from the code; it is outside this Issue and left unchanged.
- The cmdref002 Plan edits other tests of `test_agent_cmd_config.py`; the overlap is compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/history.py` | Modify | Low | 3 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/history_selection_policy.py` | Modify | Low | 2 | High (92% single author) | not applicable (rsynced) |
| `tests/agent/test_history_manager.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_12_reference-api.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (five files; public surface of `HistoryManager` and `HistorySelectionPolicy` changes). Consumer scan: `apply_config` of the history manager has no production caller; `_protect_tail_start` is used in the two modules only; the API manifest lists classes, not methods. The `LLMClient` and `ToolExecutor` methods of the same name are unrelated. Fallout check: files only shrink.

## Implementation steps
1. **Phase 1: Delete dead code and rename**
   - [ ] Change `scripts/agent/history.py` (REQ-001, REQ-002, REQ-003)
   - [ ] Rename the method in `scripts/agent/history_selection_policy.py` (REQ-003)
2. **Phase 2: Update tests and documentation**
   - [ ] Delete the dead tests in `tests/agent/test_history_manager.py` (REQ-001)
   - [ ] Change the assertion in `tests/agent/commands/test_agent_cmd_config.py` (REQ-001)
   - [ ] Edit `docs/23_agent/agent_12_reference-api.md` (REQ-004)
3. **Phase 3: Verify and hand off deploy**
   - [ ] Re-check the call sites, then run `ruff`, `mypy`, `lint-imports`, the tests, the section 7 coverage check and `tools/run_validation_gates.py` (REQ-002)
   - [ ] Hand off the deploy of the two `scripts/agent/` files to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-001)

### Release units
**Unit**: members and tests | **Phases**: 1, 2 | **Reason**: the deleted tests reference the removed members

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| History and reload tests | Unit | `uv run pytest tests/agent/test_history_manager.py tests/agent/test_history_selection_policy.py tests/agent/commands/test_agent_cmd_config.py -q` | All pass | Pass (161 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |
| Acceptance `rg` check | Static | `rg -n 'def apply_config\|_reset_for_testing' scripts/agent/history.py` | No match after the change | 2 matching lines before the change (fails as expected) |
| Acceptance `rg` check | Static | `rg -n 'compression returned None' scripts/agent` | No match after the change | 1 matching lines before the change (fails as expected) |
| Acceptance `rg` check | Static | `rg -n '_protect_tail_start' scripts tests` | No match after the change | 3 matching lines before the change (fails as expected) |

## Risks
- **Risk**: `force_compress` depends on a removed member → **Mitigation**: It sets the private limits itself; its tests stay.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Source changes | Completed | — | 20261223-122455 |  |
| 2 | Tests and doc | Completed | — | 20261223-122455 |  |
| 3 | Gates and deploy hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-122232_1_scripts_agent_history.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-122232_2_scripts_agent_history_selection_policy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-122232_4_tests_agent_commands_test_agent_cmd_config.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-122232_5_docs_23_agent_agent_12_reference-api.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003106_sessref007_history-manager-dead-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-021838
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/history.py`, `scripts/agent/history_selection_policy.py`, `tests/agent/test_history_manager.py`, `tests/agent/commands/test_agent_cmd_config.py`, `docs/23_agent/agent_12_reference-api.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: remove apply_config and reset | `scripts/agent/history.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_history_manager.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: unreachable branch | `scripts/agent/history.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_history_manager.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: public method | `scripts/agent/history.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_history_manager.py` | Explicit in issue |
| REQ-003 | Required Changes: public method | `scripts/agent/history_selection_policy.py` | 1 | AC-3 | `tests/agent/test_history_selection_policy.py` | Explicit in issue |
| REQ-001 | Required Changes: remove apply_config and reset | `tests/agent/test_history_manager.py` | 2 | AC-1 | `tests/agent/test_history_manager.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: remove apply_config and reset | `tests/agent/commands/test_agent_cmd_config.py` | 2 | AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact | `docs/23_agent/agent_12_reference-api.md` | 2 | AC-5 | doc check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-122232 -->
