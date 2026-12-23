# Remove the dead reload outcome fields

## Priority
Low

## Summary
`/reload` carries a skipped list that is never filled and a source file list that is never read.

## Background
- `ConfigReloadOutcome.source_files` is assigned in `cmd_config.py` and never read; `skipped` is read there but only a test constructor writes it.

## Problem
A SKIP output block that cannot appear.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete both fields, the block, and the unused import.

## Target Files or Areas
- `scripts/agent/services/config_reload.py`
- `scripts/agent/commands/cmd_config.py`

## Required Changes
- Delete both fields and the SKIP block.
- Update the reload tests and hot-reload documents.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference to the removed fields remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/23_agent/agent_07_06_*` and `agent_08_01_*`.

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
- **Generated at**: 20261223-234946
- **Related target files**: `scripts/agent/services/config_reload.py`, `scripts/agent/commands/cmd_config.py`
