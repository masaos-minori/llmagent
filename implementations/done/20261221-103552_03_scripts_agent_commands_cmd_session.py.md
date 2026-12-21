## Goal
- Delete `assert limit is not None` in `_session_list`; with the new overload `limit` is typed `int` (REQ-002) and the `/session list` validation output is unchanged (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one line in `_session_list` of `scripts/agent/commands/cmd_session.py`.
- Plan: `plans/20261221-095448_cmdrev004_command-assert-narrowing.md`, row 3.

## Assumptions
- Order: implement after the `utils.py` document of this Plan (`implementations/20261221-103552_01_scripts_agent_commands_utils.py.md`).
- Compatible overlaps (other Plans also target this file): the cmdrev001 Plan edits the purge dispatch entry and adds a coroutine; the cmdrev006 Plan edits `_db_session_stats` and its import. This document edits only `_session_list`. Line numbers shift after those edits; locate the assert by text.
- The call passes `default=20`, so it resolves to the `int` overload.

## Design decisions
- Delete only the assert line; keep the `list_sessions(limit)` call.

## Alternatives considered
- Replacing each assert with an explicit `if value is None: ...; return` was rejected in the Plan: it adds dead branches to two handlers and leaves the signature pushing the obligation to future callers.

## Implementation
### Target file
`scripts/agent/commands/cmd_session.py`

### Procedure
1. Delete the line `assert limit is not None` that follows the `except CommandValidationError` block in `_session_list`.

### Method
- Locate it with `rg -n "assert limit is not None" scripts/agent/commands/cmd_session.py`.

### Details
- Do not change the `parse_int_arg` call, the title truncation constants, or the table output.

## Compatibility considerations
N/A: typing-only change; runtime behavior and the user-visible validation output are unchanged.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -k list -q`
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
| 1 | Delete `assert limit is not None` | Completed | 20261221-193000 | 20261221-195000 | Changed: scripts/agent/commands/cmd_session.py; assert deleted by text (was 114 at HEAD 31d0d6df0); call passes default=20; line numbers had shifted from the cmdrev001 landing, text lookup used as the document states |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-193000 | 20261221-195000 | Gates Pass; no assert remains in scripts/agent/commands/*.py, bandit clean, mypy clean; 46 passed; batch-end full suite 20303 passed, diff coverage 100% |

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
- **Related target files**: `scripts/agent/commands/cmd_session.py`
