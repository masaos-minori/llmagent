## Goal
- Modify the handlers to take usage text from the definitions, raise for invalid input and unknown subcommands, and delete `_parse_positive_session_id` and both `try` blocks.

## Scope
**Release unit**: usage generation
- One file: `scripts/agent/commands/cmd_session.py`.

## Assumptions
- The purge line may gain its option names (the Issue's Constraints allow this difference).
- The `{sub} <id>` form and `/session rename <title>` render the same text as the literals they replace.
- Overlap judgment: compatible. The maintenance-job interrupt Plan (replref006) edits another method and adds other cases in the same two files; the manifest shared with the dead-config-symbols and subprocess-predicate Plans is regenerated, not hand-edited, so order does not matter.

## Design decisions
- Path B: more than three files and a new public function.
- Lookup: `command_def(name) -> CommandDef` in `command_defs_list`, raising `KeyError`; the Issue lists `command_defs.py`, but the list is in the other module and an import back would be a cycle.
- Narrowing: `parse_int_arg` with no `default` is typed `int | None`; narrow the result without a suppression comment.
- The purge `try` block is removed too: the raise still happens before `_run_maintenance_job`, so no job is registered.
- A failed `set_title` (no active session) keeps printing the rename usage, as an exception.
- Consumer scan (`rg`): `_parse_positive_session_id` has no caller outside the module; direct callers of the changed handlers are the two test modules above (`test_command_def_sync.py` calls `_cmd_jobs` with an unknown subcommand, unchanged).
- Predictable fallout check: all modules stay under 32768 B; the generated reference needs regeneration.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/commands/cmd_session.py`
### Procedure
- Replace the literals, raise, and delete the parser (`REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`; `scripts/agent/commands/cmd_session.py`).
- Run the Validation plan commands (`REQ-006`; `scripts/agent/commands/cmd_session.py`).
- Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/commands/cmd_session.py`).
### Method
- The literals have drifted.
### Details
- The literals have drifted.
- `REQ-002`: No handler or handler helper holds a hand-written usage literal.
- `REQ-003`: An unknown `/session` subcommand raises `UnknownSubcommandError` with the names taken from the definition.
- `REQ-004`: Invalid arguments raise `CommandValidationError`; the redundant `try` blocks are removed; no job is registered and no approval asked for invalid purge arguments.
- `REQ-005`: Session ids are parsed with `parse_int_arg(minimum=1)`, keep the text `Invalid session ID: must be a positive integer`, and accept the same inputs as before.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/commands`
- `uv run python tools/generate_reference_table.py --type agent_subpackages --check`; `uv run python tools/check_docs_consistency.py --domain agent`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-2` (`REQ-002`): `rg` over the three handler modules finds no literal that starts with `/session `, `/history [`, or `/jobs {` in a usage position.
- `AC-3` (`REQ-003`, `REQ-004`): Through `dispatch()`, an unknown `/session` subcommand prints every defined name, invalid arguments print `[usage]`, and no job is registered for invalid purge arguments.
- `AC-4` (`REQ-005`): `/session load abc`, `0`, and `-1` print the same invalid-id text and valid ids still load.

## Out of Scope
- Adding or removing commands, the `help` texts in the definitions, the `dispatch()` boundary, and accepted arguments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-152406 | 20261223-152406 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-152406 | 20261223-152406 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-152406 | 20261223-152406 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261223-003823_cmdref003_usage-from-command-defs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014423_cmdref003_usage-from-command-defs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-150620
- **Related target files**: `scripts/agent/commands/cmd_session.py`
