## Goal
- Repository Context selection, exact counting, and framing live in their own module, and `ConversationStateManager` only appends the returned block.

## Priority
Low

## Scope
- **In-Scope**: New module that returns the block to append, delegation from the manager, moving the related tests and shared stubs, retargeting patches, and regenerating the reference.
- **Out-of-Scope**: Selection or framing rules in the repository context package, the episodic memory step, and the injection order.
- **Dependencies**: Runs after the state-manager parameter Plan (sessref005) and the ephemeral-predicate Plan (sessref004), which edit the same manager module.
  - **Depends on**: plans/20261223-012913_sessref005_state-manager-unused-params.md | phase all | the Issue names it as a dependency; avoids editing the constructor twice
  - **Depends on**: plans/20261223-014711_sessref004_single-ephemeral-predicate.md | phase all | same manager module

## Background
`ConversationStateManager` mixes history appends, memory injection, Repository Context selection and counting, first-turn handling, and compression.

## Problem
`_inject_repository_reference`, `_exact_count_lookup`, and `_measure_candidate_counts` form a self-contained concern inside the manager.

## Reason for Change
The concern can be read and tested on its own, and the manager becomes a history owner. It is a maintainability change, not a gate violation.

## Implementation Intent
Extract a function that returns the block to append or `None`; the manager keeps the append and its failure boundary, so the order after the episodic step is unchanged.

## Requirements
- `REQ-001`: A new module under `scripts/agent/` holds the snapshot access, exact counting, selection, and framing, and returns the block or `None`.
- `REQ-002`: The three helpers no longer exist on the manager; the manager appends the returned block inside the same failure boundary, with the same source label and ephemeral key, after the episodic step.
- `REQ-003`: Appended messages, recorded counters, and fail-closed behavior are identical to before.
- `REQ-004`: The related tests move to a module for the new code and every patch and test double targets a symbol the code under test reads.
- `REQ-005`: Layer and module size checks pass and the generated reference lists the new function.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repository_reference.py` | Create the module with a public async function that takes the context and the user line and returns the reference block or `None`, with the two counting helpers private. | New file; the concern moves here. | `REQ-001`, `REQ-003` / `AC-1`, `AC-3` | `scripts/agent/conversation_state_manager.py` `async def _exact_count_lookup(`, `async def _measure_candidate_counts(`; the directory `scripts/agent/` exists (checked in Step 2) | `tests/agent/test_repository_reference.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify the manager to call the function and append the block in its own failure boundary; delete the three helpers, their imports, and the docstring paragraph. | Separate concern. | `REQ-002` / `AC-2` | `scripts/agent/conversation_state_manager.py` `async def _inject_repository_reference(`, `await self._inject_repository_reference(line)` (checked in Step 2) | `tests/agent/test_conversation_state_manager.py` | Verified |
| `tests/agent/_state_manager_stubs.py` | Create the helper module with the context stub, config builder, tokenizer stub, and section writer used by both test modules. | New file; avoids duplicating the stubs. | `REQ-004` / `AC-4` | `tests/agent/test_conversation_state_manager.py` `class _StubCtx`, `class _TokenizerStub`, `def _write_sections`; `tests/agent/_startup_check_harness.py` is the existing helper-module shape (checked in Step 2) | `tests/agent/test_repository_reference.py`, `tests/agent/test_conversation_state_manager.py` | Verified |
| `tests/agent/test_repository_reference.py` | Create the module by moving the Repository Context and caller-supply classes and retargeting their patches. | New file; tests follow the code. | `REQ-003`, `REQ-004` / `AC-3`, `AC-4` | `tests/agent/test_conversation_state_manager.py` `class TestRepositoryReferenceInjection`, `class TestCallerSupplyPath`, `patch("agent.conversation_state_manager.get_exact_token_count", stub)` (checked in Step 2) | itself | Verified |
| `tests/agent/test_conversation_state_manager.py` | Modify the module to import the stubs, drop the moved classes, and retarget the reference test double to the new seam. | The double replaces a removed method. | `REQ-002`, `REQ-004` / `AC-2`, `AC-4` | `tests/agent/test_conversation_state_manager.py` `manager._inject_repository_reference = reference` (checked in Step 2) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Modify the manifest by regenerating it. | A public function is added. | `REQ-005` / `AC-5` | `registry/manifests/agent_api.yaml` `scripts/agent/conversation_state_manager.py` entry (checked in Step 3) | `N/A: generated` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify the generated block by regenerating it. | A public function is added. | `REQ-005` / `AC-5` | `docs/23_agent/agent_13_reference-api-generated.md` `ConversationStateManager` row (checked in Step 3) | `N/A: generated` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repository_context/framing.py` | Framing is reached through the package public API. | `REQ-001` |
| `tools/check_mock_patch_targets.py` | The Issue asks to run it after retargeting. | `REQ-004` |
| `.importlinter` | Layer contracts for `agent` modules. | `REQ-005` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The new function returns the framed block or `None` and performs no history write.
- `AC-2` (`REQ-002`): `rg` finds none of the three helper names in `conversation_state_manager.py`, and the memory block still precedes the repository block.
- `AC-3` (`REQ-003`): The moved cases pass with unchanged assertions.
- `AC-4` (`REQ-004`): `tools/check_mock_patch_targets.py` passes and no patch names the manager module for a symbol it no longer reads.
- `AC-5` (`REQ-005`): `lint-imports`, `tools/check_module_size.py`, and the reference check pass.

## Tests
- `REQ-002`, `REQ-003`, `REQ-004`: Moved cases and the retargeted ordering case.
- `REQ-001`, `REQ-005`: Checkers. Confirm the collected case count is unchanged by the move.

## Documentation Impact
Regenerate `docs/23_agent/agent_13_reference-api-generated.md` and `registry/manifests/agent_api.yaml` (`REQ-005`). No document names the helpers.

## Assumptions
- The configuration checks moving inside the failure boundary cannot change behavior: they are attribute reads.
- Overlap judgment: sequencing dependency on the state-manager parameter and ephemeral-predicate Plans (recorded in Scope). The regenerated reference and manifest shared with other Plans are compatible because the generator rebuilds them.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repository_reference.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/_state_manager_stubs.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/test_repository_reference.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/test_conversation_state_manager.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 39 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: new module.
- Module `agent/repository_reference.py`, outside the `repository_context` package because it reads `AgentContext` and the Issue excludes changes to that package.
- The function keeps the write of the selector's snapshot copy to `ctx.services_required.repository_context`; only the history append stays in the manager.
- The manager keeps one slim method that wraps call and append in the existing `try`, so a test can still replace the second half of the hook.
- The exact-count debug message now comes from the new module's logger; the skipped-injection message stays in the manager. No test filters on either.
- Consumer scan (`rg`): the helpers are used only by the manager and one test double.
- Predictable fallout check: the manager shrinks; the new module is far below 32768 B.

## Implementation steps
1. **Phase 1: Module**
   - [ ] Create the module by moving the logic (`REQ-001`, `REQ-003`; `scripts/agent/repository_reference.py`).
2. **Phase 2: Delegation**
   - [ ] Change the manager to call the function and delete the helpers (`REQ-002`; `scripts/agent/conversation_state_manager.py`).
3. **Phase 3: Tests**
   - [ ] Create the helper and test modules and update the old one (`REQ-002`, `REQ-003`, `REQ-004`; `tests/agent/_state_manager_stubs.py`, `tests/agent/test_repository_reference.py`, `tests/agent/test_conversation_state_manager.py`).
4. **Phase 4: Generated reference**
   - [ ] Update the generated reference with `uv run python tools/generate_reference_table.py --type agent --manifests` (`REQ-005`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`).
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-005`; `scripts/agent/repository_reference.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/repository_reference.py`).

### Release units
**Unit**: reference extraction | **Phases**: 1, 2, 3 | **Reason**: patches and the double target symbols that move

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| State manager tests | Unit | `uv run pytest tests/agent/test_conversation_state_manager.py` | All pass | Pass (existing cases) |
| Patch targets, size, reference | Checkers | `uv run python tools/check_mock_patch_targets.py`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --type agent --check` | Pass | No findings; all within limit; no drift |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A patch on the old module silently stops applying and the test still passes. → **Mitigation**: Retarget every patch and run the patch-target checker (`AC-4`).
- **Risk**: A test is lost in the move. → **Mitigation**: Compare the collected case count before and after.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module | Completed | — | 20261223-120320 |  |
| 2 | Delegate from the manager | Completed | — | 20261223-120320 |  |
| 3 | Move tests and stubs | Completed | — | 20261223-120320 |  |
| 4 | Regenerate | Completed | — | 20261223-120320 |  |
| 5 | Validate and hand off | Completed | — | 20261223-120320 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-115644_1_scripts_agent_repository_reference.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261223-115644_2_scripts_agent_conversation_state_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-115644_3_tests_agent__state_manager_stubs.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-115644_4_tests_agent_test_repository_reference.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-115644_5_tests_agent_test_conversation_state_manager.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-115644_6_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-115644_7_docs_23_agent_agent_13_reference-api-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003105_sessref006_extract-reference-injection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014737
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/repository_reference.py`, `scripts/agent/conversation_state_manager.py`, `tests/agent/_state_manager_stubs.py`, `tests/agent/test_repository_reference.py`, `tests/agent/test_conversation_state_manager.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `scripts/agent/repository_reference.py` | 1, 5 | AC-1, AC-3 | `tests/agent/test_repository_reference.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/repository_reference.py` | 1, 5 | AC-1, AC-3 | `tests/agent/test_repository_reference.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `scripts/agent/conversation_state_manager.py` | 2 | AC-2 | `tests/agent/test_conversation_state_manager.py` | Explicit in issue |
| REQ-004 | Required Changes | `tests/agent/_state_manager_stubs.py` | 3 | AC-4 | `tests/agent/test_repository_reference.py`, `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `tests/agent/test_repository_reference.py` | 3 | AC-3, AC-4 | `tests/agent/test_repository_reference.py` | Explicit in issue |
| REQ-004 | Required Changes | `tests/agent/test_repository_reference.py` | 3 | AC-3, AC-4 | `tests/agent/test_repository_reference.py` | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria | `tests/agent/test_conversation_state_manager.py` | 3 | AC-2, AC-4 | `tests/agent/test_conversation_state_manager.py` | Explicit in issue |
| REQ-004 | Required Changes | `tests/agent/test_conversation_state_manager.py` | 3 | AC-2, AC-4 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-005 | Constraints; Documentation Impact | `registry/manifests/agent_api.yaml` | 4 | AC-5 | Checkers | Derived from confirmed evidence |
| REQ-005 | Constraints; Documentation Impact | `docs/23_agent/agent_13_reference-api-generated.md` | 4 | AC-5 | Checkers | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-115644 -->
