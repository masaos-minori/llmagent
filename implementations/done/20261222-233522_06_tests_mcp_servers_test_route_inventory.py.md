## Goal
- Build `_APPS` from the shared inventory with the default approved GET set and the one file-read override (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/test_route_inventory.py` only.
- Not in scope: any assertion or marker of the module, `scripts/`, other test modules.

## Assumptions
- The helper `tests/mcp_servers/_server_inventory.py` is created by the earlier-`seq` procedure of this Plan; the names used here are resolved from that sibling.
- Baseline first: before editing, capture the collected ids with `uv run pytest tests/mcp_servers/test_route_inventory.py --collect-only -q` into a temporary file outside the repository; the after-edit ids are compared as sets (order follows the inventory's sorted order and may differ).
- Only the file-read row differs from `DEFAULT_APPROVED_NON_EXECUTION_GET`; that override stays literal and documented.
- No other open Plan targets this file.

## Design decisions
- The parametrized values are rebuilt from the inventory so that each tuple equals today's, hence the same case ids; no assertion is changed.
- Per-server characterization data stays literal in the module and, where present, is keyed by module and checked against the inventory.

## Alternatives considered
- N/A: the approach is fixed by the Plan (shared helper, tables kept and checked).

## Implementation
### Target file
`tests/mcp_servers/test_route_inventory.py`

### Procedure
1. Capture the baseline ids. 2. Replace the list with a comprehension over the inventory plus the override. 3. Run and compare.

### Method
- Add `from tests.mcp_servers._server_inventory import server_modules` to the existing `tests.mcp_servers` import block.
- Define `_READ_APP` (new) as the file-read module path and `_READ_APPROVED` (new) as `{"/health", "/v1/tools", "/list_allowed_directories"}`.
- Replace the ten-row list `_APPS` (`tests/mcp_servers/test_route_inventory.py:27`) with a list comprehension over `server_modules()` that yields `set(_READ_APPROVED)` for `_READ_APP` (new) and `set(DEFAULT_APPROVED_NON_EXECUTION_GET)` otherwise; keep the `Sequence[tuple[str, set[str]]]` annotation; replace the "Keep this list in step" comment.

### Details
- `test_route_inventory` at `:50` is unchanged; the second test (the negative self-check) does not use the list.

## Compatibility considerations
- N/A: test-only change; the covered servers and the assertions are unchanged.

## Security considerations
- N/A: no input, secret, or permission is involved.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_route_inventory.py` | The module before and after the edit | `uv run pytest tests/mcp_servers/test_route_inventory.py -q` and `uv run pytest tests/mcp_servers/test_route_inventory.py --collect-only -q` | Passes; the collected ids equal the baseline as sets, and the count is not lower |
| Static and taxonomy | ruff, mypy, taxonomy | `uv run ruff check tests/mcp_servers/test_route_inventory.py`, `uv run mypy tests/mcp_servers/test_route_inventory.py`, `uv run python tools/check_test_taxonomy.py` | Clean |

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
- **Related target files**: `tests/mcp_servers/test_route_inventory.py`
