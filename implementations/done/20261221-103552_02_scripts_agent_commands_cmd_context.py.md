## Goal
- Delete `assert n is not None` in `_cmd_history`; with the new overload `n` is typed `int` (REQ-002) and the `/history` validation output is unchanged (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one line in `_cmd_history` of `scripts/agent/commands/cmd_context.py`.
- Plan: `plans/20261221-095448_cmdrev004_command-assert-narrowing.md`, row 2.

## Assumptions
- Order: implement after the `utils.py` document of this Plan (`implementations/20261221-103552_01_scripts_agent_commands_utils.py.md`); without the overload mypy reports `int | None` for `n` and the deletion fails type checking.
- The call passes `default=5`, so it resolves to the `int` overload; the `except CommandValidationError` branch returns before the assert point.
- Compatible overlap: no other Plan edits this module in this region.

## Design decisions
- Delete only the assert line; the surrounding validation and slicing stay.

## Alternatives considered
- Replacing each assert with an explicit `if value is None: ...; return` was rejected in the Plan: it adds dead branches to two handlers and leaves the signature pushing the obligation to future callers.

## Implementation
### Target file
`scripts/agent/commands/cmd_context.py`

### Procedure
1. Delete the line `assert n is not None` that follows the `except CommandValidationError` block in `_cmd_history`.

### Method
- Locate it with `rg -n "assert n is not None" scripts/agent/commands/cmd_context.py`; afterwards `rg -n "^\s+assert " scripts/agent/commands/*.py` must return nothing.

### Details
- Do not change the `parse_int_arg` call or the output code.

## Compatibility considerations
N/A: typing-only change; runtime behavior and the user-visible validation output are unchanged.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands/test_command_arg_parsing.py -q`
- `uv run mypy scripts/agent/commands`
- `uv run bandit -q -r scripts/agent/commands -c pyproject.toml`

## Completion criteria
- No `assert` remains in `scripts/agent/commands/*.py`, mypy is clean, and bandit reports no B101 for `scripts/agent/commands`.

## Out of Scope
- A repo-wide assert inventory, the CI bandit severity floor, `parse_int_arg` runtime behavior, and the other `parse_int_arg` callers (they pass no default and keep `int | None`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `assert n is not None` | Completed | 20261221-193000 | 20261221-195000 | Changed: scripts/agent/commands/cmd_context.py; assert deleted at the text-located line (was 191 at HEAD 31d0d6df0 where the citation was re-verified); call passes default=5 |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-193000 | 20261221-195000 | Gates Pass; assert scan over scripts/agent/commands is empty, bandit reports no B101, mypy clean; 46 passed; batch-end full suite 20303 passed after the forced regeneration, diff coverage 100% |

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
- **Requirement ID**: `REQ-002` (no `assert` in the handler), `REQ-004` (validation output unchanged)
- **Source issue**: issues/20261221-031938_cmdrev004_command-assert-narrowing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095448_cmdrev004_command-assert-narrowing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-103552
- **Related target files**: `scripts/agent/commands/cmd_context.py`
