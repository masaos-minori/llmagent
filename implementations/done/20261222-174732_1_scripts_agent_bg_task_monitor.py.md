## Goal
Delete the dead public surface of `BgTaskMonitor` (`clear_first_failure`, `reset_consecutive_failures`, the `bg_pause_state` setter) and correct the class docstring so it names the real resume mechanism (REQ-001; REQ-002; REQ-003 and REQ-004 are no-change guards).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Adversarial check recorded in the Plan: both methods have no call site anywhere (only their definitions and one docstring mention), and no form of assignment, `setattr`, or `patch` targets `bg_pause_state`; the one test mutation is an item write through the getter (`tests/agent/test_orchestrator.py:2905`), which stays valid.
- `docs/` and the generated reference tables do not name the three members, so no docs row is needed.
- With the setter gone, `bg_pause_state` becomes a read-only property; assigning it would raise `AttributeError`, and nothing assigns it.

## Design decisions
- The docstring Note states the live contract: `on_task_done` resets the failure streak and pops the pause entry on clean completion (`on_task_done` clean-completion branch), and the paused type resumes with its next success.
- The stale history sentence about the removed `consecutive_bg_failures` property is dropped with the advertised reset API; `get_consecutive_failures(task_name)` stays named.

## Alternatives considered
- Keep one reset method as an explicit API: rejected, a second resume path invites drift (Plan Problem).

## Implementation
### Target file
`scripts/agent/bg_task_monitor.py`

### Procedure
- Delete `def clear_first_failure` and `def reset_consecutive_failures` with their docstrings.
- Delete the `@bg_pause_state.setter` block (the `def bg_pause_state(self, value ...)` that assigns `self._bg_pause_state = value`), keeping the `@property` getter.
- Replace the class docstring `Note:` paragraph (the `consecutive_bg_failures` removal note advertising `reset_consecutive_failures`) with: failure streaks and pause entries clear automatically inside `on_task_done` on clean completion; `get_consecutive_failures(task_name)` reads the streak.

### Method
- Locate each block by its text, not by line number; afterwards `rg "clear_first_failure|reset_consecutive_failures|bg_pause_state.setter" scripts` returns nothing.

### Details
- Do not touch `on_task_done`, `check_pause_state`, the getter, or `pause_on_critical_failure` handling.

## Compatibility considerations
N/A: the removed members have zero callers; the getter and live surface are unchanged.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_orchestrator_bg_failure_threshold.py tests/agent/test_orchestrator.py -q` (unchanged tests, REQ-004).
- `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` (deletions and a docstring add no uncovered executable lines).

## Completion criteria
- The three members are gone, the getter and `check_pause_state` remain, the docstring names the `on_task_done` resume, and the listed tests pass without edit (AC for REQ-001 to REQ-004).

## Out of Scope
- `on_task_done` resume logic, `pause_on_critical_failure` activation, `check_pause_state`, and the getter.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `clear_first_failure`, `reset_consecutive_failures`, and the `bg_pause_state` setter, keeping the getter | Completed | 20261222-215812 | 20261222-215812 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 2 | Rewrite the class docstring Note to name the `on_task_done` resume | Completed | 20261222-215812 | 20261222-215812 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 3 | Run the validation sequence (`rules/toolchain.md`): targeted pytest, ruff, mypy, lint-imports, fast gates, diff-cover | Completed | 20261222-215812 | 20261222-215812 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |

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
- **Requirement ID**: `REQ-001` (dead members removed), `REQ-002` (docstring names the real resume mechanism), `REQ-003` (resume and opt-in behavior unchanged), `REQ-004` (targeted tests unchanged)
- **Source issue**: issues/20261221-020101_flowrev005_dead-bg-monitor-api.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-223259_flowrev005_dead-bg-monitor-api.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-174732
- **Related target files**: `scripts/agent/bg_task_monitor.py`
