## Goal
Declare `edit_file` non-retryable (`REQ-001`: the declaration is the retry authority).

## Scope
**Release unit**: N/A: not part of a release unit
- One `TOOL_LIST` entry: `edit_file`.

## Assumptions
- `never` is an accepted `RetryPolicy` value and `mdq_tools.py` already pairs it with `idempotency_required: True`.

- The Plan `adrrev001` is Frozen at evidence revision 89741823f; unchanged files were not re-verified (check_evidence_freshness exit 0).

## Design decisions
- Change only the `retry_policy` value; leave `reconciliation_policy` and `idempotency_required` unchanged.

## Alternatives considered
- A degraded-path-only exclusion in `dispatch.py`: rejected in the Plan (second authority; healthy-path replay remains).

## Implementation
### Target file
`scripts/mcp_servers/file/write_tools.py`

### Procedure
- Change the `retry_policy` of the `edit_file` entry from `same_logical_call_only` to `never`.

### Method
- Edit the one line inside the dict whose `name` is `edit_file`; the four file-write entries share the old value, so anchor the edit on the surrounding `edit_file` description line.

### Details
- `dispatch._retryable` reads this value through `configure_tool_retry_policies`, so `_degraded_decision` and `_acquire_dedup` fail closed with `dedup_store_error`, and `dedup_gate` passes `allow_interrupted_recovery=False`.

### Companion test files
- `tests/mcp_servers/test_mcp_dispatch.py`
  - Procedure: Add `test_edit_file_declared_policy_fails_closed_on_store_error` (new) to `TestDurableDedup`: build the policy map from `mcp_servers.file.write_tools.TOOL_LIST`, force `try_acquire_execution` to raise `sqlite3.OperationalError`, dispatch `edit_file` and assert `is_error`, `error_type == "dedup_store_error"` and zero handler calls; assert `write_file` still dispatches with `dedup_state == "store_error"` under the same map.
  - Validation: `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q -k edit_file_declared`

## Compatibility considerations
- Wire schema and healthy single-call behavior are unchanged; only replay of an interrupted or degraded `edit_file` call changes.

## Security considerations
N/A: no input handling, authentication, or secret change.

## Rollback considerations
- Revert the commit; the declaration returns to its previous value.

## Validation plan
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py tests/shared/test_tool_constants.py -q`
- `uv run ruff check scripts/mcp_servers/file/write_tools.py` and `uv run mypy scripts/mcp_servers/file/write_tools.py`

## Completion criteria
- The `edit_file` entry declares `never`; the drift test passes once the reference set is updated (next document).

## Out of Scope
- Other tool entries in the file.

- Dedup key, TTL, healthy-path acquisition semantics, other tools' classification, and any ADR-004 text change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-24 | 2026-12-24 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261224-095249_adrrev001_dedup-edit-fail-closed.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-095814_adrrev001_dedup-edit-fail-closed.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102226
- **Related target files**: `scripts/mcp_servers/file/write_tools.py`, `tests/mcp_servers/test_mcp_dispatch.py`
