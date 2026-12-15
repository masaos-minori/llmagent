## Goal
Finalize the old session's memory before diagnostics at a transition (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `_finalize_old_session`. Not in scope: the transition pipeline.

## Assumptions
- Owner decision of 2026-12-15 (Option A, wire the layer; quote "Episodic Memoryを本番環境で利用します") recorded in the Issue. Quote it at the top of the implemented change.
- Sequencing: lands after the embedding byte-order, SQL-constants, and project-parameter Plans so the construction passes no argument that is then deleted (Plan Dependencies).
- The legacy implementation is recoverable with `git show 34e285b12^:<path>` for `factory.py`, `session_persister.py`, `services/session_transition.py`, and `conversation_state_manager.py` (Plan Background).
- The legacy version called `persist_session_memories(snapshot)` before diagnostics; a failure only warns.

## Design decisions
- Same snapshot for both calls; the existing broad `except` stays.

## Alternatives considered
The Issue's alternatives are recorded in the Plan (Option B dormant was rejected by the owner).

## Implementation
### Target file
`scripts/agent/services/session_transition.py`

### Procedure
1. Add the companion tests first. 2. Add `await self._persister.persist_session_memories(snapshot)` before the diagnostics call.

### Method
Keep each edit small; run the named tests after each step.

### Details
Lines `session_transition.py:147-160`.

### Companion test files
- `tests/agent/services/test_session_transition.py`
  - Procedure: Add tests that memory is finalized before diagnostics from one snapshot and that a memory failure only warns.
  - Validation: `uv run pytest tests/agent/services/test_session_transition.py` passes.

## Compatibility considerations
N/A: internal wiring; the optional attribute defaults to `None`.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_agent_factory.py tests/agent/test_startup_component_init.py tests/agent/test_session_persister.py tests/agent/test_repl.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/services/test_session_transition.py`
- `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`
- `uv run pytest tests/agent tests/agent/memory`

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- The per-turn block building (injection Plan), `/stats` counters, plumbing the remaining `MemoryConfig` keys into policies (config Plan), the dedup threshold, deleting any memory module, the production-enablement calibration.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the tests first, then apply the change in this file | Completed | 20261215-144517 | 20261215-144517 | Step2 clean; Files: scripts/agent/services/session_transition.py, tests/agent/services/test_session_transition.py (memory and diagnostics each in their own try so a memory failure does not skip diagnostics) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-144517 | 20261215-144517 |  |
| 3 | Update documentation: covered by the `agent_11_01` document of this Plan | Completed | 20261215-144517 | 20261215-144517 |  |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/done/20261214-192201_memrev001_resolve-memory-layer-wiring.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-112429
- **Related target files**: `scripts/agent/services/session_transition.py`, `tests/agent/services/test_session_transition.py`
