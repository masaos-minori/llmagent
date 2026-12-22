## Goal
Make `CLIView.stop_spinner` clear the line only when a spinner was live (`REQ-001`: no per-token blanking) and read the shared width (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Step 3a finding (recorded in the Plan): the guard keys on `not self._spinner_task.done()` and `_spinner_task` is never reset, so calls inside the `0.1 s` window after a stop still clear; this is accepted and not changed here (Plan Assumptions).
- Depends on seq 01: `PROGRESS_CLEAR_WIDTH` must exist in `agent.output_port` first.

## Design decisions
- Move the clear print inside the existing `if self._spinner_task is not None and not self._spinner_task.done():` branch of `stop_spinner`.
- Read `PROGRESS_CLEAR_WIDTH` instead of the literal `40`; extend the existing `from agent.output_port import CliOutputPort, OutputPort` import.

## Alternatives considered
N/A: the Plan's Assumptions record the chosen approach and the rejected width values; no further alternative applies at file level.

## Implementation
### Target file
`scripts/agent/cli_view.py`

### Procedure
- Import `PROGRESS_CLEAR_WIDTH` from `agent.output_port` on the existing import line.
- In `stop_spinner`, indent `print("\r" + " " * 40 + "\r", end="", flush=True)` into the guarded branch and replace `40` with `PROGRESS_CLEAR_WIDTH`.
- Update the `stop_spinner` docstring to say it clears the line only when a spinner was running.

### Method
- Edit `CLIView.stop_spinner` (`scripts/agent/cli_view.py:131-136`); callers `write_token`, `write_progress`, `start_spinner`, and the `on_llm_wait_end` callback at `scripts/agent/startup_component_init.py:126` are not edited.

### Details
- Do not reset `_spinner_task` to `None` (rejected in the Plan: it would change the `>= 3` pin in `test_stop_spinner_is_idempotent`).

### Companion test files
- `tests/test_cli_view.py`
  - Procedure: add a test that writes a token with no spinner started and asserts the captured output equals the token only (no blanking bytes); add an async test that starts the spinner, calls `write_token` once and asserts exactly one clear sequence, then awaits `asyncio.sleep(0.15)`, writes a second token and asserts no further clear.
  - Validation: `uv run pytest tests/test_cli_view.py -q`; `test_clear_progress` (`>= 32`) and `test_stop_spinner_is_idempotent` (`count("\r") >= 3`) stay green.

## Compatibility considerations
N/A: no public symbol is renamed or removed; the only visible change is the emitted blanking width and the absence of a clear when no spinner was live (Plan Risks).

## Security considerations
N/A: terminal output only; no input, path, or trust boundary is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/test_cli_view.py tests/test_output_port.py -q`
- `uv run ruff check` and the fast gates of `rules/toolchain.md` for the changed files; diff-scoped coverage `--fail-under=90` per `rules/toolchain.md`.

## Completion criteria
- With no spinner active, `write_token` emits only the token.
- With the spinner active, the first stop emits exactly one clear; after the task exits, tokens emit none.
- No literal `40` remains in `stop_spinner`.

## Out of Scope
- `scripts/agent/output_port.py` (seq 01), spinner glyphs, progress text, deploy (user decision).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Guard the clear and read the shared width in `stop_spinner` | Completed | 20261222-114334 | 20261222-114334 | Files: scripts/agent/output_port.py scripts/agent/cli_view.py tests/test_output_port.py tests/test_cli_view.py; targeted 5171 passed; full suite 20277 passed |
| 2 | Add the no-spinner and active-spinner byte-capture tests | Completed | 20261222-114334 | 20261222-114334 | Files: scripts/agent/output_port.py scripts/agent/cli_view.py tests/test_output_port.py tests/test_cli_view.py; targeted 5171 passed; full suite 20277 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-114334 | 20261222-114334 | Files: scripts/agent/output_port.py scripts/agent/cli_view.py tests/test_output_port.py tests/test_cli_view.py; targeted 5171 passed; full suite 20277 passed |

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
- **Requirement ID**: `REQ-001` (clear only when live), `REQ-002` (shared width), `REQ-003` (byte-capture tests)
- **Source issue**: issues/20261221-010538_replrev001_spinner-clear-per-token.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095013_replrev001_spinner-clear-per-token.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-101045
- **Related target files**: `scripts/agent/cli_view.py`, `tests/test_cli_view.py`
