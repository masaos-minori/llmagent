## Goal
Delete `MaskedArgs` (``REQ-002``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Delete `MaskedArgs`. Not in scope: the other documents of this Plan.

## Assumptions
- `enums.py` has one importer, `tests/agent/commands/test_cmd_mcp.py:1317-1319`; `MaskedArgs` has none (Plan Step 2).
- The real guard for `/mcp install` rejection is `test_invalid_subcommand_shows_usage` (`test_cmd_mcp.py:630-640`) and stays.
- Only `agent_14` and the manifest list the names; `agent_13` carries none.

## Design decisions
- Deletion only; do not re-create the enum values elsewhere.

## Alternatives considered
Replacing the enums with a registry-derived constant was rejected: `_COMMANDS` is already the single source.

## Implementation
### Target file
`scripts/agent/commands/models.py`

### Procedure
1. Delete `class MaskedArgs` (lines 20-24). 2. Keep `LatencySnapshot` and `StatsViewModel`; keep `from typing import Any` only if still used (it is not after the deletion: remove it if unused). 3. Keep the module docstring accurate.

### Method
Edit the file, then run the focused tests after each step.

### Details
`models.py:20-24`; check `rg -n "Any" scripts/agent/commands/models.py` after the edit.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands -q` (the only removed node is `test_mcp_action_no_install`)
- `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands`, `PYTHONPATH=scripts uv run lint-imports`
- `rg -n "commands\.enums|MaskedArgs" scripts tests docs registry`

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- The `/mcp` subcommand validation, merging `models.py`, `StatsViewModel` changes, new registry-derived constants.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-164149 | 20261215-164149 | Step2 clean; Files: scripts/agent/commands/models.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-164149 | 20261215-164149 |  |
| 3 | Update documentation: the generated documents of this Plan | Completed | 20261215-164149 | 20261215-164149 |  |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261214-102121_replrev003_delete-dead-command-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-114516_replrev003_delete-dead-command-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-120426
- **Related target files**: `scripts/agent/commands/models.py`
