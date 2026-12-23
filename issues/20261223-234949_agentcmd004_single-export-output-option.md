# Keep one way to name the session export file

## Priority
Low

## Summary
`/session export` accepts both a positional file and `--output`, and ignores the command output port.

## Background
- `_parse_export_args` calls `--output` canonical and carries extra conflict checks for the positional form.
- `write_export` is called without `out=self._out`.

## Problem
Duplicate syntax and output that bypasses the injected port.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Keep `--output` only and pass the command's output port. Keep the `md` and `markdown` format names.

## Target Files or Areas
- `scripts/agent/commands/cmd_session.py`
- `scripts/agent/commands/command_defs_list.py`

## Required Changes
- Reject a positional output file with a usage error naming `--output`.
- Pass the output port to `write_export`.
- Update help, tests, and documents.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- A positional file is a usage error.
- Export messages go through the command output port.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/23_agent/agent_07_07_*`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
Shares `cmd_session.py` with session004 and session005.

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
- **Generated at**: 20261223-234949
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/command_defs_list.py`
