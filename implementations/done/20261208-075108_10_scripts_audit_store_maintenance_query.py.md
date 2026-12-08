## Goal
- Create the audit store's read path: closed parameterized statements built from a filter-column whitelist, a mandatory bounded period, a row cap with truncation reported, and the audited run (REQ-002, REQ-003, REQ-008; AC-3, AC-4, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/maintenance_query.py` (new): the whitelist, the statement templates, the period and row bounds, the projection, and `run_query()`. No other file is modified by this document; the reply shape and the configuration come from rows 3 and 7.

## Assumptions
- Confirmed this cycle: the 17 projection field names are the list recorded in row 3's Assumptions and landed as `QUERY_ROW_FIELDS` in `scripts/audit_store/maintenance_protocol.py`; the pin compares this module's `ROW_FIELDS` against that set, so the projection cannot drift from the reply contract.
- `audit_retention_anchors` and `audit_legal_holds` are not query targets: the query reads `audit_events` only, the table the plan's read grant covers (`scripts/audit_store/maintenance_store.py:48-56`).
- The period is bounded by `query_max_period_days` and the result by `query_row_cap` from `WriterConfig` (rows 7, 8); a request argument cannot widen either.
- Corrected (this cycle): a projected row is `dict[str, Any]`, not `dict[str, str]`. The columns keep their stored types, so `schema_version` and `event_seq` come back as int and `occurred_at` and `recorded_at` as float; the reply contract's row rule validates field names only (`scripts/audit_store/maintenance_protocol.py` rows branch), so native types are allowed and the frame measurement in row 3 was taken with them.
- Corrected (this cycle, owner decision of 2026-12-08): the frame limit asserted here is 1048576 B, not 524288 B, as in row 3's amendment.
- A missing period argument cannot reach this module through a parsed request, because `parse_maintenance_request()` already refuses a missing required argument for the query kind; the module guard is defense in depth and the tests pin both paths.
- Cross-plan overlap: `scripts/audit_store/events.py` vocabulary and the append path are owned by the executed retention Plan; this module calls the append path as `scripts/audit_store/retention.py` does.

## Design decisions
- The statement is a fixed template with the filter column substituted only from the whitelist, following the model `scripts/audit_store/integrity.py:50` uses for `ROW_FIELDS`: the column list is a literal, and the tests pin that the literal names are the contract fields.
- The module takes the connection and an `append` callable, as `scripts/audit_store/retention.py:193` does, so the completion record is written through the normal append path and its chain position is the store's, not this module's.

## Alternatives considered
- Accepting a statement or a column name from the caller: rejected by REQ-002 and AC-3.
- A query that returns `details_json`: rejected by REQ-003 and the owner decision of 2026-12-08; the export path carries it.

## Implementation
### Target file
`scripts/audit_store/maintenance_query.py` (new)

### Procedure
- Define `FILTER_COLUMNS (new)` as the 14 names REQ-002 lists, and `ROW_FIELDS (new)` as the confirmed 17 projection names.
- Define the statement templates as module-level literals: the projection, `FROM audit_events`, the mandatory period predicate on `occurred_at`, an optional equality predicate for one whitelist column, and `LIMIT ?` with the cap as a bound parameter, so the statement text is the same for every run and the only interpolated text is a whitelist column name.
- Provide `run_query(conn, append, config, request)` that resolves the period, refuses a period longer than `query_max_period_days`, executes with bound parameters, projects each row as `dict[str, Any]` with the stored column types (see Assumptions), and reports `truncated` when the returned count equals the cap.

### Method
- Refusal path: a filter column outside `FILTER_COLUMNS` (new) raises the module's typed error before any statement is built; a period that is missing, reversed or longer than the bound is refused the same way. No exception text includes the statement.

### Details
- The projection excludes `details_json`, `previous_hash` and `record_hash` (REQ-003), so the largest reply is 1000 rows of 17 fields, inside the amended 1048576 B maintenance frame limit (see row 3's amendment and Assumptions).
- The event written for the run uses `op="query"`, `rows_returned`, `truncated`, and `path_hash` empty; the identity fields are stamped by the append path.

### Companion test files
- `tests/audit_store/test_maintenance_query.py` (new)
  - Procedure: cases for a filter column outside the whitelist, an injected column or statement fragment as an argument value, a missing or reversed period, the 90 day and 1000 row boundaries and the boundary values, the projection field set, and the reply size against the configured frame limit. Model: `tests/audit_store/test_retention.py` for a maintenance module over a granted connection.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_query.py -q`.

## Compatibility considerations
- `scripts/audit_store/maintenance_protocol.py` validates the argument names and the reply shape; this module does not create its own vocabulary.
- The layer contract `audit-store-is-leaf` in `.importlinter` is satisfied: the module imports `audit_store` and `shared` only, and `tests/audit_store/test_package_contract.py` reads the contract from `.importlinter` unchanged.

## Security considerations
- No SQL text from the caller: the only interpolated text is a column name taken from the whitelist, and every value is a bound parameter.
- No redaction rule is added here; the record values are already hashed by the append path.

## Rollback considerations
- Revert the commit; the module is additive and nothing persisted depends on it.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/maintenance_query.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_query.py -q` | Refusals, bounds, projection and truncation cases pass |
| Reply size | Unit | `uv run pytest tests/audit_store/test_maintenance_query.py -q` | Largest reply inside the amended 1048576 B limit |
| Layer contract | Static | `uv run lint-imports` | `audit-store-is-leaf` holds |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts/ -c pyproject.toml` | No new finding |

## Completion criteria
- A query with a column outside the whitelist is refused before a statement is built, every query carries a bounded period, the row count never exceeds the configured cap and reports truncation, the reply carries exactly the confirmed projection fields, and one `maintenance_op` record is appended per run.

## Out of Scope
- The export writer (row 12), the backup path (row 14), and the socket routing (row 18).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-102417 | 20261208-102417 | Module created. Divergences recorded in Assumptions: rows are dict[str, Any] with stored column types, not dict[str, str]; LIMIT takes the cap as a bound parameter so the statement text is fixed for every run; frame limit asserted as the amended 1048576 B. Projection names confirmed against QUERY_ROW_FIELDS from procedure 3. path_hash carried as the empty detail value. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-102417 | 20261208-102417 | 18 tests, 18 pass. Pins: projection equals the reply contract (17), statement literal equals ROW_FIELDS order, filter whitelist 14 names, injected value stays a bound parameter, period and cap bounds, truncation at the cap, one maintenance_op record per run, largest reply inside 1048576 B and outside 524288 B. Missing period is refused by the protocol before the module, so the module guard is pinned separately. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-102417 | 20261208-102417 | gates pass; ruff and mypy clean; bandit 0 findings; lint-imports 10 kept; tests/audit_store/ 421 passed; end-of-batch full suite pending |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-102417 | 20261208-102417 | N/A: the interface is documented by procedures 26 and 29 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-002` (closed parameterized statements from the filter whitelist), `REQ-003` (the bounded reply projection), `REQ-008` (the audited run)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `scripts/audit_store/maintenance_query.py`, `tests/audit_store/test_maintenance_query.py`
