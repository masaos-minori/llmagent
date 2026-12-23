## Goal
- Each MCP server's key and own-config file name are declared once in Python and every other use refers to the declaration, with unchanged launcher keys and config names.

## Priority
Low

## Scope
- **In-Scope**: The launcher's resolution of a constant-valued `own_config_file`, one config-file constant per server package leaf module, and replacement of the key and file-name literals.
- **Out-of-Scope**: The `/v1/tools` annotation step, renaming config files or keys, `deploy/build_binaries.sh`, `server_name`, the capacity store keys, and git command names.
- **Dependencies**: Runs after the mcpconv008 and mcpconv005 Plans and after the srvref003, srvref006, srvref001, srvref009, srvref007 and srvref008 Plans. The mcpconv007 and srvref005 Plans change other parts of two of these modules and are compatible.
  - **Depends on**: plans/20261222-222837_mcpconv008_tool-annotation-helper.md | phase all | it replaces the per-server literals in the file and git `list_tools` functions
  - **Depends on**: plans/20261222-221956_mcpconv005_rag-pipeline-schema-models.md | phase all | it edits `rag_pipeline_models.py`
  - **Depends on**: plans/20261223-024539_srvref003_github-token-import-read.md | phase all | both edit `github_server.py`
  - **Depends on**: plans/20261223-024612_srvref006_shell-double-config-load.md | phase all | both edit the shell modules
  - **Depends on**: plans/20261223-024640_srvref001_server-startup-wiring.md | phase all | both edit the entry modules
  - **Depends on**: plans/20261223-024709_srvref009_mdq-health-probe-type.md | phase all | both edit `mdq_server.py`
  - **Depends on**: plans/20261223-024733_srvref007_cicd-lifespan-client-cleanup.md | phase all | both edit `cicd_server.py`
  - **Depends on**: plans/20261223-024752_srvref008_cicd-posture-backend-branch.md | phase all | both edit `cicd_server.py`

## Background
Entry modules define key and file-name constants, the `MCPServer` subclasses repeat them as literals, and the typed config modules repeat the file name again. The launcher reads class attributes from the syntax tree and resolves constants only for `server_name`.

## Problem
The same name can drift between the posture check, the config isolation filter and the config loader.

## Reason for Change
Config isolation depends on these names agreeing.

## Implementation Intent
Teach the launcher to resolve a constant-valued `own_config_file`, then use constants everywhere in Python.

## Requirements
- `REQ-001`: The launcher resolves `own_config_file` from a same-file or imported `mcp_servers.*` constant without importing any server module; it does not resolve `server_key`.
- `REQ-002`: Each server package holds one literal of its config file name, in its leaf module (for mdq, `MDQ_CONFIG_FILE` in `startup_config.py`), used by the class attribute, loader, `section` arguments and config view.
- `REQ-003`: Each server key is one literal, the existing key constant, used by the class attribute and `build_tools_response`.
- `REQ-004`: Launcher keys, discovered `own_config_file` values and the binary launcher table are unchanged and all ten servers stay discoverable.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/test_mcp_launcher.py` | Modify: add a synthetic-server test where `own_config_file` is an imported constant. | The launcher cannot yet resolve that form and nothing tests it. | REQ-001 / AC-1 | The synthetic tests resolve only `server_name` through constants (checked in Step 2) | `itself` | Verified |
| `scripts/mcp_launcher.py` | Modify: generalize the name resolver to a class attribute argument and apply it to `own_config_file`. | A non-literal value silently drops the server. | REQ-001 / AC-1, AC-2 | `_resolve_server_name_literal` and `config_file = attrs.get("own_config_file")` followed by the `isinstance` skip (checked in Step 2) | `tests/mcp_servers/test_mcp_launcher.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_models.py` | Modify: define `CICD_OWN_CONFIG_FILE` and use it for every config file name literal in the module. | It repeats the file name as a literal. | REQ-002 / AC-3 | The `_mcp_server.toml` literal in the module's config loader (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify: import `CICD_OWN_CONFIG_FILE` in place of the local literal, use it as `own_config_file`, and use `CICD_SERVER_KEY` for the class `server_key`, including the `build_tools_response` argument. | The class and module repeat the name and key. | REQ-002, REQ-003 / AC-3, AC-4 | `CICD_OWN_CONFIG_FILE`, the class attribute `own_config_file` literal and the `CICD_SERVER_KEY` constant (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Verified |
| `scripts/mcp_servers/git/git_models.py` | Modify: define `GIT_OWN_CONFIG_FILE` and use it for every config file name literal in the module (the loader and the `section=` argument). | It repeats the file name as a literal. | REQ-002 / AC-3 | The `_mcp_server.toml` literal in the module's config loader (checked in Step 2) | `tests/mcp_servers/git/test_mcp_git.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify: import `GIT_OWN_CONFIG_FILE` in place of the local literal, use it as `own_config_file`, and use `GIT_SERVER_KEY` for the class `server_key`. | The class and module repeat the name and key. | REQ-002, REQ-003 / AC-3, AC-4 | `GIT_OWN_CONFIG_FILE`, the class attribute `own_config_file` literal and the `GIT_SERVER_KEY` constant (checked in Step 2) | `tests/mcp_servers/test_server_key_declaration.py` | Verified |
| `scripts/mcp_servers/github/github_models_config.py` | Modify: define `GITHUB_OWN_CONFIG_FILE` and use it for every config file name literal in the module (the loader and the `section=` argument). | It repeats the file name as a literal. | REQ-002 / AC-3 | The `_mcp_server.toml` literal in the module's config loader (checked in Step 2) | `tests/mcp_servers/github/test_service_init.py` | Verified |
| `scripts/mcp_servers/github/github_server.py` | Modify: import `GITHUB_OWN_CONFIG_FILE` in place of the local literal, use it as `own_config_file`, and use `GITHUB_SERVER_KEY` for the class `server_key`, including the `build_tools_response` argument. | The class and module repeat the name and key. | REQ-002, REQ-003 / AC-3, AC-4 | `GITHUB_OWN_CONFIG_FILE`, the class attribute `own_config_file` literal and the `GITHUB_SERVER_KEY` constant (checked in Step 2) | `tests/mcp_servers/github/test_github_health_posture.py` | Verified |
| `scripts/mcp_servers/shell/shell_models.py` | Modify: define `SHELL_OWN_CONFIG_FILE` and use it for every config file name literal in the module (the loader and the `section` value). | It repeats the file name as a literal. | REQ-002 / AC-3 | The `_mcp_server.toml` literal in the module's config loader (checked in Step 2) | `tests/mcp_servers/shell/test_shell_config_baseline.py` | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify: import `SHELL_OWN_CONFIG_FILE` in place of the local literal, use it as `own_config_file`, and use `SHELL_SERVER_KEY` for the class `server_key`, including the `build_tools_response` argument. | The class and module repeat the name and key. | REQ-002, REQ-003 / AC-3, AC-4 | `SHELL_OWN_CONFIG_FILE`, the class attribute `own_config_file` literal and the `SHELL_SERVER_KEY` constant (checked in Step 2) | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Verified |
| `tests/mcp_servers/mdq/test_mdq_security_validation.py` | Modify: import `MDQ_CONFIG_FILE` from `startup_config` in place of the removed constant. | It imports the constant that is deleted. | REQ-002 / AC-3 | `MDQ_OWN_CONFIG_FILE,` in the import list and its two assertions (checked in Step 2) | `itself` | Verified |
| `scripts/mcp_servers/mdq/mdq_security_validation.py` | Modify: delete `MDQ_OWN_CONFIG_FILE` and use `MDQ_CONFIG_FILE` from `startup_config`. | The package declares the file name twice. | REQ-002 / AC-3 | `MDQ_OWN_CONFIG_FILE = "mdq_mcp_server.toml"` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_security_validation.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify: set `own_config_file` to `MDQ_CONFIG_FILE`, `server_key` to `MDQ_SERVER_KEY`, and pass the key constant to `build_tools_response`. | The class and the response repeat both literals. | REQ-002, REQ-003 / AC-3, AC-4 | Class attributes `own_config_file` and `server_key` literals and the `"mdq"` argument (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Verified |
| `scripts/mcp_servers/file/read_models.py` | Modify: define `FILE_READ_OWN_CONFIG_FILE` and use it for every config file name literal in the module. | It repeats the file name as a literal. | REQ-002 / AC-3 | The `_mcp_server.toml` literal in the module's config loader (checked in Step 2) | `tests/mcp_servers/file/test_read_service.py` | Verified |
| `scripts/mcp_servers/file/read_server.py` | Modify: import `FILE_READ_OWN_CONFIG_FILE` in place of the local literal, use it as `own_config_file`, and use `FILE_READ_SERVER_KEY` for the class `server_key`. | The class and module repeat the name and key. | REQ-002, REQ-003 / AC-3, AC-4 | `FILE_READ_OWN_CONFIG_FILE`, the class attribute `own_config_file` literal and the `FILE_READ_SERVER_KEY` constant (checked in Step 2) | `tests/mcp_servers/test_server_key_declaration.py` | Verified |
| `scripts/mcp_servers/file/write_models.py` | Modify: define `FILE_WRITE_OWN_CONFIG_FILE` and use it for every config file name literal in the module. | It repeats the file name as a literal. | REQ-002 / AC-3 | The `_mcp_server.toml` literal in the module's config loader (checked in Step 2) | `tests/mcp_servers/file/test_file_write_mcp_service.py` | Verified |
| `scripts/mcp_servers/file/write_server.py` | Modify: import `FILE_WRITE_OWN_CONFIG_FILE` in place of the local literal, use it as `own_config_file`, and use `FILE_WRITE_SERVER_KEY` for the class `server_key`. | The class and module repeat the name and key. | REQ-002, REQ-003 / AC-3, AC-4 | `FILE_WRITE_OWN_CONFIG_FILE`, the class attribute `own_config_file` literal and the `FILE_WRITE_SERVER_KEY` constant (checked in Step 2) | `tests/mcp_servers/test_server_key_declaration.py` | Verified |
| `scripts/mcp_servers/file/delete_models.py` | Modify: define `FILE_DELETE_OWN_CONFIG_FILE` and use it for every config file name literal in the module. | It repeats the file name as a literal. | REQ-002 / AC-3 | The `_mcp_server.toml` literal in the module's config loader (checked in Step 2) | `tests/mcp_servers/file/test_delete_service.py` | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Modify: import `FILE_DELETE_OWN_CONFIG_FILE` in place of the local literal, use it as `own_config_file`, and use `FILE_DELETE_SERVER_KEY` for the class `server_key`. | The class and module repeat the name and key. | REQ-002, REQ-003 / AC-3, AC-4 | `FILE_DELETE_OWN_CONFIG_FILE`, the class attribute `own_config_file` literal and the `FILE_DELETE_SERVER_KEY` constant (checked in Step 2) | `tests/mcp_servers/test_server_key_declaration.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Modify: define `RAG_PIPELINE_OWN_CONFIG_FILE` and use it for every config file name literal in the module (the loader and the config view). | It repeats the file name as a literal. | REQ-002 / AC-3 | The `_mcp_server.toml` literal in the module's config loader (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify: import `RAG_PIPELINE_OWN_CONFIG_FILE` in place of the local literal, use it as `own_config_file`, and use `RAG_PIPELINE_SERVER_KEY` for the class `server_key`, including the `build_tools_response` argument. | The class and module repeat the name and key. | REQ-002, REQ-003 / AC-3, AC-4 | `RAG_PIPELINE_OWN_CONFIG_FILE`, the class attribute `own_config_file` literal and the `RAG_PIPELINE_SERVER_KEY` constant (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Verified |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify: set `own_config_file` to `WEB_SEARCH_OWN_CONFIG_FILE` and pass `WEB_SEARCH_SERVER_KEY` to `build_tools_response`. | The class and the response repeat the literals. | REQ-002, REQ-003 / AC-3, AC-4 | Class attribute `own_config_file` literal and the `"web_search"` argument; the constant is already imported (checked in Step 2) | `tests/mcp_servers/test_server_key_declaration.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/mdq/startup_config.py` | Already declares and uses `MDQ_CONFIG_FILE`. | REQ-002 |
| `scripts/mcp_servers/web_search/web_search_models.py` | Already declares and uses `WEB_SEARCH_OWN_CONFIG_FILE`. | REQ-002 |
| `scripts/mcp_servers/server.py` | `MCPServer` attributes and `build_tools_response`. | REQ-003 |
| `deploy/build_binaries.sh` | Keeps its literal table. | REQ-004 |
| `tests/mcp_servers/test_server_key_declaration.py` | Checks key against file name on the imported class. | REQ-004 |
| `tests/mcp_servers/test_config_isolation_import.py` | Compares the binary table with the discovered servers. | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): The new launcher test passes, and it fails before the launcher change.
- `AC-2` (REQ-004): `discover_server_metadata()` returns the same ten keys and `own_config_file` values as before, and `mcp_launcher.py --list` prints the same keys.
- `AC-3` (REQ-002): In each server package, the config file name appears as one string literal in code and each server key as one, not counting git command names and `MDQ_STORE_KEY`.
- `AC-4` (REQ-003): `uv run pytest tests/mcp_servers tests/shared`, `mypy` and `lint-imports` pass.

## Tests
- `REQ-001`: synthetic server whose `own_config_file` is imported from a models module.
- `REQ-004`: existing `test_static_scan_finds_the_ten_servers`, `test_server_key_declaration.py` and the config isolation tests.
- `REQ-002`: the mdq security validation test reads `MDQ_CONFIG_FILE`.

## Documentation Impact
N/A: no documentation change is expected

## Assumptions
- The mcpconv008 Plan passes the key constants to `build_tools_response` in the four file and git `list_tools` functions and removes the per-entry `server_key` literals, so this Plan does not repeat that step.
- The literal `git` used as a command name and `"mdq"` used as the capacity store key are different concepts from the server key and stay.
- Overlap judgment: the mcpconv007 and srvref005 Plans are compatible; every other overlapping Plan is a sequencing dependency listed in Scope.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/test_mcp_launcher.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_launcher.py` | Modify | High | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_models.py` | Modify | Low | 3 | High (86% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Medium | 13 | High (96% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_models.py` | Modify | Low | 5 | High (95% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_server.py` | Modify | Medium | 15 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_models_config.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_server.py` | Modify | Medium | 14 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_models.py` | Modify | Low | 4 | High (89% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Medium | 16 | High (97% single author) | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_security_validation.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_security_validation.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | Medium | 13 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/read_models.py` | Modify | Low | 1 | High (89% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/read_server.py` | Modify | Medium | 9 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_models.py` | Modify | Low | 2 | High (89% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_server.py` | Modify | Medium | 11 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_models.py` | Modify | Low | 2 | High (89% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_server.py` | Modify | Medium | 12 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Modify | Low | 4 | High (95% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | Medium | 12 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/web_search/web_search_server.py` | Modify | Medium | 11 | High (97% single author) | not applicable (rsynced) |

## Design
Path B: many files and a change in how a public launcher reads class attributes. The Issue decides the direction (constants plus launcher resolution); the rejected alternative is constants that refer to the class attribute, because import-time posture builders run before the class definition.

Server keys stay in the server modules; `server_key` is not resolved by the launcher, so the keys keep coming from `server_name` and stay as pinned. The leaf module for GitHub is `github_models_config.py`, imported directly so the resolver follows one absolute import. `MDQ_OWN_CONFIG_FILE` is removed rather than aliased, so mdq has one name.

Consumer scan (`tools/scan_change_consumers.py --seed MDQ_OWN_CONFIG_FILE`, checked in Step 3): `mdq_security_validation.py` and its test (target rows); the other candidates only import other names from the module: not affected. The other constants keep their names on the server modules through the import. Fallout check: no module approaches the size limit; no inventory or pinned count changes.

Plan-time scan (checked in Step 3): every package holds two to four copies of its file name.

## Implementation steps
1. **Phase 1: Extend the launcher**
   - [ ] Add the test to `tests/mcp_servers/test_mcp_launcher.py` (REQ-001).
   - [ ] Change `scripts/mcp_launcher.py` (REQ-001, REQ-004).
2. **Phase 2: Move the cicd, git, github and shell literals**
   - [ ] Change `scripts/mcp_servers/cicd/cicd_models.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/github/github_models_config.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/shell/shell_models.py`, `scripts/mcp_servers/shell/shell_server.py` (REQ-002, REQ-003), running the launcher test after each package.
3. **Phase 3: Move the mdq literals**
   - [ ] Change `tests/mcp_servers/mdq/test_mdq_security_validation.py`, `scripts/mcp_servers/mdq/mdq_security_validation.py`, `scripts/mcp_servers/mdq/mdq_server.py` (REQ-002, REQ-003).
4. **Phase 4: Move the file, rag_pipeline and web_search literals**
   - [ ] Change `scripts/mcp_servers/file/read_models.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_models.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_models.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/web_search/web_search_server.py` (REQ-002, REQ-003).
5. **Phase 5: Verification**
   - [ ] Run the Validation plan for `scripts/mcp_launcher.py` (REQ-002, REQ-004).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/mcp_launcher.py` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_launcher.py` | Unit | `PYTHONPATH=scripts uv run python scripts/mcp_launcher.py --list` | Ten keys, unchanged | Ten keys: cicd, file-delete, file-read, file-write, git, github, mdq, rag-pipeline, shell, web-search |
| Literal scan | Static | AST count of string literals equal to a key or `<key>_mcp_server.toml` per package | One each (git command names and `MDQ_STORE_KEY` excluded) | 2 to 4 config file literals per server |
| MCP and shared tests | Unit | `uv run pytest tests/mcp_servers tests/shared -q -n auto` | Pass | Pass (part of the full run: 20564 passed, 14 skipped) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A non-literal class attribute silently drops a server from the launcher and the binary table. → **Mitigation**: The launcher lands first, and the ten-server test runs after each package.
- **Risk**: A moved constant breaks config isolation at startup. → **Mitigation**: The config isolation tests start each server with only its own config file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Resolve own_config_file | Completed | — | 20261223-163053 |  |
| 2 | Constants for four packages | Completed | — | 20261223-163053 |  |
| 3 | Constants for mdq | Completed | — | 20261223-163053 |  |
| 4 | Constants for five servers | Completed | — | 20261223-163053 |  |
| 5 | Run the checks | Completed | — | 20261223-163053 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-162105_2_scripts_mcp_launcher.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261223-162105_3_scripts_mcp_servers_cicd_cicd_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-162105_4_scripts_mcp_servers_cicd_cicd_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-162105_5_scripts_mcp_servers_git_git_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-162105_6_scripts_mcp_servers_git_git_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-162105_7_scripts_mcp_servers_github_github_models_config.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-162105_8_scripts_mcp_servers_github_github_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-162105_9_scripts_mcp_servers_shell_shell_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-162105_10_scripts_mcp_servers_shell_shell_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-162105_12_scripts_mcp_servers_mdq_mdq_security_validation.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-162105_13_scripts_mcp_servers_mdq_mdq_server.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-162105_14_scripts_mcp_servers_file_read_models.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-162105_15_scripts_mcp_servers_file_read_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-162105_16_scripts_mcp_servers_file_write_models.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-162105_17_scripts_mcp_servers_file_write_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-162105_18_scripts_mcp_servers_file_delete_models.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-162105_19_scripts_mcp_servers_file_delete_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-162105_20_scripts_mcp_servers_rag_pipeline_rag_pipeline_models.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-162105_21_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-162105_22_scripts_mcp_servers_web_search_web_search_server.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004347_srvref002_server-key-config-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-024929
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/mcp_servers/test_mcp_launcher.py`, `scripts/mcp_launcher.py`, `scripts/mcp_servers/cicd/cicd_models.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/github/github_models_config.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/shell/shell_models.py`, `scripts/mcp_servers/shell/shell_server.py`, `tests/mcp_servers/mdq/test_mdq_security_validation.py`, `scripts/mcp_servers/mdq/mdq_security_validation.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/file/read_models.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_models.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_models.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `tests/mcp_servers/test_mcp_launcher.py` | 1 | AC-1 | `tests/mcp_servers/test_mcp_launcher.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/mcp_launcher.py` | 1, 5 | AC-1, AC-2 | `tests/mcp_servers/test_mcp_launcher.py` | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/cicd/cicd_models.py` | 2 | AC-3 | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/cicd/cicd_server.py` | 2 | AC-3, AC-4 | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/mcp_servers/cicd/cicd_server.py` | 2 | AC-3, AC-4 | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/git/git_models.py` | 2 | AC-3 | `tests/mcp_servers/git/test_mcp_git.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/git/git_server.py` | 2 | AC-3, AC-4 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/mcp_servers/git/git_server.py` | 2 | AC-3, AC-4 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/github/github_models_config.py` | 2 | AC-3 | `tests/mcp_servers/github/test_service_init.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/github/github_server.py` | 2 | AC-3, AC-4 | `tests/mcp_servers/github/test_github_health_posture.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/mcp_servers/github/github_server.py` | 2 | AC-3, AC-4 | `tests/mcp_servers/github/test_github_health_posture.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/shell/shell_models.py` | 2 | AC-3 | `tests/mcp_servers/shell/test_shell_config_baseline.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/shell/shell_server.py` | 2 | AC-3, AC-4 | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/mcp_servers/shell/shell_server.py` | 2 | AC-3, AC-4 | `tests/mcp_servers/shell/test_shell_server_endpoints.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `tests/mcp_servers/mdq/test_mdq_security_validation.py` | 3 | AC-3 | `tests/mcp_servers/mdq/test_mdq_security_validation.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/mdq/mdq_security_validation.py` | 3 | AC-3 | `tests/mcp_servers/mdq/test_mdq_security_validation.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/mdq/mdq_server.py` | 3 | AC-3, AC-4 | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/mcp_servers/mdq/mdq_server.py` | 3 | AC-3, AC-4 | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/file/read_models.py` | 4 | AC-3 | `tests/mcp_servers/file/test_read_service.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/file/read_server.py` | 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/mcp_servers/file/read_server.py` | 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/file/write_models.py` | 4 | AC-3 | `tests/mcp_servers/file/test_file_write_mcp_service.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/file/write_server.py` | 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/mcp_servers/file/write_server.py` | 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/file/delete_models.py` | 4 | AC-3 | `tests/mcp_servers/file/test_delete_service.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/file/delete_server.py` | 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/mcp_servers/file/delete_server.py` | 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 4 | AC-3 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 4 | AC-3, AC-4 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 4 | AC-3, AC-4 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria | `scripts/mcp_servers/web_search/web_search_server.py` | 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/mcp_servers/web_search/web_search_server.py` | 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_key_declaration.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | N/A: verification only, no file row | — | AC-2 | ten-server and isolation tests | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-162105 -->
