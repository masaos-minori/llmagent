## Goal
- `/config`, `/stats` and the `/reload` text report the configuration the running process actually loads and uses.

## Priority
Medium

## Scope
- **In-Scope**: The config file list and DB paths shown by `/config`, the `/stats` DB hint and its view-model field, the `/reload` help, docstring and doc row, and a public accessor for the loader's base file list.
- **Out-of-Scope**: Reload behavior, including the absence of DB paths from the reload field registry; the commands/models module merge.
- **Dependencies**: N/A: none. The cmdref007 module merge edits the same view model and follows this Plan.

## Background
- `ConfigLoader` loads only `agent.toml` (`_BASE_CONFIG_FILES`), and `AgentConfig` already holds the built `DbConfig` in `cfg.db`.
- DB paths are startup-only and absent from the reload field registry, so `ctx.cfg.db` is the value in use.

## Problem
- `_cmd_config()` prints `common.toml, llm.toml, rag.toml, security.toml, tools.toml`; none exists in `config/`.
- `/reload` help and docstring say all `config/*.toml` files are reloaded.
- `_print_rag_config()` and `_get_rag_db_configured()` re-read `agent.toml` from disk, so after an edit `/config` can show a path the process is not using.

## Reason for Change
The commands can send an operator to the wrong file or show the wrong database path.

## Implementation Intent
Print the loader's base file list, read DB paths from `ctx.cfg.db`, remove the disk loads and the then constant `rag_db_configured` flag, and correct the `/reload` text.

## Requirements
- `REQ-001`: `/config` prints the resolved config directory with exactly the loader's base file list, obtained through a public accessor.
- `REQ-002`: `/config` prints `rag_db_path` and `session_db_path` from `ctx.cfg.db`, redacted as logical identifiers.
- `REQ-003`: `_get_rag_db_configured` and `StatsViewModel.rag_db_configured` are removed, the `/stats` hint prints unconditionally, and no command module calls `build_db_config`.
- `REQ-004`: The `/reload` help, the `_cmd_reload` docstring and the `/reload` row name `agent.toml` instead of all configuration files.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/config_loader.py` | Modify: add a public `base_config_files()` accessor returning `_BASE_CONFIG_FILES`. | The list is private and commands must not import it. | REQ-001 / AC-1 | `_BASE_CONFIG_FILES: tuple[str, ...] = ("agent.toml",)` used by `load_all` (checked in Step 3). | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `scripts/agent/commands/cmd_config_display.py` | Modify: build the file line from `base_config_files()` and print the DB paths from `ctx.cfg.db`. | It prints nonexistent files and re-reads the config. | REQ-001, REQ-002 / AC-1, AC-2 | `_cmd_config` literal file list; `_print_rag_config` calls `build_db_config(ConfigLoader().load("agent.toml"))` (checked in Step 2). | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `scripts/agent/commands/cmd_config_stats.py` | Modify: delete `_get_rag_db_configured` and print the hint unconditionally. | The flag is always true once startup has validated the DB paths. | REQ-003 / AC-3 | `_get_rag_db_configured` and `if stats.rag_db_configured:` (checked in Step 2). | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `scripts/agent/commands/models.py` | Modify: remove the `rag_db_configured` field. | It has no remaining reader. | REQ-003 / AC-3 | `rag_db_configured: bool = False` on `StatsViewModel` (checked in Step 3). | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Modify: reword the `/reload` help string. | Only `agent.toml` is reloaded. | REQ-004 / AC-4 | `help="Reload all config/*.toml files and apply runtime-configurable parameters"` (checked in Step 2). | `tests/agent/commands/test_command_defs.py` | Verified |
| `scripts/agent/commands/cmd_config.py` | Modify: reword the `_cmd_reload` docstring. | Same stale claim. | REQ-004 / AC-4 | `"""Reload all config/*.toml files ...` in `_cmd_reload` (checked in Step 2). | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify: drop the `build_db_config` patches and the config-error test, feed DB paths through `ctx.cfg.db`, and add a file-list test. | They depend on the disk load. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `patch("db.config.build_db_config")` in the hint test and `TestPrintRagConfig` (checked in Step 2). | itself | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify: correct the `/reload` row. | It says all configuration files are reloaded. | REQ-004 / AC-4 | Row `| `/reload` | ... | Reloads all configuration files` (checked in Step 3). | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | The `/config` and `/reload` rows stay accurate. | REQ-004 |
| `scripts/agent/config_builders.py` | `resolved_config_dir` and the built `cfg.db`. | REQ-001, REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): `/config` output names `agent.toml` and none of `common.toml`, `llm.toml`, `rag.toml`, `security.toml`, `tools.toml`.
- `AC-2` (REQ-002): `/config` shows the logical identifiers of the `ctx.cfg.db` paths without reading `agent.toml`.
- `AC-3` (REQ-003): `rg -n 'build_db_config|rag_db_configured' scripts/agent/commands` returns nothing and `/stats` prints the hint.
- `AC-4` (REQ-004): `rg -n 'config/\*\.toml|all configuration files' scripts/agent/commands docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` returns nothing.

## Tests
- `REQ-001`: a `_cmd_config` output test.
- `REQ-002`: rewrite the DB path test to set `ctx.cfg.db`.
- `REQ-003`: the existing hint test without the patch.

## Documentation Impact
Update `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` (`/reload` row, REQ-004).

## Assumptions
- The public accessor in `config_loader.py`, which the Issue's file list omits, is the way to derive the list without importing a private name.
- Overlaps are compatible: cmdref003 adds a lookup function elsewhere in `command_defs_list.py`; memref004 only reads `cmd_config_stats.py`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/config_loader.py` | Modify | Low | 1 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_display.py` | Modify | Low | 6 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Low | 8 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/models.py` | Modify | Low | 3 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/command_defs_list.py` | Modify | Low | 9 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config.py` | Modify | Low | 3 | High (87% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (eight files). `base_config_files()` is a read-only public function; no behavior change to `load_all`. Consumer scan: `rag_db_configured` and `_get_rag_db_configured` are used only in `cmd_config_stats.py`, `models.py` and the hint test; `_print_rag_config` is called only by `_cmd_config`. Architecture: `agent` to `shared` import is allowed; the `db.config` lazy import disappears from both command modules. Operational: none. Fallout check: files shrink or grow by a few lines; no pinned help text was found. The DB paths not being listed as pending restart by `/reload` stays as the Issue records, out of scope.

## Implementation steps
1. **Phase 1: Add the accessor and fix the displays**
   - [ ] Add `base_config_files()` in `scripts/shared/config_loader.py` (REQ-001)
   - [ ] Replace the file literal and the disk load in `scripts/agent/commands/cmd_config_display.py` (REQ-001, REQ-002)
   - [ ] Delete the flag helper in `scripts/agent/commands/cmd_config_stats.py` (REQ-003)
   - [ ] Remove the field in `scripts/agent/commands/models.py` (REQ-003)
2. **Phase 2: Correct the reload text**
   - [ ] Reword the help in `scripts/agent/commands/command_defs_list.py` (REQ-004)
   - [ ] Reword the docstring in `scripts/agent/commands/cmd_config.py` (REQ-004)
3. **Phase 3: Update tests and documentation**
   - [ ] Update `tests/agent/commands/test_agent_cmd_config.py` (REQ-001, REQ-002, REQ-003)
   - [ ] Correct the row in `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` (REQ-004)
4. **Phase 4: Verify and hand off deploy**
   - [ ] Run `ruff`, `mypy`, `lint-imports`, the command tests, the section 7 coverage check and `tools/run_validation_gates.py` (REQ-003)
   - [ ] Hand off the deploy of the changed `scripts/` files to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-001)

### Release units
**Unit**: flag removal and tests | **Phases**: 1, 3 | **Reason**: the existing tests patch the removed disk load until they are updated

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/commands/test_agent_cmd_config.py` | Unit | `uv run pytest tests/agent/commands/test_agent_cmd_config.py -q` | All pass | Pass (52 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |
| Acceptance `rg` check | Static | `rg -n 'build_db_config\|rag_db_configured' scripts/agent/commands` | No match after the change | 6 matching lines before the change (fails as expected) |
| Acceptance `rg` check | Static | `rg -n 'config/\*\.toml\|all configuration files' scripts/agent/commands docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | No match after the change | 3 matching lines before the change (fails as expected) |

## Risks
- **Risk**: A missing `ctx.cfg.db` in a test double → **Mitigation**: Set `ctx.cfg.db` explicitly in the tests.
- **Risk**: Path redaction lost → **Mitigation**: Keep `redact_path` on both values; AC-2 pins it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Accessor and displays | Completed | — | 20261223-152925 |  |
| 2 | Reload text | Completed | — | 20261223-152925 |  |
| 3 | Tests and doc row | Completed | — | 20261223-152925 |  |
| 4 | Gates and deploy hand-off | Completed | — | — | Gates passed; deployment handed off to the user |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-151215_01_scripts_shared_config_loader.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151215_02_scripts_agent_commands_cmd_config_display.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151215_03_scripts_agent_commands_cmd_config_stats.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151215_04_scripts_agent_commands_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-151215_05_scripts_agent_commands_command_defs_list.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-151215_06_scripts_agent_commands_cmd_config.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-151215_07_tests_agent_commands_test_agent_cmd_config.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-151215_08_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003822_cmdref002_config-display-stale-sources.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-021424
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/shared/config_loader.py`, `scripts/agent/commands/cmd_config_display.py`, `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/models.py`, `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/cmd_config.py`, `tests/agent/commands/test_agent_cmd_config.py`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: file list from loader | `scripts/shared/config_loader.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-001 | Required Changes: file list from loader | `scripts/agent/commands/cmd_config_display.py` | 1 | AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-002 | Required Changes: paths from cfg.db | `scripts/agent/commands/cmd_config_display.py` | 1 | AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-003 | Required Changes: remove flag | `scripts/agent/commands/cmd_config_stats.py` | 1 | AC-3 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: remove flag | `scripts/agent/commands/models.py` | 1 | AC-3 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes: reload text | `scripts/agent/commands/command_defs_list.py` | 2 | AC-4 | `tests/agent/commands/test_command_defs.py` | Explicit in issue |
| REQ-004 | Required Changes: reload text | `scripts/agent/commands/cmd_config.py` | 2 | AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-001 | Required Changes: file list from loader | `tests/agent/commands/test_agent_cmd_config.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-002 | Required Changes: paths from cfg.db | `tests/agent/commands/test_agent_cmd_config.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-003 | Required Changes: remove flag | `tests/agent/commands/test_agent_cmd_config.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes: reload text | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 3 | AC-4 | rg | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-151215 -->
