## Goal
`is_degraded` is derived from the generation at which the session was marked, so a transition clears it and a failed transition keeps it (REQ-001, REQ-002, REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/session.py`.
- Out of scope: Same-session clearing criteria, rollback or compensation logic, and the generation advancement rules.

## Assumptions
- `switch_session`, `start()`, and the `session_id` setter advance `_generation`; `restore_identity` sets it back, so a rolled-back transition makes the old mark current again.
- `clear_degraded()` stays as the same-session seam; no caller exists.
- Plan order: this Plan runs first; sessref002, sessref003 and sessref004 follow and edit the same session module, state-model document, and tests.

## Design decisions
- Replace the boolean `_degraded` by `_degraded_generation: int | None`; `is_degraded` is `_degraded_generation == _generation`.
- `turn_boundary` reads `self.is_degraded`.

## Alternatives considered
Rejected: clear the flag in each transition command (a rollback would then need extra code).

## Implementation
### Target file
`scripts/agent/session.py`

### Procedure
Change the degraded state to hold the marked generation and correct the docstrings.

### Method
Edit `scripts/agent/session.py`.

### Details
- Class attribute: `_degraded_generation: int | None = None` in place of `_degraded: bool = False`.
- `mark_degraded`: `self._degraded_generation = self._generation`.
- `clear_degraded`: `self._degraded_generation = None`.
- `is_degraded`: `return self._degraded_generation == self._generation` (never true while the value is `None`); docstring states the generation derivation.
- `turn_boundary`: `if self.is_degraded:`; keep the error text.

### Companion test files
- `tests/agent/test_agent_session.py`
  - Procedure: Add cases: mark then `switch_session` to another id and to the same id, mark then `start()`, and mark then `switch_session` followed by `restore_identity` (old session degraded again).
  - Validation: `uv run pytest tests/agent/test_agent_session.py`: pass.
- `tests/agent/test_turn_persistence.py`
  - Procedure: Add a case that `turn_boundary` raises `RuntimeError` while degraded and succeeds after a generation advance.
  - Validation: `uv run pytest tests/agent/test_turn_persistence.py`: pass.

## Compatibility considerations
The behavior of an unmarked session and of a same-generation degraded session is unchanged; `cmd_context.py` reads `is_degraded` and needs no edit.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_agent_session.py tests/agent/test_turn_persistence.py`: pass.
- `uv run mypy scripts/agent/session.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: after a successful transition `is_degraded` is false.
- `AC-2`: a degraded session cannot open a turn boundary.
- `AC-3`: after a failed transition the previous session is still degraded.

## Out of Scope
- Same-session clearing criteria, rollback or compensation logic, and the generation advancement rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-113649 | 20261223-113649 | Implemented; gates and tests/agent pass |
| 2 | Add or update tests per the companion test files | Completed | 20261223-113649 | 20261223-113649 | Implemented; gates and tests/agent pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-113649 | 20261223-113649 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-004
- **Source issue**: issues/20261223-003100_sessref001_degraded-flag-transition.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014541_sessref001_degraded-flag-transition.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-113409
- **Related target files**: `scripts/agent/session.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_turn_persistence.py`
