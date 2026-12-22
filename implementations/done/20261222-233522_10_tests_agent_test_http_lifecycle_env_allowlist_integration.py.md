## Goal
- Build `_SERVER_ENTRY_MODULES` from the shared inventory, keyed by the config file stem (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/agent/test_http_lifecycle_env_allowlist_integration.py` only.
- Not in scope: any assertion or marker of the module, `scripts/`, other test modules.

## Assumptions
- The helper `tests/mcp_servers/_server_inventory.py` is created by the earlier-`seq` procedure of this Plan; the names used here are resolved from that sibling.
- Baseline first: before editing, capture the collected ids with `uv run pytest tests/agent/test_http_lifecycle_env_allowlist_integration.py --collect-only -q` into a temporary file outside the repository; the after-edit ids are compared as sets (order follows the inventory's sorted order and may differ).
- The agent.toml section key equals the config file stem for all ten servers (enforced by the mcpconv001 test), so `config_key` is the key; hyphens are not replaced. The existing drift test `test_server_entry_mapping_covers_every_subprocess_server` (`:459`) stays and still checks the mapping against `config/agent.toml`.
- A cross-directory import of a `tests.mcp_servers` helper has a precedent (`tests/agent/test_tool_approval_preflight.py:64`).
- This is the highest-churn row (6 commits in 30 days): read the file fresh before editing.
- No other open Plan targets this file.

## Design decisions
- The parametrized values are rebuilt from the inventory so that each tuple equals today's, hence the same case ids; no assertion is changed.
- Per-server characterization data stays literal in the module and, where present, is keyed by module and checked against the inventory.

## Alternatives considered
- N/A: the approach is fixed by the Plan (shared helper, tables kept and checked).

## Implementation
### Target file
`tests/agent/test_http_lifecycle_env_allowlist_integration.py`

### Procedure
1. Capture the baseline ids. 2. Replace the dict. 3. Run and compare.

### Method
- Add `from tests.mcp_servers._server_inventory import config_key, discovered_servers` with the other first-party imports.
- Replace the ten-entry dict `_SERVER_ENTRY_MODULES` (`tests/agent/test_http_lifecycle_env_allowlist_integration.py:112`) with `{config_key(meta): meta.module for meta in discovered_servers()}`, keeping the `dict[str, str]` annotation, and update its comment to say the mapping comes from the inventory.

### Details
- The uses at `:460`, `:465`, `:529`, and `:559` are unchanged.

## Compatibility considerations
- N/A: test-only change; the covered servers and the assertions are unchanged.

## Security considerations
- N/A: no input, secret, or permission is involved.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | The module before and after the edit | `uv run pytest tests/agent/test_http_lifecycle_env_allowlist_integration.py -q` and `uv run pytest tests/agent/test_http_lifecycle_env_allowlist_integration.py --collect-only -q` | Passes; the collected ids equal the baseline as sets, and the count is not lower |
| Static and taxonomy | ruff, mypy, taxonomy | `uv run ruff check tests/agent/test_http_lifecycle_env_allowlist_integration.py`, `uv run mypy tests/agent/test_http_lifecycle_env_allowlist_integration.py`, `uv run python tools/check_test_taxonomy.py` | Clean |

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
- **Related target files**: `tests/agent/test_http_lifecycle_env_allowlist_integration.py`
