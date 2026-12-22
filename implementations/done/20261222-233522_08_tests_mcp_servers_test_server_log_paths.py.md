## Goal
- Key the pinned log-name table by module and check it against the shared inventory (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/test_server_log_paths.py` only.
- Not in scope: any assertion or marker of the module, `scripts/`, other test modules.

## Assumptions
- The helper `tests/mcp_servers/_server_inventory.py` is created by the earlier-`seq` procedure of this Plan; the names used here are resolved from that sibling.
- Baseline first: before editing, capture the collected ids with `uv run pytest tests/mcp_servers/test_server_log_paths.py --collect-only -q` into a temporary file outside the repository; the after-edit ids are compared as sets (order follows the inventory's sorted order and may differ).
- The module carries `pytestmark = pytest.mark.characterization` (`tests/mcp_servers/test_server_log_paths.py:12`); it stays. The names (including `rag-mcp.log` for rag-pipeline) are pinned data and stay literal.
- No other open Plan targets this file.

## Design decisions
- The parametrized values are rebuilt from the inventory so that each tuple equals today's, hence the same case ids; no assertion is changed.
- Per-server characterization data stays literal in the module and, where present, is keyed by module and checked against the inventory.

## Alternatives considered
- N/A: the approach is fixed by the Plan (shared helper, tables kept and checked).

## Implementation
### Target file
`tests/mcp_servers/test_server_log_paths.py`

### Procedure
1. Capture the baseline ids. 2. Turn the row tuple into a dict keyed by module. 3. Iterate the inventory in the existing test. 4. Add the coverage test. 5. Run and compare.

### Method
- Add `from tests.mcp_servers._server_inventory import assert_table_covers_inventory, server_modules`.
- Replace `_SERVER_LOG_ROWS` (`tests/mcp_servers/test_server_log_paths.py:14`) with `_LOG_NAMES` (new): `dict[str, tuple[str, str]]` mapping module to `(expected_name, expected_file)` with today's ten rows verbatim.
- In `test_server_modules_name_their_log_files` (`:32`) iterate `for module_path in server_modules()` and unpack `expected_name, expected_file = _LOG_NAMES[module_path]`; the body is otherwise unchanged (including the rag-pipeline `SERVER_LOG_STEM` check).
- Add `test_log_name_table_covers_every_server` (new) calling `assert_table_covers_inventory(_LOG_NAMES, "_LOG_NAMES")`.

### Details
- The existing single test keeps its name; the module gains one test.

## Compatibility considerations
- N/A: test-only change; the covered servers and the assertions are unchanged.

## Security considerations
- N/A: no input, secret, or permission is involved.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_server_log_paths.py` | The module before and after the edit | `uv run pytest tests/mcp_servers/test_server_log_paths.py -q` and `uv run pytest tests/mcp_servers/test_server_log_paths.py --collect-only -q` | Passes; the collected ids equal the baseline as sets, and the count is not lower |
| Static and taxonomy | ruff, mypy, taxonomy | `uv run ruff check tests/mcp_servers/test_server_log_paths.py`, `uv run mypy tests/mcp_servers/test_server_log_paths.py`, `uv run python tools/check_test_taxonomy.py` | Clean |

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
- **Related target files**: `tests/mcp_servers/test_server_log_paths.py`
