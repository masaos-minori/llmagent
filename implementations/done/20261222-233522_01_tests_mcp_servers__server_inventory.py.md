## Goal
- Add the one shared test helper that returns the discovered MCP servers, fails when discovery silently omits a server (REQ-001: import-free inventory with an omission guard), and add the drift test module as its companion (REQ-002: `ENTRIES`, discovery, and a synthetic extra server must agree with the inventory).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new helper `tests/mcp_servers/_server_inventory.py`; the companion `tests/mcp_servers/test_server_inventory_drift.py` (new).
- Not in scope: any change under `scripts/`; how `deploy/deploy.sh` or `deploy/build_binaries.sh` list servers (the drift test only reads `ENTRIES`); the migrations of the eight test modules (their own documents).

## Assumptions
- The inventory source is `mcp_launcher.discover_server_metadata()`: it already defines a server as an `MCPServer` subclass in a `*_server.py` file and imports nothing (`scripts/mcp_launcher.py:159`). It reads the module globals `_SERVERS_DIR` and `_SCRIPTS_DIR` (`scripts/mcp_launcher.py:29-30`) and takes no parameter, so a synthetic tree is supplied by temporarily rebinding those two globals inside the helper with `unittest.mock.patch.object`; the real tree is never edited.
- Discovery silently skips a class whose `server_name`, `own_config_file`, or `http_port` is not a literal, and overwrites a duplicate key (`scripts/mcp_launcher.py:183-193`). The omission guard therefore counts `MCPServer` subclasses with its own small `ast` pass over every `*_server.py` file and compares the count with the number of discovered entries; a duplicate key also shows as a shortfall.
- Per-server characterization data (labels, log file names, approved GET sets, token variables) stays literal in each migrated test; this helper provides only the server list.
- The agent.toml section key equals the config file stem (`own_config_file` without `_mcp_server.toml`): all ten servers satisfy it and the mcpconv001 test enforces it, so `config_key` (new) applies that rule explicitly.
- Overlap judgment: no other open Plan targets these two files. The helper is consumed by the eight migration documents of this Plan, which run after this one by `seq`.
- Plan UNK-01 (non-blocking): two further ten-server lists (`tests/agent/services/test_mcp_tool_discovery.py::_IN_SCOPE_SERVERS` and the three-server `tests/mcp_servers/file/test_mcp_tools_validation.py::_MCP_SERVERS`) are outside this Plan; the recommendation is a follow-up Issue and nothing here touches them.

## Design decisions
- The helper wraps the launcher discovery instead of re-implementing it, so a server is defined once (by the launcher); it adds only the guard and stable ordering (sorted by module path), which keeps parametrized case ids comparable as sets.
- Every function that reads the tree takes an optional `scripts_dir`, so the drift test feeds a temporary tree through the same code path the real run uses.
- Check functions return a list of problem strings and the assertion wrappers join them, so each negative case can assert on the message (the pattern of `tests/mcp_servers/test_server_key_declaration.py`).

## Alternatives considered
- Reuse the glob of `tests/mcp_servers/test_require_auth_token.py`: it finds files, not classes, and derives keys by a directory rule.
- Read the list from `config/agent.toml`: it lists configured servers, not code, so an unconfigured server would escape.
- Add a public accessor to `mcp_launcher.py`: rejected, the Plan changes no production file.

## Implementation
### Target file
`tests/mcp_servers/_server_inventory.py` (new)

### Procedure
1. Create the helper module with the public names below.
2. Create the companion drift test.
3. Run both and the taxonomy check.

### Method
- Imports: `ast`, `contextlib`, `unittest.mock.patch.object`, `pathlib.Path`, `mcp_launcher` (and `ServerMeta` from it). No server package is imported.
- `discovered_servers` (new): `discovered_servers(scripts_dir: Path | None = None) -> list[ServerMeta]` runs `discover_server_metadata()` (with the two globals rebound when `scripts_dir` is given), calls `assert_discovery_complete` (new), and returns the entries sorted by `module`.
- `server_modules` (new): the sorted module paths. `server_classes` (new): `(module, class_name)` pairs in the same order.
- `config_key` (new): `config_key(meta: ServerMeta) -> str` returns `meta.own_config_file.removesuffix("_mcp_server.toml")`.
- `count_server_subclasses` (new): `count_server_subclasses(scripts_dir: Path | None = None) -> int` parses every `*_server.py` under `<scripts_dir>/mcp_servers` and counts top-level classes with a base named `MCPServer`; an unparsable file raises, it is not skipped.
- `omission_problems` (new) and `assert_discovery_complete` (new): the first returns a list naming the discovered count and the subclass count when they differ; the second raises `AssertionError` with the joined text.
- `coverage_problems` (new) and `assert_table_covers_inventory` (new): `assert_table_covers_inventory(table_modules, table_name)` compares the set of keys with `server_modules()` and names the missing and the extra modules, using the table name in the message.

### Details
- Sketch of the guard:
  ```python
  def omission_problems(found: int, subclasses: int) -> list[str]:
      if found == subclasses:
          return []
      return [f"discovery returned {found} servers but the tree holds {subclasses} MCPServer subclasses"]
  ```
- The rebinding context is local to `discovered_servers` (new) and `count_server_subclasses` (new); with `scripts_dir=None` nothing is patched.

### Companion test files
- `tests/mcp_servers/test_server_inventory_drift.py` (new)
  - Procedure: add `entries_problems(entries, inventory)` (new) comparing the set of `(module, class, config file)` parsed from the `ENTRIES` block of `deploy/build_binaries.sh` (the same parse as `_entries` in `tests/mcp_servers/test_config_isolation_import.py`) with the inventory; add tests that the real `ENTRIES` equals the inventory, that discovery equals the subclass count on the real tree, and negative tests: an `ENTRIES` set lacking one server fails, a synthetic tree with an extra `*_server.py` makes `discovered_servers` (new) return eleven entries and an `ENTRIES` comparison fail, and a synthetic subclass whose `http_port` is not a literal makes `assert_discovery_complete` (new) fail.
  - Validation: `uv run pytest tests/mcp_servers/test_server_inventory_drift.py -q` passes on the real tree and every negative case fails the check as designed (AC-1, AC-2).

## Compatibility considerations
- Test-only files; no public contract changes. The helper has no importer until the migration documents run.

## Security considerations
- The helper reads source files and writes nothing; the synthetic trees live under `tmp_path`.

## Rollback considerations
- Revert the commit; the migrated modules (later documents) must be reverted with it because they import the helper.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_server_inventory_drift.py` | Unit on the real tree plus synthetic trees | `uv run pytest tests/mcp_servers/test_server_inventory_drift.py -q` | Passes; each negative case fails its check |
| Taxonomy | Static check | `uv run python tools/check_test_taxonomy.py` | No finding for the two new modules |
| Static | ruff and mypy on the two files | `uv run ruff check tests/mcp_servers/_server_inventory.py tests/mcp_servers/test_server_inventory_drift.py` and `uv run mypy tests/mcp_servers/_server_inventory.py tests/mcp_servers/test_server_inventory_drift.py` | Clean |

## Completion criteria
- The helper returns ten servers on the current tree, imports no server module, and `assert_discovery_complete` (new) raises for a synthetic subclass discovery cannot read (AC-1).
- The drift test passes on the real tree and fails for the three synthetic cases (AC-2).
- `git diff --stat -- scripts` is empty.

## Out of Scope
- `scripts/`; the deploy scripts' server lists; the `cp` lines of `deploy/deploy.sh`; the eight migrations; `test_mcp_launcher.py::_EXPECTED_KEYS`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the helper described in Implementation > Procedure/Method/Details | Completed | 20261222-235837 | 20261222-235837 | implemented; ruff and format clean |
| 2 | Add the companion drift test and its synthetic negative cases | Completed | 20261222-235837 | 20261222-235837 | before/after case ids compared (same set; 07,08,09 add one test each); module tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the taxonomy check | Completed | 20261222-235837 | 20261222-235837 | ruff, taxonomy, gates pass; full suite 20378 passed, 3 failed (mdq, also fail at HEAD); scripts diff empty; detect_stale_references flags the (new) file now that it exists |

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
- **Requirement ID**: REQ-001 (import-free server inventory with an omission guard), REQ-002 (drift test for `ENTRIES`, discovery, and a synthetic extra server)
- **Source issue**: issues/20261222-100229_mcpconv002_server-inventory-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221207_mcpconv002_server-inventory-source.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-233522
- **Related target files**: `tests/mcp_servers/_server_inventory.py`, `tests/mcp_servers/test_server_inventory_drift.py`
