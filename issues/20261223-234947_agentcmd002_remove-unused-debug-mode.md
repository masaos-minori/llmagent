# Remove the debug mode flag that nothing consumes

## Priority
Low

## Summary
Bare `/debug` toggles a flag whose only effect is a row in `/stats`.

## Background
- `debug_mode` is toggled in `cmd_debug.py` and shown in `cmd_config_stats.py`; nothing else reads it.
- An earlier plan (cmdrev002) kept it and recorded removal as pending owner confirmation.

## Problem
A user-visible switch with no effect.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the flag, the toggle, and the stats row; keep the verbosity subcommands and make bare `/debug` print usage. The owner's 2026-12-23 instruction to remove unused features is the confirmation.

## Target Files or Areas
- `scripts/agent/context.py`
- `scripts/agent/commands/cmd_debug.py`
- `scripts/agent/commands/cmd_config_stats.py`

## Required Changes
- Delete the flag, toggle, and stats row.
- Print usage for bare `/debug` and update its help text.
- Update tests and documents.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No `debug_mode` reference remains.
- `/debug verbose` and `/debug normal` work as before.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/23_agent/agent_07_*` command pages.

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
- **Generated at**: 20261223-234947
- **Related target files**: `scripts/agent/context.py`, `scripts/agent/commands/cmd_debug.py`, `scripts/agent/commands/cmd_config_stats.py`
