## Goal
- Build `_SERVERS` and `_ONCE_SERVERS` from the shared inventory, check `_TOKEN_VARS` against it, and make the `ENTRIES` test compare sets instead of lengths (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/test_config_isolation_import.py` only.
- Not in scope: any assertion or marker of the module, `scripts/`, other test modules.

## Assumptions
- The helper `tests/mcp_servers/_server_inventory.py` is created by the earlier-`seq` procedure of this Plan; the names used here are resolved from that sibling.
- Baseline first: before editing, capture the collected ids with `uv run pytest tests/mcp_servers/test_config_isolation_import.py --collect-only -q` into a temporary file outside the repository; the after-edit ids are compared as sets (order follows the inventory's sorted order and may differ).
- `_TOKEN_VARS` stays a literal list (pinned environment variable names); a new test derives the expected names from the inventory and compares.
- The mdq `_ONCE_SERVERS` row is the one override: its entry module is the package `mcp_servers.mdq` (`__main__.py`) while the gated module is `mcp_servers.mdq.mdq_server`.
- No other open Plan targets this file.

## Design decisions
- The parametrized values are rebuilt from the inventory so that each tuple equals today's, hence the same case ids; no assertion is changed.
- Per-server characterization data stays literal in the module and, where present, is keyed by module and checked against the inventory.

## Alternatives considered
- N/A: the approach is fixed by the Plan (shared helper, tables kept and checked).

## Implementation
### Target file
`tests/mcp_servers/test_config_isolation_import.py`

### Procedure
1. Capture the baseline ids. 2. Rebuild `_SERVERS`. 3. Rebuild `_ONCE_SERVERS` with the override. 4. Add the token-variable test. 5. Replace the length check. 6. Run and compare.

### Method
- Add `from tests.mcp_servers._server_inventory import config_key, discovered_servers`.
- Replace the ten-row `_SERVERS` (`tests/mcp_servers/test_config_isolation_import.py:22`) with `[(meta.module, meta.own_config_file) for meta in discovered_servers()]`.
- Define `_ENTRY_OVERRIDES` (new): `{"mcp_servers.mdq.mdq_server": "mcp_servers.mdq"}` with a comment naming the `__main__.py` reason, and replace the ten-row `_ONCE_SERVERS` (`:139`) with `[(_ENTRY_OVERRIDES.get(meta.module, meta.module), meta.module, meta.own_config_file) for meta in discovered_servers()]`, keeping its `list[tuple[str, str, str]]` annotation and its comment.
- Add `test_token_vars_match_the_inventory` (new): `{f"MCP_{config_key(meta).upper()}_AUTH_TOKEN" for meta in discovered_servers()} == set(_TOKEN_VARS)`.
- In `test_entries_table_matches_the_server_classes` (`:344`) replace `assert len(entries) == len(_SERVERS)` with an equality of the sets `{(module, class_name, config_file)}` from `_entries()` and from the inventory; keep the per-entry `own_config_file` loop.

### Details
- Consumers of `_SERVERS` (`:201`), `_ONCE_SERVERS` (`:258`, `:290`), and `_TOKEN_VARS` (`:70`) are unchanged. The module's `usefixtures("firejail_on_path")` mark and the subprocess scripts are untouched.

## Compatibility considerations
- N/A: test-only change; the covered servers and the assertions are unchanged.

## Security considerations
- N/A: no input, secret, or permission is involved.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_config_isolation_import.py` | The module before and after the edit | `uv run pytest tests/mcp_servers/test_config_isolation_import.py -q` and `uv run pytest tests/mcp_servers/test_config_isolation_import.py --collect-only -q` | Passes; the collected ids equal the baseline as sets, and the count is not lower |
| Static and taxonomy | ruff, mypy, taxonomy | `uv run ruff check tests/mcp_servers/test_config_isolation_import.py`, `uv run mypy tests/mcp_servers/test_config_isolation_import.py`, `uv run python tools/check_test_taxonomy.py` | Clean |

## Completion criteria
- The module holds no literal ten-module list (AC-3) and passes with its previous assertions (AC-4).
- The collected ids equal the baseline as sets, and no marker is removed.
- `git diff --stat -- scripts` is empty.

## Out of Scope
- `scripts/`; changing any assertion, marker, or expected value; other test modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-235837 | 20261222-235837 | implemented; ruff and format clean |
| 2 | Compare the collected ids before and after and run the module (Validation plan) | Completed | 20261222-235837 | 20261222-235837 | before/after case ids compared (same set; 07,08,09 add one test each); module tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-235837 | 20261222-235837 | ruff, taxonomy, gates pass; full suite 20378 passed, 3 failed (mdq, also fail at HEAD); scripts diff empty; detect_stale_references flags the (new) file now that it exists |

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
- **Requirement ID**: REQ-003 (take the server list from the shared helper), REQ-004 (no assertion weakened, case ids preserved)
- **Source issue**: issues/20261222-100229_mcpconv002_server-inventory-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221207_mcpconv002_server-inventory-source.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-233522
- **Related target files**: `tests/mcp_servers/test_config_isolation_import.py`
