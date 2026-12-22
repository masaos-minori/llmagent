# Derive the MCP server inventory from one source for the cross-server tests

## Priority
Medium

## Summary
Twelve test modules each hardcode the list of ten MCP server modules, and `deploy/build_binaries.sh` carries an eleventh list. Provide one inventory derived from `mcp_launcher.discover_server_metadata()` for the tests, and add a test that fails when the hardcoded build entries or any test list no longer match the servers present under `scripts/mcp_servers`.

## Background
Evidence labels follow `skills/DESIGN.md`. Checked on 2026-12-22.

- `Explicit in code`: these test files reference the server modules by dotted name (module reference counts in parentheses): `tests/mcp_servers/conftest.py` (6), `test_config_isolation_import.py` (31), `test_mcp_launcher.py` (4), `test_mdq_audit.py` (2), `test_posture_gate_characterization.py` (10), `test_posture_gate_start_path.py` (13), `test_route_inventory.py` (10), `test_server_idempotency_boundary.py` (11), `test_server_log_paths.py` (10), `test_server_logging_sinks.py` (10), `test_require_auth_token.py` (1), and `tests/agent/test_http_lifecycle_env_allowlist_integration.py` (10).
- `Explicit in code`: `tests/mcp_servers/test_route_inventory.py` states in a comment "Keep this list in step with the apps in scripts/mcp_servers", so the sync is manual.
- `Explicit in code`: `scripts/mcp_launcher.py::discover_server_metadata()` finds every `MCPServer` subclass in `scripts/mcp_servers/**/*_server.py` by AST, without importing. `tests/mcp_servers/test_mcp_launcher.py::test_static_scan_finds_the_ten_servers` pins the discovered key set.
- `Explicit in code`: `deploy/build_binaries.sh` lists the servers in its `ENTRIES` array, and `tests/mcp_servers/test_config_isolation_import.py` reads that array.
- `Explicit in code`: `tests/mcp_servers/test_tool_schema_contract.py` lists tool modules in `_TOOL_LIST_MODULES` (thirteen entries, one per tools module) and checks tool-name coverage against `shared/tool_constants.py`.
- Consequence (`Strongly implied by code`): adding an eleventh server does not fail any test unless the author remembers to extend each list; a server missing from a list silently escapes that cross-server check.

## Problem
Cross-server rules (posture gate, route inventory, auth token, log paths, idempotency boundary) are enforced only for the servers each test hardcodes. A new server can escape them without any test failing.

## Reason for Change
The ten-server rules are the main guard of the common MCP design. Their coverage should follow the code, not a hand-maintained list. It is not time-sensitive: the lists match today.

## Implementation Intent
- Treat the AST discovery in `mcp_launcher.py` as the inventory source: it already defines what a server is (an `MCPServer` subclass in a `*_server.py` file) and needs no import.
- Add a small test helper that returns the discovered servers (module, class, config file) and let the cross-server tests parametrize over it, keeping any per-server data they need (approved GET paths, token variable names, expected labels) in the test itself, keyed by server.
- Add one drift test: the discovered set equals the set named in `deploy/build_binaries.sh` `ENTRIES`, and every test table keyed by server contains exactly the discovered servers.
- Migrate the test modules one at a time; do not change what any of them asserts.

## Target Files or Areas
- `tests/mcp_servers/` (the files listed above, plus one new helper module)
- `tests/agent/test_http_lifecycle_env_allowlist_integration.py`
- `scripts/mcp_launcher.py` (read only, unless the helper needs a public accessor)

## Required Changes
- Add the shared inventory helper.
- Add the drift test covering `ENTRIES` and the per-server test tables.
- Migrate the module lists of the test files above to the helper, one file per commit-sized step.

## Constraints
- The discovery must stay import-free; no server module may be imported to build the inventory.
- No change to production code in `scripts/mcp_servers/`.
- Tests marked `repo_scan` or `contract` keep their markers.
- `tools/check_test_taxonomy.py` must stay green.

## Acceptance Criteria
- Removing a server from any migrated test's data table, or adding a synthetic `*_server.py` subclass, fails the drift test.
- All migrated tests still pass with the same assertions as before.
- No test module hardcodes the ten-server module list except the helper's expected-key set in the drift test, if that is kept.

## Testing Expectations
- Run each migrated test module before and after, and compare the collected test ids (the parametrized set must not shrink).
- Unit test for the drift check with a synthetic extra server.
- `uv run python tools/check_test_taxonomy.py`, ruff, mypy (`tests/eventbus` is the only test directory in the CI mypy run; run mypy explicitly on `tests/mcp_servers` once).

## Documentation Impact
Not required for behavior. If `mcp_06_12` or `mcp_06_04_verification-methods.md` names the per-test server lists, update that sentence; otherwise none.

## Out of Scope
- Changing how `deploy/deploy.sh` or `deploy/build_binaries.sh` list servers.
- Adding or removing a server.
- The tool-module list in `test_tool_schema_contract.py` (it enumerates tools modules, not servers).

## Dependencies
- Related, same directory and files: issues/20261222-100228_mcpconv001_server-key-declaration.md (adds one test) and issues/20261222-100230_mcpconv003_port-agreement-check.md (adds one test). No ordering requirement.

## Unresolved Questions
- Needs confirmation: whether `test_posture_gate_start_path.py` and `test_config_isolation_import.py` rely on a server order or on server-specific monkeypatching that makes parametrizing over a generic inventory unsafe.
- Decision needed: whether the drift test should also check `deploy/deploy.sh` config copy lines, or leave that to a separate check.

## AI Implementation Instruction
- Migrate one test module at a time and run it before moving on.
- Do not weaken or drop an assertion to make a migration pass.
- Do not edit production modules.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-100229
- **Related target files**: `tests/mcp_servers/conftest.py`, `tests/mcp_servers/test_route_inventory.py`, `tests/mcp_servers/test_posture_gate_characterization.py`, `tests/mcp_servers/test_config_isolation_import.py`, `scripts/mcp_launcher.py`, `deploy/build_binaries.sh`
