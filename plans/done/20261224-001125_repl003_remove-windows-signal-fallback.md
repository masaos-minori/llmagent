## Goal
- Remove the Windows console-control fallback and the test-only force-exit constructor parameter.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `cli_view.py` imports `readline` unconditionally; the fallback in `signal_handler.py` runs only when `add_signal_handler` raises `NotImplementedError` and uses the undeclared `pywin32` or `ctypes`.
- An earlier issue (replrev003) chose to keep the path with the question of Windows use open; the unconditional `readline` import was not recorded there.
- `force_exit_on_second_sigint` as a constructor parameter is passed only by tests; the configuration key is the real switch.

## Problem
About 100 lines of platform code that cannot execute in a supported deployment.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
The REPL imports `readline` unconditionally, so the Windows path cannot run; remove it and let an unsupported platform fail loudly.

## Requirements
- `REQ-001`: `SignalHandler` contains no Windows console-control code and `register` lets `NotImplementedError` propagate.
- `REQ-002`: The force exit is enabled only by `shutdown_force_exit_on_second_sigint`.
- `REQ-003`: POSIX signal behavior is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/signal_handler.py` | Modify: remove the event constants, `_dispatch_control_event`, both fallback methods, `_ctypes_callback`, the `NotImplementedError` catch and the constructor parameter, and update comments and docstrings while keeping the class summary line. | The path cannot execute and the parameter is passed only by tests. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | cli_view.py imports readline at module top; rg finds no caller of the parameter in scripts (checked in Step 2) | `tests/agent/test_signal_handler.py` | Verified |
| `pyproject.toml` | Modify: remove the mypy override for `agent.signal_handler`. | It suppresses `attr-defined` for the removed Windows attributes. | REQ-001; AC-1 | [[tool.mypy.overrides]] module agent.signal_handler (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/agent/test_signal_handler.py` | Modify: delete the ctypes fallback and control-event tests, enable force exit through the configured flag, add a `NotImplementedError` propagation test and update the module docstring. | The tested code and parameter are removed. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | TestWindowsCtypesFallback, TestWindowsControlEvents, TestForceExit (checked in Step 2) | `tests/agent/test_signal_handler.py` | Verified |
| `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` | Modify: remove the Windows close, logoff and shutdown events and the console-close wording from the shutdown bullets. | The events are no longer handled. | REQ-001; AC-1 | the Ctrl-D/exit/SIGTERM bullet and the Ctrl-C bullet (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/cli_view.py` | Unconditional readline import that makes the path unreachable. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -i -e 'windows' -e 'win32' -e 'ctypes' -e 'CTRL_' -e '_dispatch_control_event' scripts/agent/signal_handler.py` finds nothing and a test asserts that `register` raises `NotImplementedError`.
- `AC-2` (`REQ-002`): `rg 'force_exit_on_second_sigint=' scripts tests` finds nothing and the configured-flag tests pass.
- `AC-3` (`REQ-003`): The POSIX registration, interrupt and shutdown tests pass.

## Tests
- tests/agent/test_signal_handler.py

## Documentation Impact
agent_07_05 is updated. The class summary line stays, so generated references are unaffected.

## Assumptions
- The 2026-12-23 instruction supersedes the earlier replrev003 decision to keep the path.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/signal_handler.py` | Modify | Low | N/A | N/A | rsynced |
| `pyproject.toml` | Modify | Low | N/A | N/A | not applicable |
| `tests/agent/test_signal_handler.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`register` becomes a plain loop over `loop.add_signal_handler`. `_force_exit_on_second_sigint` is `configured is True`.

## Implementation steps
1. **Phase 1: Remove fallback**
   - [ ] Delete the Windows path, parameter and override. (REQ-001, REQ-002, REQ-003; `scripts/agent/signal_handler.py`, `pyproject.toml`)
2. **Phase 2: Update tests and docs**
   - [ ] Adjust tests and the shutdown text. (REQ-001, REQ-002, REQ-003; `tests/agent/test_signal_handler.py`, `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: removing the source symbols and updating their tests cannot pass validation separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit/Integration | uv run pytest tests/agent/test_signal_handler.py | all pass | Not run at plan time |
| repository | Full suite | uv run pytest | all pass | Not run at plan time |
| scripts and tests | Static | uv run ruff check scripts tests; uv run mypy; uv run lint-imports | no new findings | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A platform without loop signal handlers now fails at startup instead of running without them → **Mitigation**: Accepted: the REPL already cannot import there.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove fallback | Completed | — | 20261224-011511 |  |
| 2 | Update tests and docs | Completed | — | 20261224-011511 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003409_01_scripts_agent_signal_handler.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003409_02_pyproject.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003409_04_docs_23_agent_agent_07_05_cli-and-commands-repl-io.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234526_repl003_remove-windows-signal-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001125
- **Evidence revision**: dc7083ebf79fed6e91f145d7828402aabc59933a
- **Related target files**: `scripts/agent/signal_handler.py`, `pyproject.toml`, `tests/agent/test_signal_handler.py`, `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/signal_handler.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_signal_handler.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/signal_handler.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_signal_handler.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/signal_handler.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_signal_handler.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `pyproject.toml` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_signal_handler.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_signal_handler.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_signal_handler.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_signal_handler.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_signal_handler.py` | 2 | AC-1, AC-2, AC-3 | `tests/agent/test_signal_handler.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` | 2 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003409 -->
