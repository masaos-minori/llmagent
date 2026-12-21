## Goal
- Give `parse_int_arg` two `@overload` signatures: `int` when the call passes an `int` default, `int | None` otherwise (REQ-001), so call sites with a default no longer need an `assert` to narrow. The implementation body and runtime behavior are unchanged (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the signature of `parse_int_arg` in `scripts/agent/commands/utils.py` (typing only).
- Plan: `plans/20261221-095448_cmdrev004_command-assert-narrowing.md`, row 1.

## Assumptions
- Order: implement this document first; the two handler documents delete asserts that only type-check after the overloads exist (`implementations/20261221-103552_02_scripts_agent_commands_cmd_context.py.md`, `implementations/20261221-103552_03_scripts_agent_commands_cmd_session.py.md`).
- A scratch mypy check in the Plan accepted the overloads with the repository configuration; the precedent is `get_non_negative_number` in `scripts/shared/config_utils.py` (two overloads over one implementation).
- Non-blocking caveat (Plan UNK-01): mypy on the real files may differ from the scratch file. Run `uv run mypy scripts/agent/commands` after editing; fall back to the explicit `if value is None` form only if mypy rejects the overloads.
- Compatible overlap: the cmdrev001 Plan adds `DbSessionOps.parse_purge_args`, a caller without a default, which resolves to the `int | None` overload; the cmdrev004 and cmdrev001 edits are in different files and regions.
- `parse_int_arg` has four production call sites (`cmd_context.py`, `cmd_session.py`, and two in `db_session_ops.py`); the two without a default keep `int | None`.

## Design decisions
- Overload 1: `default: int` (required keyword), returns `int`. Overload 2: `default: None = None`, returns `int | None`. Both keep `raw: str | bool | None` and the keyword-only `usage`, `minimum`, `maximum`.
- The implementation signature stays as it is (`default: int | None = None`, `-> int | None`).

## Alternatives considered
- Replacing each assert with an explicit `if value is None: ...; return` was rejected in the Plan: it adds dead branches to two handlers and leaves the signature pushing the obligation to future callers.

## Implementation
### Target file
`scripts/agent/commands/utils.py`

### Procedure
1. Add `from typing import overload` to the imports (new import of `overload`).
2. Above the existing `parse_int_arg`, add the two `@overload`-decorated signatures with `...` bodies, in the order: with an `int` default first, then without a default.
3. Leave the implementation, its docstring, and its body untouched.

### Method
- Check with `uv run mypy scripts/agent/commands/utils.py` and then `uv run mypy scripts/agent/commands`.

### Details
- Do not add a `type: ignore`; do not change the exception raised or the bounds handling.

## Compatibility considerations
N/A: typing-only change; runtime behavior and the user-visible validation output are unchanged.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands/test_command_arg_parsing.py -q`
- `uv run mypy scripts/agent/commands`
- `uv run ruff check scripts/agent/commands/utils.py`

## Completion criteria
- mypy reports no error for `scripts/agent/commands` and `tests/agent/commands/test_command_arg_parsing.py` still passes.
- `rg -n "@overload" scripts/agent/commands/utils.py` shows exactly two.

## Out of Scope
- A repo-wide assert inventory, the CI bandit severity floor, `parse_int_arg` runtime behavior, and the other `parse_int_arg` callers (they pass no default and keep `int | None`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two `@overload` signatures to `parse_int_arg` | Completed | 20261221-193000 | 20261221-195000 | Changed: scripts/agent/commands/utils.py; two overloads added above parse_int_arg; the file was reformatted by ruff format (the '...'-body signatures join to single lines), accepted as the repository formatter; citations re-verified at HEAD 31d0d6df0 before implementation (no shifts, freshness exit 1). Gate note: the reference-table drift gate forced regeneration of registry/manifests/agent_api.yaml and docs/23_agent/agent_14_reference-api-subpackages-generated.md (unplanned fallout, committed); generator lists each overload as an entry. |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-193000 | 20261221-195000 | Gates Pass; mypy clean on scripts/agent/commands; rg -n @overload shows exactly two; targeted 46 passed; batch-end full suite 20302 passed / 1 failed fixed by the forced manifest regeneration, diff coverage 100% |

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
- **Requirement ID**: `REQ-001` (two overloads, implementation unchanged), `REQ-003` (mypy clean, no new `type: ignore`)
- **Source issue**: issues/20261221-031938_cmdrev004_command-assert-narrowing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095448_cmdrev004_command-assert-narrowing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-103552
- **Related target files**: `scripts/agent/commands/utils.py`
