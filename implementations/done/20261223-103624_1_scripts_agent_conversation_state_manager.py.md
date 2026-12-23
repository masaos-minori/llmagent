## Goal
`ConversationStateManager` accepts only constructor parameters that it reads, and `handle_history_compression` has no `hist_mgr` `None` guard (REQ-001, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/conversation_state_manager.py`.
- Out of scope: Adding diagnostics or tracing; the orchestrator call (row 2).

## Assumptions
- The three attributes are only assigned (`rg -n "_diagnostic_store|_tracer|_on_error" scripts/agent/conversation_state_manager.py`).
- `ctx.services_required.hist_mgr` raises when the service is missing, so the guard cannot be false (`scripts/agent/context.py`).
- Overlaps with other Frozen Plans on this file (sessref004, sessref006, wfref001, wfref002) edit other methods or other calls; compatible per the Plan Assumptions. sessref004 and sessref006 run after this Plan.

## Design decisions
- Delete the parameters, attributes, and the guard; de-indent the guarded block; behavior otherwise identical.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`scripts/agent/conversation_state_manager.py`

### Procedure
Remove `diagnostic_store`, `tracer`, `on_error` from `__init__` with their attributes and the now-unused imports; remove the `if ... hist_mgr is not None:` guard in `handle_history_compression`.

### Method
Edit `scripts/agent/conversation_state_manager.py`.

### Details
- Imports to drop if unused afterwards: `TracerProtocol` (`shared.otel_tracer`) and `DiagnosticStore` (TYPE_CHECKING block); keep `Callable` (still used by `on_discard`, `on_first_turn`).
- Guard: de-indent the body one level; keep the docstring and statements.
- Confirm with `rg -n "tracer|diagnostic_store|on_error|TracerProtocol|DiagnosticStore" scripts/agent/conversation_state_manager.py` (no hit).

## Compatibility considerations
A caller that passed the removed keywords fails with `TypeError`; the only production caller is row 2 and the test callers pass none (`rg -n "ConversationStateManager\(" scripts tests`).

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_conversation_state_manager.py tests/agent/test_history_compression_consistency.py tests/agent/test_resource_shutdown_coordinator.py`: pass unchanged.
- `uv run mypy scripts/agent/conversation_state_manager.py scripts/agent/orchestrator.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: every constructor parameter is read and `mypy` passes.
- `AC-2`: the listed test modules pass unchanged.

## Out of Scope
- Adding diagnostics or tracing; the orchestrator call (row 2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-104025 | 20261223-104025 | Implemented; gates and tests/agent pass |
| 2 | Run the targeted tests and `mypy` per Validation plan | Completed | 20261223-104025 | 20261223-104025 | Implemented; gates and tests/agent pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-104025 | 20261223-104025 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: issues/20261223-003104_sessref005_state-manager-unused-params.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012913_sessref005_state-manager-unused-params.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-103624
- **Related target files**: `scripts/agent/conversation_state_manager.py`
