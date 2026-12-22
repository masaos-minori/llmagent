## Goal

Turn `configure_control` into a pure injection seam: it takes the store handle instead of a `DedupStoreConfig`, opens nothing itself, and its docstrings state the single-handle rule (REQ-001, one store handle per server process; REQ-002, the rule is stated; REQ-003, control-plane semantics unchanged; REQ-005, import boundary kept).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- UNK-01 and UNK-02 proceed with the plan's recommended owner decisions: the second handle was not an intended isolation boundary (injection route), and no `atexit`/shutdown close hook is added.
- Overlap with `plans/20261221-140325_mcpstartrev005_control-handle-docstring-claim.md` on this file is compatible by construction (Plan 005's recorded judgment): this document produces the new `created_epoch_for` paragraph; plan 005 later adds its naming addendum on top of it in memo order.
- `scripts/mcp_servers/dispatch.py` and `scripts/shared/mcp_dedup.py` are reference-only (no change).

## Design decisions

- Signature becomes `configure_control(token, store, server_name)` with `store: DedupStore | None`; the `if dedup_config is None` closed-path branch becomes `if store is None` with the warning naming the missing handle (Plan Assumptions: no test or doc pins the current wording, checked in Step 2).
- Only `open_dedup_store` and `DedupStoreConfig` leave the `shared.mcp_dedup` import block; `CallStateView`, `DedupLeaseConflict`, and `DedupStore` stay (they are still used by other functions).

## Alternatives considered
N/A: the shutdown-hook shape (both handles closed) is recorded in UNK-01 as the owner override and is not chosen.

## Implementation
### Target file
`scripts/mcp_servers/control_api.py`

### Procedure
Replace the config parameter with the handle parameter, drop the store-opening line and the two unused imports, and restate the two docstrings.

### Method
- Change `configure_control` (`scripts/mcp_servers/control_api.py:72-87`) to take `store: DedupStore | None`; set `_control_store = store` after the empty-token guard; delete the `if dedup_config is None` config check and the `_control_store = open_dedup_store(dedup_config)` line, keeping a `store is None` warning that control paths stay closed.
- Remove `DedupStoreConfig` and `open_dedup_store` from the `shared.mcp_dedup` import block (`scripts/mcp_servers/control_api.py:31-37`).
- Module docstring (`scripts/mcp_servers/control_api.py:9-10`): replace "This module opens its own store handle from the validated `[dedup]` config" with the single-handle rule — the module reads through the store handle injected by `run_http` via `configure_control` and never opens a store handle; the import-boundary sentence stays verbatim (REQ-005).
- `created_epoch_for` docstring (`scripts/mcp_servers/control_api.py:120-126`): replace "read through the store handle this module already opens" and "never opens a second store handle" with reads through the handle injected by `configure_control`; the module never opens a store handle.

### Details
- The empty-token fail-closed order (401, warning naming the closed paths) and the 503 `store_unavailable` branch (`scripts/mcp_servers/control_api.py:168-170`) are untouched (REQ-003).
- `configure_control`'s docstring summary line is adjusted to name the handle parameter; no other function signature changes.

## Compatibility considerations

- The four call sites (`scripts/mcp_servers/server.py:405`, `tests/mcp_servers/test_call_state_api.py:68` `:164`, `tests/integration/conftest.py:326`) are updated by documents 02/03/04 of this Plan; until they land the suite is red between commits, so commit order follows this Plan's phases (1, then 2, then 3).
- No symbol is renamed or removed besides the two dropped imports (Plan Design consumer scan).

## Security considerations

- Token handling is unchanged: `register_secret(token)` stays after the empty-token guard; response payloads and error codes are unchanged (REQ-003).

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_call_state_api.py` — auth pins `:141-170` and the created-epoch pin `:390-399` green after documents 03's fixture change lands (Plan Validation plan row 1).
- `uv run lint-imports` (no new edge for `control_api`) and `uv run python tools/run_validation_gates.py` (fast mode); ruff clean with the unused imports removed (AC-5).

## Completion criteria

- `configure_control` accepts a `DedupStore | None` handle, opens no store, both docstrings state the single-handle rule, and `open_dedup_store` no longer appears in this module.

## Out of Scope

- The `run_http` call-site change (document 02), the test changes (documents 03/04), and plan 005's docstring addendum.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | No test-file change in this document |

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
- **Requirement ID**: REQ-001 (one store handle per server process), REQ-002 (the single-handle rule stated), REQ-003 (control-plane semantics unchanged), REQ-005 (import boundary kept)
- **Source issue**: `issues/done/20261221-035103_mcpstartrev002_dedup-dual-store-handles.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-134718_mcpstartrev002_dedup-dual-store-handles.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-104835
- **Related target files**: `scripts/mcp_servers/control_api.py`
