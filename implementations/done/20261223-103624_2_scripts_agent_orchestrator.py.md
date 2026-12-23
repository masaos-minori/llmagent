## Goal
The orchestrator passes none of the three removed parameters (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/orchestrator.py`.
- Out of scope: The orchestrator's own `DiagnosticStore`, tracer, and `on_error`, which other collaborators use.

## Assumptions
- Row 1 is implemented first.
- `self._diagnostic_store`, `tracer`, and `on_error` stay in use by `LlmTurnExecutor` and others (same method, separate calls).
- Overlaps with other Frozen Plans on this file (sessref004, sessref006, wfref001, wfref002) edit other methods or other calls; compatible per the Plan Assumptions. sessref004 and sessref006 run after this Plan.

## Design decisions
- Delete three keyword arguments of the `ConversationStateManager(...)` call only.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`scripts/agent/orchestrator.py`

### Procedure
Delete `diagnostic_store=self._diagnostic_store,`, `tracer=tracer,`, and `on_error=on_error,` from the `ConversationStateManager(` call.

### Method
Edit `scripts/agent/orchestrator.py`.

### Details
Keep `ctx`, `tasks=`, `on_discard=`, and `on_first_turn=`. Do not touch the `LlmTurnExecutor(` call.

## Compatibility considerations
No behavior change: the manager never read the values.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_conversation_state_manager.py tests/agent/test_orchestrator*.py`: pass.
- `uv run mypy scripts/agent/orchestrator.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: the call passes only parameters the manager reads.

## Out of Scope
- The orchestrator's own `DiagnosticStore`, tracer, and `on_error`, which other collaborators use.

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-003104_sessref005_state-manager-unused-params.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012913_sessref005_state-manager-unused-params.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-103624
- **Related target files**: `scripts/agent/orchestrator.py`
