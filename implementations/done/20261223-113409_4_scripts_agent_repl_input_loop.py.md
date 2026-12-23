## Goal
While degraded the REPL dispatches `/session load <id>` and `/clear new` and refuses every other line (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/repl_input_loop.py`.
- Out of scope: The transition command logic and every other command.

## Assumptions
- Command names are exactly `/session load <id>` and `/clear new` (`command_defs_list.py`).
- Plan order: this Plan runs first; sessref002, sessref003 and sessref004 follow and edit the same session module, state-model document, and tests.

## Design decisions
- A small predicate on the loop decides by splitting the line; only the exact token shapes pass.

## Alternatives considered
Rejected: let all session commands through (the Plan allows exactly two).

## Implementation
### Target file
`scripts/agent/repl_input_loop.py`

### Procedure
In `_repl_loop`, refuse a line while degraded unless `_is_degraded_exit(line)`; add that predicate and update the refusal text.

### Method
Edit `scripts/agent/repl_input_loop.py`.

### Details
- `_is_degraded_exit(line)`: `parts = line.split()`; true for `parts == ["/clear", "new"]` or `len(parts) == 3 and parts[:2] == ["/session", "load"]`.
- Gate: `if ctx.session.is_degraded and not self._is_degraded_exit(line):` refuse, else `_guarded_turn`.
- `_report_degraded_refusal`: mention `/session load <id>` and `/clear new` as the ways out (message still contains `degraded`).

### Companion test files
- `tests/agent/test_repl_error_handling.py`
  - Procedure: Add a loop case: with a degraded session the two commands reach the dispatch; `/undo`, `/compact`, `/session list`, and a normal line are refused. Keep `test_degraded_session_refuses_next_turn` passing.
  - Validation: `uv run pytest tests/agent/test_repl_error_handling.py`: pass.

## Compatibility considerations
Only the degraded state is affected.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_repl_error_handling.py`: pass.
- `uv run mypy scripts/agent/repl_input_loop.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-4`: the two commands are dispatched and everything else is refused while degraded.

## Out of Scope
- The transition command logic and every other command.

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-003100_sessref001_degraded-flag-transition.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014541_sessref001_degraded-flag-transition.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-113409
- **Related target files**: `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl_error_handling.py`
