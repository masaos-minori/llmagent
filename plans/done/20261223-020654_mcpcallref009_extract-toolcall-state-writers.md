## Goal
- The intent-record and `tool_call_state` writers live in one module outside `tool_runner`, with the same write order, fail-closed behavior and offload, and `tool_runner` gains size headroom.

## Priority
Low

## Scope
- **In-Scope**: Create `scripts/agent/tool_state_rows.py` holding `_commit_intent`, `_record_pending_state`, `_finalize_state` and the two intent-failure constants; remove `_record_transport_failure`; update imports, patch targets and the stale citations.
- **Out-of-Scope**: Behavior changes; the approval wrapper; `_recorded_call` and `_grant_denied_result`.
- **Dependencies**: Comes after the side-effect predicate and result type Plans, and after sessref003, which also edits `tool_runner.py`.
  - **Depends on**: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md | phase all | the moved functions call the shared predicate
  - **Depends on**: plans/20261223-020529_mcpcallref007_named-tool-result-type.md | phase all | the type change comes before the move
  - **Depends on**: plans/20261223-014640_sessref003_remove-unused-save-many.md | phase all | it edits tool_runner.py and test_tool_runner.py first

## Background
Round recording, call identity and result audit were already split out of `tool_runner`.

## Problem
`tool_runner.py` is 29060 B against the 32768 B gate; the three writers form one concern; `_record_transport_failure()` only forwards.

## Reason for Change
Little headroom is left before the size gate fails.

## Implementation Intent
Move code only.

## Requirements
- `REQ-001`: The three writers and the intent-failure constants move to `scripts/agent/tool_state_rows.py` unchanged in order, fail-closed behavior and offload.
- `REQ-002`: `tool_runner` calls `record_transport_failure()` directly and the wrapper is removed.
- `REQ-003`: Test imports, the patch target, the logger name and the two stale citations follow the move.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_state_rows.py` | Create the module with the writers, constants, imports and a module docstring. | New file: home of the intent and state-row lifecycle. | REQ-001 / AC-1, AC-2 | `_commit_intent`, `_record_pending_state`, `_finalize_state` form one block with no other callers in `scripts/` (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify: delete the moved code and `_record_transport_failure`, import the three writers, call `record_transport_failure` directly and drop the unused imports. | It loses the moved concern. | REQ-001, REQ-002 / AC-1, AC-2, AC-3 | Constants and `_commit_intent` from line 81, `_record_pending_state` at 217, `_record_transport_failure` at 357 (checked in Step 3) | `tests/agent/test_tool_runner.py` | Verified |
| `tests/agent/test_tool_runner.py` | Modify the imports of the writers and the `caplog` logger name of the recorder-failure case. | The functions and their log channel move. | REQ-003 / AC-4 | Import of `_record_pending_state` and `_finalize_state`; `test_recorder_failure_is_non_fatal` captures `agent.tool_runner` (checked in Step 3) | itself | Verified |
| `tests/agent/test_tool_preparation.py` | Modify the import and the `record_tool_intent` patch target. | The patched name moves. | REQ-003 / AC-4 | `patch("agent.tool_runner.record_tool_intent")` (checked in Step 2) | itself | Verified |
| `tests/agent/test_turn_path_write_offload.py` | Modify the `_commit_intent` import. | It moves. | REQ-003 / AC-4 | `from agent.tool_runner import _commit_intent` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify the citation in the "Intent gate before dispatch" bullet. | It names the old location. | REQ-003 / AC-5 | `scripts/agent/tool_runner.py::_record_pending_state()` (checked in Step 3) | `tools/run_validation_gates.py` (gate) | Verified |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify the file path in Decision Detail 18 that says the retry class is recorded by `tool_runner.py`. | The recording moves; the decision text is otherwise unchanged. | REQ-003 / AC-5 | "the `retryable`/`non_retryable` class recorded by `scripts/agent/tool_runner.py`" (checked in Step 3) | `tools/run_validation_gates.py` (gate) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_result_audit.py` | Source of `record_tool_intent` and `record_transport_failure`. | REQ-001, REQ-002 |
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Names only functions that stay in `tool_runner`. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): `tool_runner.py` shrinks and `lint-imports` passes.
- `AC-2` (REQ-001): Write order and fail-closed cases pass unchanged.
- `AC-3` (REQ-002): `rg` finds no `_record_transport_failure`.
- `AC-4` (REQ-003): All existing tests pass with only import, patch-target and logger-name edits.
- `AC-5` (REQ-003): No document cites the moved functions at `tool_runner.py`.

## Tests
- `REQ-001` to `REQ-003`: existing fail-closed, intent-gate, offload and preview cases.

## Documentation Impact
Required: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` and the ADR-003 path citation. The reference tables need only the `--check` run: the new module has no public symbol.

## Assumptions
- The new module is larger than 2 KB, so the ADR-019 small-leaf merge rule does not apply.
- Keeping the underscore names follows the `tool_call_identity` split; renaming is not a move.
- The ADR-003 edit changes a code citation, not a decision.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_state_rows.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Medium | 10 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_preparation.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_turn_path_write_offload.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | Low | 14 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Module `agent.tool_state_rows` imports `tool_call_identity`, `tool_policy`, `tool_result_audit`, `tool_exceptions`; it does not import `tool_runner`, so no cycle.
- Its logger is `logging.getLogger(__name__)`; the two best-effort warnings therefore appear under `agent.tool_state_rows`.
- `run_store_call(...)` stays at the call sites in `tool_runner`, so offload and order are unchanged.
- `test_orchestrator` source-boundary list: not affected: the module imports no server safety entry point.
- Consumer scan: `rg` for the moved names over `scripts/`, `tests/`, `docs/` finds only the targets.
- Module size: the new module is far below the gate; `tool_runner.py` shrinks by about 130 lines.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Create the module (REQ-001; `scripts/agent/tool_state_rows.py`)
   - [ ] Delete the moved code and the wrapper (REQ-001, REQ-002; `scripts/agent/tool_runner.py`)
2. **Phase 2: Tests**
   - [ ] Update imports, patch target and logger name (REQ-003; `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_preparation.py`, `tests/agent/test_turn_path_write_offload.py`)
3. **Phase 3: Documentation**
   - [ ] Update the bullet and the ADR path (REQ-003; `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`)
4. **Phase 4: Deployment & Verification**
   - [ ] Run the validation plan (REQ-001 to REQ-003)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push (user decision)

### Release units
**Unit**: move writers | **Phases**: 1, 2 | **Reason**: the patch target and the logger-name case fail until phase 2.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Three test modules | Unit | `uv run pytest tests/agent/test_tool_runner.py tests/agent/test_tool_preparation.py tests/agent/test_turn_path_write_offload.py` | All pass | 166 passed |
| Patch targets | Check | `uv run python tools/check_mock_patch_targets.py` | Pass | Pass |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A patch target keeps pointing at `tool_runner` and silently stops intercepting → **Mitigation**: run `check_mock_patch_targets.py` and keep the `assert_not_called` case meaningful by patching the new module
- **Risk**: Earlier Plans change the moved bodies → **Mitigation**: move the bodies as they are at implementation time

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the writers | Completed | — | 20261223-181932 |  |
| 2 | Repoint test imports | Completed | — | 20261223-181932 |  |
| 3 | Fix the citations | Completed | — | 20261223-181932 |  |
| 4 | Verify and hand off deployment | Completed | — | — | deployed to /opt/llm at 23ac5565c (binaries rebuilt, agent restarted, all MCP health checks ok) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-094835_01_scripts_agent_tool_state_rows.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094835_02_scripts_agent_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094835_03_tests_agent_test_tool_runner.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094835_04_tests_agent_test_tool_preparation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094835_05_tests_agent_test_turn_path_write_offload.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094835_06_docs_22_mcp_mcp_03_01_dispatch-and-routing.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-094835_07_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003817_mcpcallref009_extract-toolcall-state-writers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-020654
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/tool_state_rows.py`, `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_preparation.py`, `tests/agent/test_turn_path_write_offload.py`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: move writers | `scripts/agent/tool_state_rows.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-001 | Required Changes: move writers | `scripts/agent/tool_runner.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-002 | Required Changes: direct call | `scripts/agent/tool_runner.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: patch targets and citations | `tests/agent/test_tool_runner.py` | 2 | AC-4 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: patch targets and citations | `tests/agent/test_tool_preparation.py` | 2 | AC-4 | `tests/agent/test_tool_preparation.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: patch targets and citations | `tests/agent/test_turn_path_write_offload.py` | 2 | AC-4 | `tests/agent/test_turn_path_write_offload.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: patch targets and citations | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | 3 | AC-5 | Gates | Confirmed by repository evidence |
| REQ-003 | Required Changes: patch targets and citations | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 3 | AC-5 | Gates | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-094835 -->
