# Delete the BgTaskMonitor reset APIs that no code calls and fix the resume contract docstring

## Priority
Low

## Summary
`BgTaskMonitor.clear_first_failure`, `reset_consecutive_failures`, and the `bg_pause_state` property setter have zero call sites in `scripts/` and `tests/`, yet the class docstring advertises `reset_consecutive_failures` as the API. The real resume mechanism is internal to `on_task_done`. Delete the unused surface and correct the docstring.

## Background
`rg` over `scripts/` and `tests/` finds only the definitions and the docstring mention (`scripts/agent/bg_task_monitor.py` docstring lists `reset_consecutive_failures(task_name)` as API). `bg_pause_state` is read by tests but never assigned from outside. Actual reset/resume work happens inside `on_task_done` (clean completion resets the streak and pops the pause entry) — the mechanism `bgmonitor001` wired. Precedent: `issues/done/20261214-135108_flowrev008_delete-test-only-query.md` deleted a test-only helper for the same reason.

## Problem
The docstring directs maintainers to an API nobody calls, while the behavior that actually resumes tasks is undocumented on that surface; a future maintainer "fixing" resume by calling the dead methods would add a second resume path.

## Reason for Change
Dead public surface on a monitoring class actively used by the orchestrator is exactly the drift class this repository already deletes (flowrev008), and here the dead surface also mis-describes the live contract.

## Implementation Intent
Delete `clear_first_failure`, `reset_consecutive_failures`, and the `bg_pause_state` setter; state in the class docstring that resume happens automatically in `on_task_done` on clean completion. If an operator-facing reset is planned, wire it and its test instead, and record that decision in the commit.

## Target Files or Areas
- `scripts/agent/bg_task_monitor.py`
- `tests/agent/test_orchestrator_bg_failure_threshold.py` (reads only the getter today)

## Required Changes
- Removal (or wired use) of the three surfaces.
- Docstring names the internal resume mechanism.

## Constraints
- `on_task_done` behavior unchanged (bgmonitor001's resume path).
- `pause_on_critical_failure` opt-in semantics unchanged.

## Acceptance Criteria
- `rg` for the three names returns no matches beyond intentional test seams.
- Bg-failure-threshold tests pass.

## Testing Expectations
Targeted pytest on `tests/agent/test_orchestrator_bg_failure_threshold.py`. No full-suite run.

## Documentation Impact
If workflow-observability documentation names the resume contract, align it with the `on_task_done` behavior. No new content.

## Out of Scope
The pause dormancy design itself (bgmonitor001, settled); whether `pause_on_critical_failure` should gain config activation (tracked there).

## Dependencies
- `issues/done/20261214-135108_flowrev008_delete-test-only-query.md` (landed) — deletion precedent.
- `issues/done/20261026-225036_bgmonitor001_reset-background-failure-pause.md` (landed) — the wired resume mechanism the docstring must name.

## Unresolved Questions
- None blocking. The `pause_on_critical_failure` config-activation question belongs to the bgmonitor001 follow-up, not this issue.

## AI Implementation Instruction
Delete the three members and their docstring advertisement; if the class then has no external pause mutation need, also drop the property setter. No behavior changes.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-020101
- **Related target files**: `scripts/agent/bg_task_monitor.py`, `tests/agent/test_orchestrator_bg_failure_threshold.py`
