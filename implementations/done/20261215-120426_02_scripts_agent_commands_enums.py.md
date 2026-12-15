## Goal
Delete the module (``REQ-001`, `REQ-005``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Delete the module. Not in scope: the other documents of this Plan.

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
`scripts/agent/commands/enums.py`

### Procedure
1. Verify `rg -n "commands\.enums" scripts tests` is empty after the test document. 2. Delete the file.

### Method
Edit the file, then run the focused tests after each step.

### Details
998 B; four enums.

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
| 1 | Apply the change in this file | Completed | 20261215-164149 | 20261215-164149 | Step2 clean; Files: scripts/agent/commands/enums.py (deleted); OUT-OF-SCOPE FALLOUT (plan archived, owner precedent): tools/check_docstrings_baseline.txt stale entry removed, tests/agent/commands/test_command_modules_import.py module-count floor 20 to 19 |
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
- **Requirement ID**: `REQ-001`, `REQ-005`
- **Source issue**: issues/20261214-102121_replrev003_delete-dead-command-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-114516_replrev003_delete-dead-command-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-120426
- **Related target files**: `scripts/agent/commands/enums.py`
