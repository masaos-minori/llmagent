## Goal
- Modify `parse_purge_args` to take the purge usage line from the definition.

## Scope
**Release unit**: usage generation
- One file: `scripts/agent/commands/db_session_ops.py`.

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
`scripts/agent/commands/db_session_ops.py`
### Procedure
- Update the purge usage (`REQ-002`; `scripts/agent/commands/db_session_ops.py`).
### Method
- It passes the abbreviated literal.
### Details
- It passes the abbreviated literal.
- `REQ-002`: No handler or handler helper holds a hand-written usage literal.

### Companion test files
- `tests/agent/commands/test_agent_cmd_session.py`
  - Procedure: Change the direct-call cases to expect the exceptions and add the unknown-subcommand listing case.
  - Validation: `uv run pytest tests/agent/commands/test_agent_cmd_session.py` passes.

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261223-003823_cmdref003_usage-from-command-defs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014423_cmdref003_usage-from-command-defs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-150620
- **Related target files**: `scripts/agent/commands/db_session_ops.py`, `tests/agent/commands/test_agent_cmd_session.py`
