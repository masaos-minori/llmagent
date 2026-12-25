## Goal
- Make `scripts/agent/workflow/workflow_engine.py` treat `ConversationPersistenceError` as terminal in the stage retry loop: never retry a stage that raised it, whatever `retry_on` contains (`REQ-001`), while every other failure keeps its retry/halt behavior (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified this cycle at HEAD `c0fee9eb4`: `_run_stage_with_retry` def at `scripts/agent/workflow/workflow_engine.py:271`, `except WorkflowHaltError:` at `:291`, `except Exception as exc:` (retry/halt catch-all) at `:294` — the Plan's `:294` anchor is still content-valid.
- `ConversationPersistenceError` is defined at `scripts/agent/turn_persistence.py:68` (`class ConversationPersistenceError(Exception)`) and is not currently imported or caught anywhere in `workflow_engine.py`, `workflow_engine_adapter.py`, or `tool_runner.py` (`rg` this cycle) — the Plan's premise holds; the change is not yet implemented anywhere.
- Import-cycle check: the engine imports the class from `agent.turn_persistence`, which imports nothing from `agent.workflow` (Plan Design; `lint-imports` 10 kept at plan time). The implementation MUST re-run `uv run lint-imports` to confirm.
- Not gated: `tools/compute_plan_dependency_order.py` reports no blocking item for this Plan.
- File size: `workflow_engine.py` is under the 32768 B module gate (18810 B at plan time; Plan Predictable fallout).

## Design decisions
- Plan Design (Engine): add `except ConversationPersistenceError: raise` next to the existing `except WorkflowHaltError: raise` clause (Design: `run()` then writes `failed` once, and `_call_stage` still records the attempt with kind `exception`). Rejected alternatives: a new `retry_on` setting or a shared terminal-error base class (Issue forbids new settings).

## Alternatives considered
- Classifying the error out of `retry_on` via settings — rejected per the Plan (`config/workflows/default.json` retry values are out of scope).

## Implementation
### Target file
`scripts/agent/workflow/workflow_engine.py`

### Procedure
1. Add a runtime import `from agent.turn_persistence import ConversationPersistenceError` into the `agent.` import group: after `from agent.tool_preparation import ReplayDirective` (`:22`) and before `from agent.workflow.models import (` (`:23`), the isort-alphabetical slot (verified import layout this cycle).
2. In `_run_stage_with_retry` (def `:271`), insert two lines — `except ConversationPersistenceError:` and `raise` — between the `except WorkflowHaltError:` clause (`:291`) and the `except Exception as exc:` catch-all (`:294`), so the persistence error re-raises before the retry classification runs (`REQ-001`).
3. Do not touch the `except Exception as exc:` branch, the attempt recording in `_call_stage`, or the `run()` status writes: retry and halt behavior for every other failure stays as it is (`REQ-004`).

### Method
- Two small Edit insertions (one import line, one two-line clause). No signature or schema change (Plan Consumer scan).

### Details
- The clause order matters: `ConversationPersistenceError` subclasses `Exception`, so it must be caught before the generic handler to skip retry classification.

## Compatibility considerations
- Operators see a new raise path reaching `Orchestrator._execute_turn`'s existing `except ConversationPersistenceError` branch (`scripts/agent/orchestrator.py`, Plan Reference Files); documents are updated by document seq 06.
- Existing `tests/agent/workflow/` behavior for LLM/timeout/other exceptions is unchanged (`AC-4`); a non-persistence `RuntimeError` must still retry three times per `config/workflows/default.json` (`retry_on` `exception`, three attempts).

## Security considerations
- N/A: error-classification control flow only.

## Rollback considerations
- Revert the two inserted lines (single commit); the pre-change retry behavior returns.

## Validation plan
- New regression test `tests/agent/workflow/test_persistence_failure_terminal.py` (document seq 04) proves: execute-stage write failure calls the LLM exactly once and records one execute attempt (`AC-1`), and a `RuntimeError` still retries three times (`REQ-004`).
- `uv run pytest tests/agent/workflow -q` passes unchanged (`AC-4`).
- `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run lint-imports` clean (Plan Validation plan).

## Completion criteria
- `_run_stage_with_retry` re-raises `ConversationPersistenceError` before the generic classification, the import resolves, all existing `tests/agent/workflow/` tests pass, and the new terminal tests pass.

## Out of Scope
- The adapter wrap sites (document seq 02), the tool-round path (document seq 03), the new test module (document seq 04), the documentation page (document seq 06), retry policy values, and the compensation algorithm in `scripts/agent/turn_persistence.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and the `except ConversationPersistenceError: raise` clause in `_run_stage_with_retry` (`REQ-001`) | Completed | 20261225-120210 | 20261225-120301 | Cycle baseline at `c0fee9eb4`: def `:271`, `except WorkflowHaltError` `:291`, `except Exception` `:294` Edited scripts/agent/workflow/workflow_engine.py: import line at the agent. group slot after ReplayDirective; except ConversationPersistenceError: raise inserted between the WorkflowHaltError clause and the Exception catch-all in _run_stage_with_retry. Exception branch, _call_stage attempt recording, run() status writes untouched (REQ-004). Files: scripts/agent/workflow/workflow_engine.py |
| 2 | Run `uv run lint-imports` and `uv run pytest tests/agent/workflow -q` | Completed | 20261225-120301 | 20261225-120301 | lint-imports: Contracts 10 kept, 0 broken; pytest tests/agent/workflow -q: 269 passed unchanged (AC-4); ruff format/check and mypy clean on the changed file |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125423 | 20261225-125423 | 3e: ruff/mypy/lint-imports green as above. Row 3 stays In Progress until end-of-batch full run + diff-cover (scripts/ change). Step 5-6: docs page update is this Plan's document seq 06; no additional docs/00_index.md mapping needed |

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
- **Requirement ID**: `REQ-001` (no retry on persistence error), `REQ-004` (other failures unchanged)
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091615_sess001_persistence-failure-stage-retry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-104104
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`
