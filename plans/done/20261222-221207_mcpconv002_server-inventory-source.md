## Goal
- Derive the MCP server inventory used by the cross-server tests from one import-free source (`mcp_launcher.discover_server_metadata()`), and add a drift test that fails when the `deploy/build_binaries.sh` entries or the discovery itself no longer match the servers under `scripts/mcp_servers`.

## Priority
Medium

## Scope
- **In-Scope**: one shared test helper that returns the discovered servers; one drift test module; migration of the eight test modules that hardcode the ten-server list (`test_server_idempotency_boundary.py`, `test_server_logging_sinks.py`, `test_posture_gate_start_path.py`, `test_route_inventory.py`, `test_posture_gate_characterization.py`, `test_server_log_paths.py`, `test_config_isolation_import.py`, `tests/agent/test_http_lifecycle_env_allowlist_integration.py`); per-server data (labels, log file names, approved GET sets, token variables) stays in each test, keyed by server module and checked against the inventory.
- **Out-of-Scope**: any change under `scripts/` (the helper uses the existing public `discover_server_metadata()`); how `deploy/deploy.sh` or `deploy/build_binaries.sh` list servers; adding or removing a server; the tool-module lists (`_TOOL_LIST_MODULES` in `tests/mcp_servers/conftest.py`, `_TOOL_LIST_MODULES` use in `test_tool_schema_contract.py`); `conftest.py::_SERVER_LOGGER_NAMES` (a six-server subset by design); `test_require_auth_token.py` (already derives its list from `config/agent.toml` and a source glob); `test_mdq_audit.py` (mdq only); `test_mcp_launcher.py::_EXPECTED_KEYS` (the launcher's own pin, see Design); the two further lists found in Step 2 (see UNK-01).
- **Dependencies**: related to the `server_key` declaration Plan (mcpconv001), the port agreement Plan (mcpconv003), and the `mcp_06_12` naming Plan (mcpconv006); same test directory and no shared line. The `tests/agent/test_http_lifecycle_env_allowlist_integration.py` row relies on the rule that `own_config_file` is `<key>_mcp_server.toml`, which the mcpconv001 test enforces.
  - **Depends on**: plans/20261222-220740_mcpconv001_server-key-declaration.md | phase 2 | the agent.toml section key is derived as the config file stem, a rule the phase 2 test enforces for every server

## Background
Verified at current source (Step 2); every claim below was re-read, and four differ from the Issue.
- `scripts/mcp_launcher.py::discover_server_metadata()` (`:159`) finds each `MCPServer` subclass in `scripts/mcp_servers/**/*_server.py` by AST and returns `ServerMeta(key, module, class_name, own_config_file, http_port)` (`:34-41`); nothing is imported (checked in Step 2).
- Hardcoded ten-server lists in tests (the real set; the Issue's "twelve modules" counted every file that mentions a server module): `test_config_isolation_import.py` (`_SERVERS` `:22`, `_TOKEN_VARS` `:34`, `_ONCE_SERVERS` `:139`), `test_posture_gate_characterization.py` (`_SERVERS` `:21`), `test_posture_gate_start_path.py` (`_SERVERS` `:18`), `test_route_inventory.py` (`_APPS` `:27`, with the comment "Keep this list in step with the apps"), `test_server_idempotency_boundary.py` (`_APP_MODULES` `:272`), `test_server_log_paths.py` (`_SERVER_LOG_ROWS` `:14`), `test_server_logging_sinks.py` (`_SERVER_MODULES` `:14`), `tests/agent/test_http_lifecycle_env_allowlist_integration.py` (`_SERVER_ENTRY_MODULES` `:112`) (checked in Step 2).
- Not a hardcoded ten-server inventory: `tests/mcp_servers/test_require_auth_token.py` already derives its list from the committed `config/agent.toml` and a source glob (`_server_source_modules` `:26`, `_configured_servers` `:46`, `_CONFIGURED_SERVERS` `:76`); `tests/mcp_servers/conftest.py::_SERVER_LOGGER_NAMES` (`:18`) names six servers by design (those whose loggers do not propagate); `test_mdq_audit.py` is mdq only (checked in Step 2).
- Issue claim corrected: `test_config_isolation_import.py` does not "read" `ENTRIES` into its server list. It parses `ENTRIES=(` from `deploy/build_binaries.sh` in `_entries()` (`:332`) and `test_entries_table_matches_the_server_classes` (`:344`) only asserts `len(entries) == len(_SERVERS)` plus the class's `own_config_file`; a new server in `ENTRIES` and `_SERVERS` of the same count would pass, and `_ONCE_SERVERS` is a third hand-kept list (checked in Step 2).
- Issue claim corrected: `test_posture_gate_start_path.py` and `test_config_isolation_import.py` rely on neither server order nor server-specific monkeypatching. Their parametrized values are `(module, class_name)` and `(module, own_config_file)`, which equal `ServerMeta.module`, `class_name`, and `own_config_file` (checked in Step 2). The Issue's Unknown on this point is resolved.
- `deploy/build_binaries.sh` `ENTRIES` (`:160-171`) holds ten rows `module:final_name:Class:config.toml`; `tests/mcp_servers/test_mcp_launcher.py::_EXPECTED_KEYS` (`:16-27`) pins the ten launcher keys (checked in Step 2).
- Silent-omission risk in the inventory source itself (new finding): `discover_server_metadata()` skips, without failing, a subclass whose `server_name` cannot be resolved to a string, whose `own_config_file` is not a string literal, or whose `http_port` is not an integer literal (`scripts/mcp_launcher.py:183-193`), and `registry[key]` overwrites an earlier server with the same key. A server dropped this way would also drop out of every migrated test, which is the failure this Issue exists to prevent. The helper therefore compares the discovery with an independent count of `MCPServer` subclasses in `*_server.py` files (checked in Step 2).
- Launcher keys are not the `agent.toml` section keys: `file-read` and `rag-pipeline` against `file_read` and `rag_pipeline` (`config/agent.toml`, `[mcp_servers.<key>]`). `ServerMeta` carries no `server_key`, because four keys are module constants. Both keys agree with the config file stem for all ten servers today (`<key>_mcp_server.toml`, checked in Step 2 of the mcpconv001 Plan).
- Two further hardcoded lists exist that the Issue does not name: `tests/agent/services/test_mcp_tool_discovery.py::_IN_SCOPE_SERVERS` (`:58`, ten `(module, "app", section_key)` rows) and `tests/mcp_servers/file/test_mcp_tools_validation.py::_MCP_SERVERS` (`:34`, three servers with fixed ports, a deliberate subset for subprocess runs) (checked in Step 2).
- The documentation does not name these per-test lists: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` and `mcp_06_04_verification-methods.md` contain no hit for them, and ADR citations name test functions that this Plan keeps (checked in Step 2).
- Path B: ten target rows.

## Problem
Cross-server rules (posture gate, route inventory, idempotency boundary, logging sinks, log paths, config isolation, subprocess env allowlist) are enforced only for the servers each test hardcodes, and nothing but the build-entry count ties those lists to the code. A new server can escape a rule without any test failing.

## Reason for Change
These rules are the main guard of the common MCP design. Their coverage should follow the code, not a hand-maintained list. It is not time-sensitive: the lists match today.

## Implementation Intent
- Add one test helper that wraps `discover_server_metadata()` and returns the discovered servers (module, class, config file, port) in a stable order, and that fails when discovery silently skips a `MCPServer` subclass.
- Let each migrated test take its server list from the helper and keep its per-server data in a table keyed by module, built so that the parametrized tuples are identical to today's (same values, hence the same case ids). A test that carries per-server data asserts that the table keys equal the inventory.
- Add a drift test module with three checks: the `deploy/build_binaries.sh` `ENTRIES` set equals the inventory (module, class, config file); discovery equals an independent count of server subclasses; a synthetic extra `*_server.py` makes both fail.
- Migrate one test module per implementation step, running it before and after.

## Requirements
- `REQ-001`: A shared helper returns the discovered servers without importing any server module, and fails when discovery omits a `MCPServer` subclass found in a `*_server.py` file.
- `REQ-002`: A drift test fails when the `ENTRIES` set, the discovery, or a synthetic added server disagree with the inventory.
- `REQ-003`: The eight listed test modules take their server list from the helper; per-server data tables are keyed by module and checked against the inventory.
- `REQ-004`: No assertion is weakened or removed, the collected case count and covered servers do not shrink, markers stay, `tools/check_test_taxonomy.py` stays green, and no file under `scripts/` changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/_server_inventory.py` | Create: helper returning the discovered servers, the module and per-table coverage assertions, and the discovery-omission guard | New file: no shared inventory exists | REQ-001; AC-1 | New file; `ServerMeta` at `scripts/mcp_launcher.py:34-41`; discovery skips at `:183-193`; helper-module precedent `tests/mcp_servers/_route_inventory.py`, `_auth_headers.py` (checked in Step 2) | `tests/mcp_servers/test_server_inventory_drift.py` | Verified |
| `tests/mcp_servers/test_server_inventory_drift.py` | Create: drift tests for `ENTRIES`, discovery omission, and a synthetic extra server | New file: no test ties `ENTRIES` or discovery to the real server set | REQ-002; AC-2 | New file; `ENTRIES` at `deploy/build_binaries.sh:160-171`; the weaker count check at `tests/mcp_servers/test_config_isolation_import.py:344` (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/test_server_idempotency_boundary.py` | Modify: build `_APP_MODULES` from the helper | Ten-module tuple at `:272` | REQ-003; REQ-004; AC-3; AC-4 | `_APP_MODULES` at `tests/mcp_servers/test_server_idempotency_boundary.py:272`, used by two parametrized tests at `:292` and `:302` (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/test_server_logging_sinks.py` | Modify: build `_SERVER_MODULES` from the helper | Ten-module list at `:14` | REQ-003; REQ-004; AC-3; AC-4 | `_SERVER_MODULES` at `tests/mcp_servers/test_server_logging_sinks.py:14`, used at `:32` and `:39` (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Modify: build `_SERVERS` (module, class) from the helper | Ten-row list at `:18` | REQ-003; REQ-004; AC-3; AC-4 | `_SERVERS` at `tests/mcp_servers/test_posture_gate_start_path.py:18`, used at `:69` and `:142`; values equal `ServerMeta.module` and `class_name` (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/test_route_inventory.py` | Modify: build `_APPS` from the helper with the default approved GET set and the one file-read override | Ten-row list at `:27` with its "Keep this list in step" comment | REQ-003; REQ-004; AC-3; AC-4 | `_APPS` at `tests/mcp_servers/test_route_inventory.py:27`; only the file-read row differs from `DEFAULT_APPROVED_NON_EXECUTION_GET` (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Modify: key the label table by module and take the server list from the helper | Ten-row `(module, label)` list at `:21`; the labels are pinned characterization data and stay literal | REQ-003; REQ-004; AC-3; AC-4 | `_SERVERS` at `tests/mcp_servers/test_posture_gate_characterization.py:21`, used at `:77` and `:101` (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/test_server_log_paths.py` | Modify: key the log-name table by module and check it against the helper | Ten-row `(module, logger, file)` tuple at `:14`; the names are pinned characterization data and stay literal | REQ-003; REQ-004; AC-3; AC-4 | `_SERVER_LOG_ROWS` at `tests/mcp_servers/test_server_log_paths.py:14`, consumed by `test_server_modules_name_their_log_files` at `:32`; the module is marked `characterization` at `:12` (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/test_config_isolation_import.py` | Modify: build `_SERVERS` and `_ONCE_SERVERS` from the helper (the mdq `__main__` entry as the one override), check `_TOKEN_VARS` against the inventory, and make the entries test compare sets | Three hand-kept lists at `:22`, `:34`, `:139`, and a length-only check at `:344` | REQ-003; REQ-004; AC-3; AC-4 | `_SERVERS` at `tests/mcp_servers/test_config_isolation_import.py:22`, `_ONCE_SERVERS` at `:139`, `_entries()` at `:332`, `test_entries_table_matches_the_server_classes` at `:344` (checked in Step 2) | itself | Verified |
| `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Modify: build `_SERVER_ENTRY_MODULES` from the helper, keyed by the config file stem | Ten-entry dict at `:112` keyed by `agent.toml` section key | REQ-003; REQ-004; AC-3; AC-4 | `_SERVER_ENTRY_MODULES` at `tests/agent/test_http_lifecycle_env_allowlist_integration.py:112` and its existing agent.toml drift test at `:459` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_launcher.py` | `discover_server_metadata()`, `ServerMeta`, and the silent-skip branches the helper guards | REQ-001; REQ-002 |
| `deploy/build_binaries.sh` | `ENTRIES` rows compared by the drift test | REQ-002 |
| `tests/mcp_servers/test_mcp_launcher.py` | `_EXPECTED_KEYS` and `test_static_scan_finds_the_ten_servers` stay as the launcher's own pin | REQ-002; Design |
| `tests/mcp_servers/_route_inventory.py` | Helper-module style and `DEFAULT_APPROVED_NON_EXECUTION_GET` used by the route inventory migration | REQ-003 |
| `tests/mcp_servers/test_require_auth_token.py` | Existing derived inventory (agent.toml plus glob); not migrated | REQ-003 |
| `tests/mcp_servers/conftest.py` | `_SERVER_LOGGER_NAMES` (six servers by design) and `_TOOL_LIST_MODULES`; not migrated | REQ-003 |
| `config/agent.toml` | Section keys that the http_lifecycle migration maps through the config file stem | REQ-003 |
| `tests/agent/services/test_mcp_tool_discovery.py` | Holds `_IN_SCOPE_SERVERS`, a further ten-server list recorded in UNK-01 | UNK-01 |
| `tests/mcp_servers/file/test_mcp_tools_validation.py` | Holds `_MCP_SERVERS`, a three-server subset with fixed ports, recorded in UNK-01 | UNK-01 |

## Acceptance Criteria
- AC-1 (REQ-001): the helper returns ten servers on the current tree, imports no server module, and raises when a `*_server.py` file holds a `MCPServer` subclass that discovery did not return.
- AC-2 (REQ-002): the drift test passes on the current tree; it fails for an `ENTRIES` set that lacks a server, for a synthetic extra `*_server.py`, and for a synthetic subclass whose literals discovery cannot read.
- AC-3 (REQ-003): none of the eight migrated modules holds a literal ten-module list; each per-server table is keyed by module and asserted equal to the inventory.
- AC-4 (REQ-004): every migrated module passes with its previous assertions; the collected case count of each is not lower than before and covers the same ten modules; `tools/check_test_taxonomy.py` passes; `git diff --stat -- scripts` is empty.
- AC-5 (REQ-004): the only remaining literal ten-server list is `test_mcp_launcher.py::_EXPECTED_KEYS`, kept as the launcher's own pin (see Design).

## Tests
- REQ-001, REQ-002: `tests/mcp_servers/test_server_inventory_drift.py` with a synthetic `scripts/mcp_servers` tree (a temporary directory passed to the helper through a parameter, not a monkeypatch of the real tree).
- REQ-003, REQ-004: run each migrated module before and after its step and compare the collected ids (`uv run pytest <module> --collect-only -q`); the parametrized tuples are rebuilt with the same values, so ids match.
- REQ-004: `uv run python tools/check_test_taxonomy.py`, ruff, and mypy run explicitly on `tests/mcp_servers` once, because the CI mypy run covers only `tests/eventbus`.
- diff-cover: baseline `N/A: no scripts/ Python target`.

## Documentation Impact
N/A: no document names the per-test server lists (`docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` and `mcp_06_04_verification-methods.md` contain no hit, and the ADR citations name test functions that keep their names). Re-run the two `rg` checks at implementation time; add a row only if a hit appears.

## Assumptions
- `discover_server_metadata()` is the recorded inventory source: it already defines a server as an `MCPServer` subclass in a `*_server.py` file and needs no import, which satisfies the Issue's import-free constraint.
- Per-server characterization data (labels such as `git-mcp`, log file names such as `rag-mcp.log`, approved GET sets, token variables) stays literal in each test: deriving it from the class would make a characterization pin tautological. This is why the tables stay and are checked against the inventory instead of being removed.
- `test_mcp_launcher.py::_EXPECTED_KEYS` stays. It pins the discovery output itself, so deriving it from the discovery would test nothing; it is the single place where a new server is acknowledged by name. This narrows the Issue's acceptance wording ("no test module hardcodes the list except the helper's expected-key set") to "except the launcher's own pin"; the owner may override.
- The agent.toml section key of a server equals its config file stem (`own_config_file` without `_mcp_server.toml`); this holds for all ten servers and is enforced by the mcpconv001 test, so the http_lifecycle migration uses that rule explicitly instead of replacing hyphens.
- The drift test does not check the `cp` lines of `deploy/deploy.sh` (Issue's second open decision): the Issue's own Out of Scope excludes how deploy scripts list servers, and a copy-line check is a separate concern. Recommended follow-up, not part of this Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the two further ten-server lists the Issue does not name (`tests/agent/services/test_mcp_tool_discovery.py::_IN_SCOPE_SERVERS`, and the port-carrying subset `tests/mcp_servers/file/test_mcp_tools_validation.py::_MCP_SERVERS`) join this Plan | Owner scope decision; both are outside the Issue's Target Files | Recommended: keep this Plan at the Issue's scope and file a follow-up Issue for `_IN_SCOPE_SERVERS` (it needs the section-key mapping and sits in `tests/agent/services`); leave `_MCP_SERVERS` (a deliberate subprocess subset). Override: add a row through `tools/amend_plan.py` (scope change, approval first) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/_server_inventory.py` | Create | Low: new test helper imported by the migrated tests | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/test_server_inventory_drift.py` | Create | Low: new test module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/test_server_idempotency_boundary.py` | Modify | Low: one module list | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_server_logging_sinks.py` | Modify | Low: one module list | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Modify | Low: one list of two-field tuples | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_route_inventory.py` | Modify | Low: one table | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Modify | Low: one table | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_server_log_paths.py` | Modify | Low: one table | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_config_isolation_import.py` | Modify | Medium: three lists feed subprocess tests | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Modify | Medium: one dict feeds the env allowlist integration tests, outside `tests/mcp_servers` | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (ten rows). Architecture: no production module changes. The helper imports `mcp_launcher` (a top-level script module already imported by `tests/mcp_servers/test_mcp_launcher.py`) and nothing from a server package; `lint-imports` contracts do not cover `tests/` and are unaffected (`.importlinter` lists only the seven root packages) (checked in Step 3).
- Dependency graphing: `rg -l "mcp_servers\.cicd\.cicd_server" tests` lists twelve files. Eight are migrated here. The other four are `test_mcp_tool_discovery.py` and `test_mcp_tools_validation.py` (UNK-01), `test_mcp_server_health_status.py` (single imports, not a list), and `conftest.py` (not an inventory) (checked in Step 3).
- Historical analysis: `Churn (30d)` and `Bus Factor` come from `uv run python tools/fill_affected_areas.py` (commits in 30 days: 0 to 6; every existing file is single-author, so `High`); the highest churn is `tests/agent/test_http_lifecycle_env_allowlist_integration.py` (6), which another change may also touch, so it is migrated last (checked in Step 3).
- Operational dependency inspection: tests only; no port, lock, or process is involved.
- Decision (inventory source): the launcher's AST discovery, wrapped by a guard. Alternatives: the glob in `test_require_auth_token.py` (finds files, not classes, and derives keys by a directory rule); `config/agent.toml` (lists only configured servers, not code). Not chosen.
- Decision (discovery guard): the helper counts `class X(MCPServer)` nodes with its own small AST pass and compares with the discovery result, because the discovery's skip branches are silent. No change to `mcp_launcher.py` (no public accessor is needed).
- Decision (table shape): a per-test table keyed by module plus `assert set(TABLE) == set(server_modules())` through the helper's coverage assertion; the parametrized values stay identical so case ids do not change.
- Decision (`ENTRIES` check): set equality of `(module, class, config file)` between `ENTRIES` and the inventory replaces the length check at `test_config_isolation_import.py:344`; the existing per-entry `own_config_file` check stays.
- Consumer scan: the migrated names (`_SERVERS`, `_APPS`, `_APP_MODULES`, `_SERVER_MODULES`, `_SERVER_LOG_ROWS`, `_SERVER_ENTRY_MODULES`, `_ONCE_SERVERS`, `_TOKEN_VARS`) are module-private; `rg` over `tests` finds no importer outside the defining module (checked in Step 3).
- Predictable fallout check: no module-size gate applies to test files; no `skills/`, `rules/`, `templates/`, or `routing.md` text is added; pinned counts: `test_mcp_launcher.py::test_static_scan_finds_the_ten_servers` and the `len(entries) == len(_SERVERS)` check (replaced) are the only count pins on the server set; no `tools/*.py` is added or removed; no generated-reference domain is touched. Not affected beyond those.
- Post-freeze overlap judgment (Step 8b): `finalize_plan.py --stage post-freeze` reported no overlap with another Frozen Plan at freeze time.

## Implementation steps
1. **Phase 1: Shared inventory and drift test**
   - [ ] Add the helper with the discovery-omission guard (REQ-001; `tests/mcp_servers/_server_inventory.py`).
   - [ ] Add the drift tests for `ENTRIES`, discovery omission, and a synthetic extra server (REQ-002; `tests/mcp_servers/test_server_inventory_drift.py`).
2. **Phase 2: Migrate the module-only lists**
   - [ ] Migrate `_APP_MODULES` (REQ-003; `tests/mcp_servers/test_server_idempotency_boundary.py`).
   - [ ] Migrate `_SERVER_MODULES` (REQ-003; `tests/mcp_servers/test_server_logging_sinks.py`).
   - [ ] Migrate `_SERVERS` (REQ-003; `tests/mcp_servers/test_posture_gate_start_path.py`).
3. **Phase 3: Migrate the lists that carry per-server data**
   - [ ] Migrate `_APPS` with the default and the file-read override (REQ-003; `tests/mcp_servers/test_route_inventory.py`).
   - [ ] Key the label table and add the coverage assertion (REQ-003; `tests/mcp_servers/test_posture_gate_characterization.py`).
   - [ ] Key the log-name table and add the coverage assertion (REQ-003; `tests/mcp_servers/test_server_log_paths.py`).
   - [ ] Migrate `_SERVERS`, `_ONCE_SERVERS`, the token check, and the entries comparison (REQ-003; `tests/mcp_servers/test_config_isolation_import.py`).
   - [ ] Migrate `_SERVER_ENTRY_MODULES` through the config file stem (REQ-003; `tests/agent/test_http_lifecycle_env_allowlist_integration.py`).
4. **Phase 4: Verification**
   - [ ] Compare collected ids before and after for each migrated module, run the taxonomy check, ruff, mypy on `tests/mcp_servers`, and the fast gates (REQ-004; `tests/mcp_servers/_server_inventory.py`, `tests/mcp_servers/test_server_inventory_drift.py`, `tests/mcp_servers/test_server_idempotency_boundary.py`, `tests/mcp_servers/test_server_logging_sinks.py`, `tests/mcp_servers/test_posture_gate_start_path.py`, `tests/mcp_servers/test_route_inventory.py`, `tests/mcp_servers/test_posture_gate_characterization.py`, `tests/mcp_servers/test_server_log_paths.py`, `tests/mcp_servers/test_config_isolation_import.py`, `tests/agent/test_http_lifecycle_env_allowlist_integration.py`). No deploy step: no `scripts/` or `config/` file changes.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_server_inventory_drift.py` | Unit with a synthetic server tree | `uv run pytest tests/mcp_servers/test_server_inventory_drift.py -q` | Passes on the real tree; the synthetic cases fail the checks as designed |
| Each migrated module | Same assertions, same case set | `uv run pytest <module> --collect-only -q` before and after, then `uv run pytest <module> -q` | Ids equal; all pass; no case dropped |
| `tests/mcp_servers/` and `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Regression of the cross-server rules | `uv run pytest tests/mcp_servers tests/agent/test_http_lifecycle_env_allowlist_integration.py -q` | Green, apart from failures that exist at master (record them as pre-existing) |
| Whole change | Static checks | `uv run python tools/check_test_taxonomy.py`; `uv run ruff check tests`; `uv run mypy --no-namespace-packages tests/mcp_servers` | No finding |
| Whole change | Gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: discovery silently omits a server and the migrated tests silently shrink → **Mitigation**: the helper's omission guard and the AC-4 before/after case-id comparison.
- **Risk**: tuple rebuilding changes a case id and hides a dropped case → **Mitigation**: parametrized values are constructed to be identical; the collected ids are compared, not only the counts.
- **Risk**: the config-stem rule for the agent.toml section key fails for a future server → **Mitigation**: the dependency on the mcpconv001 test, which asserts the rule for every server, and the existing agent.toml drift test in the same module.
- **Risk**: `pytest --collect-only` ids differ because `ids=` are derived from the table order → **Mitigation**: keep the inventory order stable (sorted by module) and compare as sets.
- **Risk**: mdq's `__main__` entry makes `_ONCE_SERVERS` differ from the plain inventory → **Mitigation**: one explicit override for the mdq row, with a comment naming the reason.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the inventory helper and the drift tests | Completed | — | 20261222-235849 |  |
| 2 | Migrate the three module-only lists | Completed | — | 20261222-235849 |  |
| 3 | Migrate the five lists that carry per-server data | Completed | — | 20261222-235849 |  |
| 4 | Verify collected ids, taxonomy, static checks, and gates | Completed | — | 20261222-235849 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-233522_01_tests_mcp_servers__server_inventory.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261222-233522_03_tests_mcp_servers_test_server_idempotency_boundary.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261222-233522_04_tests_mcp_servers_test_server_logging_sinks.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261222-233522_05_tests_mcp_servers_test_posture_gate_start_path.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261222-233522_06_tests_mcp_servers_test_route_inventory.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261222-233522_07_tests_mcp_servers_test_posture_gate_characterization.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261222-233522_08_tests_mcp_servers_test_server_log_paths.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261222-233522_09_tests_mcp_servers_test_config_isolation_import.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261222-233522_10_tests_agent_test_http_lifecycle_env_allowlist_integration.py.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-100229_mcpconv002_server-inventory-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-221207
- **Evidence revision**: 067f039f3b83a91d6845ebb0598a493863cdf546
- **Related target files**: `tests/mcp_servers/_server_inventory.py`, `tests/mcp_servers/test_server_inventory_drift.py`, `tests/mcp_servers/test_server_idempotency_boundary.py`, `tests/mcp_servers/test_server_logging_sinks.py`, `tests/mcp_servers/test_posture_gate_start_path.py`, `tests/mcp_servers/test_route_inventory.py`, `tests/mcp_servers/test_posture_gate_characterization.py`, `tests/mcp_servers/test_server_log_paths.py`, `tests/mcp_servers/test_config_isolation_import.py`, `tests/agent/test_http_lifecycle_env_allowlist_integration.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (shared inventory helper); discovery at `scripts/mcp_launcher.py:159`, silent skips at `:183-193` | `tests/mcp_servers/_server_inventory.py` | 1, 4 | AC-1 | `tests/mcp_servers/test_server_inventory_drift.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (drift test); `ENTRIES` at `deploy/build_binaries.sh:160-171`, length-only check at `tests/mcp_servers/test_config_isolation_import.py:344` | `tests/mcp_servers/test_server_inventory_drift.py` | 1, 4 | AC-2 | `tests/mcp_servers/test_server_inventory_drift.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (migrate the module lists); lists located in Step 2 at the line numbers of Background | `tests/mcp_servers/test_server_idempotency_boundary.py` | 2, 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_idempotency_boundary.py` | Confirmed by repository evidence |
| REQ-004 | Constraints and Acceptance Criteria (no production change, markers, taxonomy, same assertions) | `tests/mcp_servers/test_server_idempotency_boundary.py` | 2, 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_idempotency_boundary.py` | Explicit in issue |
| REQ-003 | Required Changes (migrate the module lists); lists located in Step 2 at the line numbers of Background | `tests/mcp_servers/test_server_logging_sinks.py` | 2, 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_logging_sinks.py` | Confirmed by repository evidence |
| REQ-004 | Constraints and Acceptance Criteria (no production change, markers, taxonomy, same assertions) | `tests/mcp_servers/test_server_logging_sinks.py` | 2, 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_logging_sinks.py` | Explicit in issue |
| REQ-003 | Required Changes (migrate the module lists); lists located in Step 2 at the line numbers of Background | `tests/mcp_servers/test_posture_gate_start_path.py` | 2, 4 | AC-3, AC-4 | `tests/mcp_servers/test_posture_gate_start_path.py` | Confirmed by repository evidence |
| REQ-004 | Constraints and Acceptance Criteria (no production change, markers, taxonomy, same assertions) | `tests/mcp_servers/test_posture_gate_start_path.py` | 2, 4 | AC-3, AC-4 | `tests/mcp_servers/test_posture_gate_start_path.py` | Explicit in issue |
| REQ-003 | Required Changes (migrate the module lists); lists located in Step 2 at the line numbers of Background | `tests/mcp_servers/test_route_inventory.py` | 3, 4 | AC-3, AC-4 | `tests/mcp_servers/test_route_inventory.py` | Confirmed by repository evidence |
| REQ-004 | Constraints and Acceptance Criteria (no production change, markers, taxonomy, same assertions) | `tests/mcp_servers/test_route_inventory.py` | 3, 4 | AC-3, AC-4 | `tests/mcp_servers/test_route_inventory.py` | Explicit in issue |
| REQ-003 | Required Changes (migrate the module lists); lists located in Step 2 at the line numbers of Background | `tests/mcp_servers/test_posture_gate_characterization.py` | 3, 4 | AC-3, AC-4 | `tests/mcp_servers/test_posture_gate_characterization.py` | Confirmed by repository evidence |
| REQ-004 | Constraints and Acceptance Criteria (no production change, markers, taxonomy, same assertions) | `tests/mcp_servers/test_posture_gate_characterization.py` | 3, 4 | AC-3, AC-4 | `tests/mcp_servers/test_posture_gate_characterization.py` | Explicit in issue |
| REQ-003 | Required Changes (migrate the module lists); lists located in Step 2 at the line numbers of Background | `tests/mcp_servers/test_server_log_paths.py` | 3, 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_log_paths.py` | Confirmed by repository evidence |
| REQ-004 | Constraints and Acceptance Criteria (no production change, markers, taxonomy, same assertions) | `tests/mcp_servers/test_server_log_paths.py` | 3, 4 | AC-3, AC-4 | `tests/mcp_servers/test_server_log_paths.py` | Explicit in issue |
| REQ-003 | Required Changes (migrate the module lists); lists located in Step 2 at the line numbers of Background | `tests/mcp_servers/test_config_isolation_import.py` | 3, 4 | AC-3, AC-4 | `tests/mcp_servers/test_config_isolation_import.py` | Confirmed by repository evidence |
| REQ-004 | Constraints and Acceptance Criteria (no production change, markers, taxonomy, same assertions) | `tests/mcp_servers/test_config_isolation_import.py` | 3, 4 | AC-3, AC-4 | `tests/mcp_servers/test_config_isolation_import.py` | Explicit in issue |
| REQ-003 | Required Changes (migrate the module lists); lists located in Step 2 at the line numbers of Background | `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | 3, 4 | AC-3, AC-4 | `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Confirmed by repository evidence |
| REQ-004 | Constraints and Acceptance Criteria (no production change, markers, taxonomy, same assertions) | `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | 3, 4 | AC-3, AC-4 | `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-233522 -->
