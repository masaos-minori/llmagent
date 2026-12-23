## Goal
- Modify: reword the `/reload` help string.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/commands/command_defs_list.py`.

## Assumptions
- The public accessor in `config_loader.py`, which the Issue's file list omits, is the way to derive the list without importing a private name.
- Overlaps are compatible: cmdref003 adds a lookup function elsewhere in `command_defs_list.py`; memref004 only reads `cmd_config_stats.py`.

## Design decisions
- Path B (eight files). `base_config_files()` is a read-only public function; no behavior change to `load_all`. Consumer scan: `rag_db_configured` and `_get_rag_db_configured` are used only in `cmd_config_stats.py`, `models.py` and the hint test; `_print_rag_config` is called only by `_cmd_config`. Architecture: `agent` to `shared` import is allowed; the `db.config` lazy import disappears from both command modules. Operational: none. Fallout check: files shrink or grow by a few lines; no pinned help text was found. The DB paths not being listed as pending restart by `/reload` stays as the Issue records, out of scope.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/commands/command_defs_list.py`
### Procedure
- Reword the help in `scripts/agent/commands/command_defs_list.py` (REQ-004)
### Method
- Only `agent.toml` is reloaded.
### Details
- Only `agent.toml` is reloaded.
- `REQ-004`: The `/reload` help, the `_cmd_reload` docstring and the `/reload` row name `agent.toml` instead of all configuration files.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_config.py -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`
- `rg -n 'build_db_config|rag_db_configured' scripts/agent/commands`
- `rg -n 'config/\*\.toml|all configuration files' scripts/agent/commands docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

## Completion criteria
- `AC-4` (REQ-004): `rg -n 'config/\*\.toml|all configuration files' scripts/agent/commands docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` returns nothing.

## Out of Scope
- Reload behavior, including the absence of DB paths from the reload field registry; the commands/models module merge.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-152925 | 20261223-152925 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-152925 | 20261223-152925 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-152925 | 20261223-152925 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261223-003822_cmdref002_config-display-stale-sources.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021424_cmdref002_config-display-stale-sources.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151215
- **Related target files**: `scripts/agent/commands/command_defs_list.py`
