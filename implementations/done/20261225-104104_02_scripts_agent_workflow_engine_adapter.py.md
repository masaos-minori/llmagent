## Goal
- Make `scripts/agent/workflow_engine_adapter.py` propagate `ConversationPersistenceError` unchanged from turn-entry preparation and from the execute attempt — instead of wrapping it in `WorkflowHaltError` — so the existing persistence handlers in `Orchestrator` and the REPL run (`REQ-002`), including when the attempt had already flagged a side effect.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified this cycle at HEAD `c0fee9eb4` after citation re-anchoring (Plan row evidence now reads `:275` and `:474`): `_run_turn_entry` def at `scripts/agent/workflow_engine_adapter.py:254`, generic wrap `except Exception as prepared_exc:` at `:275` with the best-effort halted write at `:279-292` and `raise WorkflowHaltError(...)` at `:293-295`; `_run_execute_attempt` def at `:446`, `except Exception as exc:` at `:470`, side-effect conversion `raise WorkflowHaltError("stage execute halted: side effect attempted")` at `:474-476`.
- The adapter currently imports `TurnPersistence` only under `TYPE_CHECKING` (`:42`); `ConversationPersistenceError` is not imported or caught anywhere in the file (`rg` this cycle) — the change is not yet implemented.
- Not gated: `tools/compute_plan_dependency_order.py` reports no blocking item for this Plan.
- File size: 21774 B at plan time, under the 32768 B module gate (Plan Predictable fallout).

## Design decisions
- Plan Decision D-1 (turn-entry status): keep the best-effort `halted` write, then re-raise the persistence error unchanged; do not change the status vocabulary.
- Plan Decision D-2 (side effect plus persistence failure): the persistence error wins over the side-effect halt, and the adapter logs a warning that a side-effecting tool was attempted (history is already rolled back; the workflow database keeps the tool-call state row).
- Implementation shape: dedicated `except ConversationPersistenceError:` clauses ahead of the generic handlers at both sites; the turn-entry clause repeats the existing best-effort halted-write pattern (`:279-292`) rather than refactoring it into a shared helper, keeping the diff reviewable (`AGENTS.md` no unrelated refactoring).

## Alternatives considered
- Extracting the halted-write block into a helper — not taken: behavior-equivalent but touches the generic path; the frozen Plan fixes only the re-raise shape.

## Implementation
### Target file
`scripts/agent/workflow_engine_adapter.py`

### Procedure
1. Add a runtime import `from agent.turn_persistence import ConversationPersistenceError` in the `agent.` import group between the `from agent.tool_audit import (` block (ends `:28`) and `from agent.workflow import (` (`:29`) — the isort-alphabetical slot.
2. In `_run_turn_entry` (def `:254`), insert a clause `except ConversationPersistenceError:` immediately before `except Exception as prepared_exc:` (`:275`): perform the same best-effort halted write guarded by `if task.task_id:` with its own `except Exception` logging (`:279-292` pattern), then bare `raise` so the error reaches `Orchestrator`'s persistence branch unchanged (`REQ-002`, Decision D-1).
3. In `_run_execute_attempt` (def `:446`), insert a clause `except ConversationPersistenceError:` immediately before `except Exception as exc:` (`:470`): if `self._ctx.turn.attempt_side_effect:` is set, log a warning (e.g. `logger.warning` naming the side-effecting attempt) per Decision D-2, then bare `raise` — before the side-effect conversion at `:474-476` (`REQ-002`).
4. Leave `except WorkflowHaltError, WorkflowTimeoutError: raise` (`:273-274`), the generic wrap in `_run_turn_entry`, and the side-effect conversion in `_run_execute_attempt` intact for all other error kinds (`REQ-004`).

### Method
- One import line plus two inserted except-clauses via Edit. No signature or schema change.

### Details
- Clause order matters: `ConversationPersistenceError` subclasses `Exception`; the dedicated clauses must precede the generic handlers so the wrap never applies to it.

## Compatibility considerations
- `Orchestrator._execute_turn` already has an `except ConversationPersistenceError` branch (`scripts/agent/orchestrator.py`, Plan Reference Files) and the REPL `_guarded_turn` writes the "turn not persisted" message (`scripts/agent/repl_input_loop.py`); the propagated error reaches them without new handler code.
- Behavior change for turn-entry persistence failures: the halt handler no longer sees `WorkflowHaltError` (`AC-3`); the documentation row is updated by document seq 06 (`REQ-005`). Existing `tests/agent/workflow/test_adapter_guards.py` expectations for non-persistence halts stay valid (`AC-4`).

## Security considerations
- N/A: error-classification control flow only.

## Rollback considerations
- Revert the single commit (import + two clauses); `WorkflowHaltError` wrapping returns.

## Validation plan
- New regression tests (document seq 04) prove `execute_turn` raises `ConversationPersistenceError` at turn entry, in the execute stage, and with `attempt_side_effect` set (`AC-2`), with no turn row left in the messages table and no halt-handler call (`AC-3`).
- `uv run pytest tests/agent/workflow -q` passes unchanged (`AC-4`).
- `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run lint-imports` clean.

## Completion criteria
- Both wrap sites re-raise `ConversationPersistenceError` unchanged (with the side-effect warning in the execute path), the halted status write still happens at turn entry, and the existing adapter tests pass.

## Out of Scope
- The engine retry loop (document seq 01), the tool-round path (document seq 03), the new test module (document seq 04), the documentation page (document seq 06), the compensation algorithm in `scripts/agent/turn_persistence.py`, and the task status vocabulary.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and the two re-raise clauses (turn entry per D-1; execute attempt per D-2 with the warning) (`REQ-002`) | Completed | 20261225-120330 | 20261225-120450 | Cycle baseline at `c0fee9eb4`: `:275` generic wrap, `:470` attempt except, `:474-476` side-effect conversion (Plan citations re-anchored this cycle) Edited scripts/agent/workflow_engine_adapter.py: import line between the tool_audit block and the agent.workflow import; turn-entry except ConversationPersistenceError clause before the generic wrap repeating the best-effort halted write then bare raise (D-1); execute-attempt clause before the generic handler with the attempt_side_effect warning then bare raise ahead of the side-effect conversion (D-2). WorkflowHaltError/Timeout passthrough, generic wrap, side-effect conversion untouched (REQ-004). Files: scripts/agent/workflow_engine_adapter.py |
| 2 | Run `uv run lint-imports` and `uv run pytest tests/agent/workflow -q` | Completed | 20261225-120450 | 20261225-120450 | lint-imports: Contracts 10 kept, 0 broken; pytest tests/agent/workflow -q: 269 passed unchanged (AC-4, test_adapter_guards included); ruff format/check and mypy clean |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125423 | 20261225-125423 | 3e green as above. Row 3 stays In Progress until end-of-batch full run + diff-cover. Step 5-6: docs page update is document seq 06 Batch full run fallout fixed: tests/agent/test_orchestrator.py TestTurnLevelPersistenceFailureRealFlow.test_entry_prep_user_append_failure_halts_and_compensates asserted the OLD wrap behavior this change deliberately removes (REQ-002/D-1); updated to expect ConversationPersistenceError propagation with on_error.call_count == 0, compensation/history asserts kept; class docstring corrected (execute-stage cases drive the fake _RetryThenHaltEngine). tests/agent/test_orchestrator.py -q: 146 passed; ruff clean |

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
- **Requirement ID**: `REQ-002` (adapter passthrough), `REQ-004` (other halts unchanged)
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091615_sess001_persistence-failure-stage-retry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-104104
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`
