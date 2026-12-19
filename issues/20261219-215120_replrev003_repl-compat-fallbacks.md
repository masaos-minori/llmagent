# Decide whether the REPL-runtime backward-compatibility fallbacks are still required

## Priority
Medium

## Summary
Five backward-compatibility paths in the REPL runtime area exist for callers or platforms that production does not exercise: the optional `budget=None` plus `_GRACEFUL_TIMEOUT_S` fallback in `repl_input_loop.py`, the fallback constants in `resource_shutdown_coordinator.py`, the un-injected global singleton `get_input_controller()`, the Windows console control-handler path in `signal_handler.py` (pywin32 then ctypes), and the historical-lookup fallback shape in `prompt_source.py`. Decide item by item whether to delete, keep, or convert to dependency injection.

## Background
Per the memo batch, backward-compatibility-only features must be evaluated for deletion (`Explicit in code` for each path; `Confirmed by repository evidence`). `check_compat_shims.py` passes, so these are not registered shims. `pywin32` is not a declared project dependency, and production is Linux with Python 3.13 (`Confirmed by repository evidence`).

## Problem
Each path adds a branch that no production configuration takes. The Windows path is unreachable in this deployment because its dependency is not installed. The un-injected singleton prevents test isolation at the loop boundary.

## Reason for Change
Dead-branch reduction and testability; the memo's explicit request to evaluate compat-only features.

## Implementation Intent
Owner decision per item, then delete the confirmed-obsolete paths with tests, or record them as intentional contracts. For the singleton, evaluate constructor injection of `ReplInputController`.

## Target Files or Areas
- `scripts/agent/repl_input_loop.py`
- `scripts/agent/resource_shutdown_coordinator.py`
- `scripts/agent/repl_input_controller.py`
- `scripts/agent/signal_handler.py`
- `scripts/agent/prompt_source.py`

## Required Changes
- Item-by-item decision (delete / keep / inject), recorded in the plan.
- For deletions: remove the fallback branch, its constants, and its tests; for the singleton, decide whether constructor injection replaces `get_input_controller()`.

## Constraints
- Some fallbacks may be documented intentional contracts (the budget `N/A` case, the historical-lookup shape); do not delete a documented contract without owner approval.
- `signal_handler.py` behavior on non-POSIX platforms must remain safe if kept.
- The import-layer contract applies to any restructuring.

## Acceptance Criteria
- Every item has an explicit decision recorded.
- Deleted paths leave no orphan constants, imports, or tests.

## Testing Expectations
Affected module tests updated; no new behavior beyond removal of unreachable branches.

## Documentation Impact
Record each decision (delete or keep-with-reason) in the module docstrings or the corresponding docs section.

## Out of Scope
Signal handler refactor beyond the fallback decision; prompt-source behavior change.

## Dependencies
None; decision-only until implementation.

## Unresolved Questions
- Whether any deployment runs the agent on Windows — `Needs confirmation`.
- Whether the historical-lookup fallback shape is a documented contract or legacy shape — `Needs confirmation`.
- Whether the shutdown-budget `None` case is an intentional "no budget configured" contract — `Needs confirmation`.

## AI Implementation Instruction
Decision-first issue: no implementation until the owner confirms each item; then change only the confirmed items.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215120
- **Related target files**: `scripts/agent/repl_input_loop.py`, `scripts/agent/resource_shutdown_coordinator.py`, `scripts/agent/repl_input_controller.py`, `scripts/agent/signal_handler.py`, `scripts/agent/prompt_source.py`
