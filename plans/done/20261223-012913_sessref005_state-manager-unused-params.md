## Goal
- `ConversationStateManager` accepts only constructor parameters that it reads.

## Priority
Low

## Scope
- **In-Scope**: Remove `diagnostic_store`, `tracer`, and `on_error` with their attributes and the orchestrator's matching arguments; remove the history-manager `None` guard.
- **Out-of-Scope**: Adding diagnostics or tracing to the manager; the orchestrator's own `DiagnosticStore`, tracer, and `on_error`, which other collaborators use.
- **Dependencies**: Issue wfref002 edits the adapter construction in the same method, a separate call. Issues sessref004 and sessref006 also edit the manager; this change comes before sessref006.

## Background
The issue was confirmed: the three attributes are only assigned. `AgentContext` services raise when `hist_mgr` is `None`.

## Problem
`ConversationStateManager.__init__()` stores `_diagnostic_store`, `_tracer`, and `_on_error` that no method reads, and `handle_history_compression()` checks a required service against `None`.

## Reason for Change
The signature suggests diagnostics, tracing, and error callbacks that do not exist.

## Implementation Intent
Delete the parameters, attributes, arguments, and guard.

## Requirements
- `REQ-001`: The constructor has no `diagnostic_store`, `tracer`, or `on_error` parameter or attribute.
- `REQ-002`: The orchestrator passes none of the three to the manager.
- `REQ-003`: `handle_history_compression()` has no `hist_mgr` `None` guard and otherwise behaves the same.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/conversation_state_manager.py` | Delete the three parameters and attributes, their now-unused imports, and the `None` guard. | They are never read; the guard cannot be false. | `REQ-001`, `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/conversation_state_manager.py` `self._diagnostic_store = diagnostic_store`, `self._tracer = tracer`, `self._on_error = on_error`, `if ctx.services_required.hist_mgr is not None:` (checked in Step 2) | `tests/agent/test_conversation_state_manager.py` | Verified |
| `scripts/agent/orchestrator.py` | Delete the three arguments of the `ConversationStateManager(...)` call. | The parameters no longer exist. | `REQ-002` / `AC-1` | `scripts/agent/orchestrator.py` `self._conversation_manager = ConversationStateManager(` (checked in Step 2) | `tests/agent/test_conversation_state_manager.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | The services object rejects a missing `hist_mgr`. | `REQ-003` |
| `tests/agent/test_conversation_state_manager.py` | Constructs the manager without the three parameters. | `REQ-001` |
| `tests/agent/test_history_compression_consistency.py` | Exercises the compression path; constructs without the three parameters. | `REQ-003` |
| `tests/agent/test_resource_shutdown_coordinator.py` | Constructs without the three parameters. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): Every constructor parameter is read, and `mypy` passes.
- `AC-2` (`REQ-003`): The listed test modules pass unchanged.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`: Existing tests and `mypy`; a deletion of unread state needs no new test.

## Documentation Impact
N/A: no document names the parameters; the generated API reference lists the class only.

## Assumptions
- The overlaps with other Frozen Plans on `scripts/agent/orchestrator.py` are compatible: they edit other calls or methods.

## Unknowns
N/A: none

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/conversation_state_manager.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/orchestrator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: two files; the class has one production constructor.
- Keep `handle_history_compression()`'s body as is, dedented. No replacement assert: the services object already enforces the invariant.

## Implementation steps
1. **Phase 1: Remove the parameters and guard**
   - [ ] Edit the constructor and compression method (`REQ-001`, `REQ-003`; `scripts/agent/conversation_state_manager.py`).
   - [ ] Remove the three arguments (`REQ-002`; `scripts/agent/orchestrator.py`).
2. **Phase 2: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-003`; `scripts/agent/conversation_state_manager.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/orchestrator.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Manager and orchestrator tests | Unit / Integration | `uv run pytest tests/agent/test_conversation_state_manager.py tests/agent/test_history_compression_consistency.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_orchestrator.py` | All pass | 77 passed for the first three; orchestrator module within 198 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed lines against master; conversation_state_manager.py 99% |

## Risks
- **Risk**: A constructor call elsewhere still passes a removed argument. → **Mitigation**: `rg` found one production and four test sites; `mypy` covers production.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the parameters and guard | Completed | — | 20261223-104025 |  |
| 2 | Verification and deployment hand-off | Completed | — | 20261223-104025 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-103624_1_scripts_agent_conversation_state_manager.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261223-103624_2_scripts_agent_orchestrator.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003104_sessref005_state-manager-unused-params.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-012913
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/conversation_state_manager.py`, `scripts/agent/orchestrator.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Acceptance Criteria | `scripts/agent/conversation_state_manager.py` | 1, 2 | AC-1, AC-2 | `tests/agent/test_conversation_state_manager.py` | Explicit in issue |
| REQ-003 | Required Changes | `scripts/agent/conversation_state_manager.py` | 1, 2 | AC-1, AC-2 | `tests/agent/test_conversation_state_manager.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/orchestrator.py` | 1, 2 | AC-1 | `tests/agent/test_conversation_state_manager.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-103624 -->
