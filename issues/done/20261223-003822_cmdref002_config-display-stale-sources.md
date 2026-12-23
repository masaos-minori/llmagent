# Show the live configuration sources in /config and /stats

## Priority
Medium

## Summary
/config lists configuration files that are not loaded and re-reads agent.toml for DB paths instead of showing the running configuration.

## Background
ConfigLoader loads only agent.toml (_BASE_CONFIG_FILES), and AgentConfig already holds the built DbConfig in cfg.db.
Verification (2026-12-23, adversarial re-check): Confirmed, with scope additions.
- config/ holds no common.toml, llm.toml, rag.toml, security.toml or tools.toml; ConfigLoader.load_all() loads agent.toml only.
- rag_db_path and session_db_path are documented as [RESTART] in agent_08_01 and are not in the reload field registry, so /reload never changes ctx.cfg.db: it is the value in use.
- With cfg.db, rag_db_configured is always true (the paths are required at startup).
- docs/23_agent/agent_07_07 also says /reload "Reloads all configuration files".
- tests/agent/commands/test_agent_cmd_config.py patches db.config.build_db_config for the /stats hint test and TestPrintRagConfig, whose config-error case disappears with the disk load.

## Problem
- Explicit in code: _ConfigDisplayMixin._cmd_config() prints 'common.toml, llm.toml, rag.toml, security.toml, tools.toml, ...'; none is in config/.
- Explicit in code: the /reload help text and docstring say all config/*.toml files are reloaded.
- Explicit in code: _print_rag_config() and cmd_config_stats._get_rag_db_configured() each load agent.toml from disk and call build_db_config(), while DB paths are startup-only and cfg.db holds the values in use.
- Strongly implied by code: after an edit of agent.toml, /config shows a path the process is not using.

## Reason for Change
The command can send an operator to the wrong file or show the wrong database path.

## Implementation Intent
Print the actual base config file list from the loader and read DB paths from ctx.cfg.db. Remove the duplicated disk loads; if the rag_db_configured hint is then always true, remove the flag.

## Target Files or Areas
- scripts/agent/commands/cmd_config_display.py
- scripts/agent/commands/cmd_config_stats.py
- scripts/agent/commands/models.py
- scripts/agent/commands/command_defs_list.py
- scripts/agent/commands/cmd_config.py
- tests/agent/commands/test_agent_cmd_config.py
- docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md

## Required Changes
- Derive the printed file list from the loader's list.
- Read rag and session DB paths from ctx.cfg.db.
- Remove _get_rag_db_configured() and StatsViewModel.rag_db_configured; print the hint unconditionally.
- Correct the /reload help text, the _cmd_reload docstring and the /reload row in agent_07_07.
- Update the two patched tests and remove the config-error test.

## Constraints
Path redaction must stay.

## Acceptance Criteria
- /config names only loaded files.
- No command module calls build_db_config().

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Required: the /reload row in agent_07_07; check the /config rows in agent_07_03 and agent_07_07.

## Out of Scope
Reload behavior.

## Dependencies
Coordinate with issues/20261223-003827_cmdref007_merge-commands-models-module.md (both edit the stats view model).

## Unresolved Questions
N/A: none. Noted, out of scope: because the DB paths are not in the reload registry, /reload does not list an edited DB path as pending restart.

## AI Implementation Instruction
Display-only change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003822
- **Related target files**: scripts/agent/commands/cmd_config_display.py, scripts/agent/commands/cmd_config_stats.py, scripts/agent/commands/models.py, scripts/agent/commands/command_defs_list.py, scripts/agent/commands/cmd_config.py, tests/agent/commands/test_agent_cmd_config.py
