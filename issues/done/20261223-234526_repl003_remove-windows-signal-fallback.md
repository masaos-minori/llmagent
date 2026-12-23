# Remove the Windows console signal fallback

## Priority
Low

## Summary
The REPL cannot import on standard Windows, so the Windows-only signal path cannot run.

## Background
- `cli_view.py` imports `readline` unconditionally; the fallback in `signal_handler.py` runs only when `add_signal_handler` raises `NotImplementedError` and uses the undeclared `pywin32` or `ctypes`.
- An earlier issue (replrev003) chose to keep the path with the question of Windows use open; the unconditional `readline` import was not recorded there.
- `force_exit_on_second_sigint` as a constructor parameter is passed only by tests; the configuration key is the real switch.

## Problem
About 100 lines of platform code that cannot execute in a supported deployment.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the Windows fallback and the test-only constructor parameter. The owner's 2026-12-23 instruction to delete unused features supersedes the earlier keep.

## Target Files or Areas
- `scripts/agent/signal_handler.py`
- `pyproject.toml`

## Required Changes
- Remove the fallback functions and constants.
- Remove the mypy `attr-defined` override for `agent.signal_handler`, which exists for the Windows attributes.
- Make `NotImplementedError` a clear failure or log, not silent.
- Update tests and the shutdown-event sentence in the docs.

## Constraints
- POSIX signal behavior must be unchanged.

## Acceptance Criteria
- No Windows-specific symbol remains in the module.
- POSIX shutdown tests pass.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/23_agent/agent_07_05_*`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-234526
- **Related target files**: `scripts/agent/signal_handler.py`
