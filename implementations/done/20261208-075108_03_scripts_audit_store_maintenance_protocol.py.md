## Goal
- Extend the maintenance vocabulary with the three read and copy kinds, their typed argument allow-lists, the reply fields a read or copy run needs, and the query row payload field set (REQ-001, REQ-003; AC-3, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/maintenance_protocol.py`: `MAINTENANCE_ARGS`, `_REQUIRED_ARGS`, `REPLY_FIELDS`, `MaintenanceRequest`, `parse_maintenance_request()`, `maintenance_reply()`, and the new `QUERY_ROW_FIELDS` (new) constant. The runtime request set in `scripts/audit_store/ipc_protocol.py` is not changed.

## Assumptions
- Confirmed (owner decision of 2026-12-08, this cycle): the 17-field projection list is the one read from the runbook's stable-identifier table (`docs/22_mcp/mcp_06_05_reading-audit-logs.md:28-38`) plus the identity fields: `event_id`, `schema_version`, `event_type`, `occurred_at`, `recorded_at`, `service`, `stream_id`, `event_seq`, `source`, `actor_type`, `actor_id_hash`, `session_id`, `turn_id`, `workflow_id`, `task_id`, `operation_id`, `request_id`. `idempotency_key_hash` is excluded: including it would make 18 fields and contradict REQ-003's frozen count. The filter columns `tool_name`, `outcome`, `error_code` and `target_id` (REQ-002) sit outside that set, so the projection can filter on them without returning them. Pinned by `tests/audit_store/test_maintenance_protocol.py`.
- Corrected (this cycle, owner decision of 2026-12-08): the frame limit in Validation plan is 1048576 B, not 524288 B. At the realistic maximum row shape the 17-field projection encodes 650 B per row, so the 1000-row reply encodes 651,056 B and exceeds 524288 B; the contract has no per-field length cap, so the worst case is larger. The Plan's REQ-003 and its Background bullet were amended in this cycle. The limit value itself is configuration owned by row 7 (`scripts/audit_store/writer_config.py`); this procedure's test asserts the largest reply against the amended limit.
- Argument values stay non-empty strings under the existing rule (`scripts/audit_store/maintenance_protocol.py:88`); numeric bounds are configuration read by the caller, not request fields, so no argument can widen a cap.
- `backup` takes no arguments: the generation identifier is the job id the Writer assigns, as `run_id` is for a purge (`scripts/audit_store/retention.py:193`); this is this procedure's choice, not an owner decision.
- Cross-plan overlap: this file is owned by the executed retention Plan (id `auditops001`), which froze the four-kind vocabulary; this row adds to it, so the file is re-read before editing.

## Design decisions
- The kind set stays a closed literal so the two vocabularies still refuse each other's kinds: the runtime dispatch refuses a maintenance kind and the maintenance dispatch refuses `append` (`scripts/audit_store/writer_server.py` docstring, REQ-001).
- The period is required for query and export, which is what makes AC-3 checkable at the protocol boundary rather than inside the module.
- `maintenance_reply()` currently refuses any field that is not an int (`scripts/audit_store/maintenance_protocol.py:128`); `rows`, `manifest` and `truncated` need shape rules, so the validation branch is extended in the same change.

## Alternatives considered
- Passing a filter expression or a statement string: rejected by the Plan's Implementation Intent and REQ-002 — no SQL text crosses the boundary.
- Reusing `findings` for query rows: rejected, `findings` carries the three finding fields (`scripts/audit_store/maintenance_protocol.py:55`) and a row payload is a different shape.

## Implementation
### Target file
`scripts/audit_store/maintenance_protocol.py`

### Procedure
- Add `KIND_QUERY = "query"`, `KIND_EXPORT = "export"`, `KIND_BACKUP = "backup" (new)` and extend `MAINTENANCE_KINDS` at `scripts/audit_store/maintenance_protocol.py:26`.
- Extend `MAINTENANCE_ARGS` at `scripts/audit_store/maintenance_protocol.py:35-40`: query `period_start` (new), `period_end` (new), `filter_column` (new), `filter_value` (new), `limit`; export the same plus `format`; backup the empty set.
- Extend `_REQUIRED_ARGS` at `scripts/audit_store/maintenance_protocol.py:42-46`: `period_start` (new) and `period_end` (new) for query and export, none for backup.
- Add `QUERY_ROW_FIELDS (new)` — the 17 names listed in Assumptions — and extend `REPLY_FIELDS` at `scripts/audit_store/maintenance_protocol.py:52-54` with `rows`, `manifest` and `truncated`.

### Method
- `parse_maintenance_request()`: add the new kinds' named fields to `MaintenanceRequest` as an `arguments: dict[str, str]` field, so the dataclass does not gain one attribute per kind; the existing unknown-name and missing-required checks cover the new kinds unchanged.
- `maintenance_reply()`: add the shape rules for `rows` (list of objects whose keys are inside `QUERY_ROW_FIELDS` (new)), `manifest` (object) and `truncated` (bool), keeping `ProtocolError` as the only failure mode; the count rule stays for the existing fields.

### Details
- `format` values are the three export formats the export module owns (`json`, `jsonl`, `csv`); the protocol does not define them, it only accepts a non-empty string, so the module keeps the format decision.
- `manifest` is the backup manifest object defined by row 14; the protocol validates its shape only, not its contents.

### Companion test files
- `tests/audit_store/test_maintenance_protocol.py`
  - Procedure: update the kind pin at `tests/audit_store/test_maintenance_protocol.py:25` and the reply-field pin at 149; add cases for the new required arguments, an argument outside a kind's allow-list, and the largest reply shape (1000 rows of the 17 fields) staying inside the configured maintenance frame limit of 524288 B.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_protocol.py -q`.

## Compatibility considerations
- `scripts/audit_store/writer_server.py` routes the kinds (row 18) and `scripts/audit_store/maintenance_cli.py` sends them (row 20); both read `MAINTENANCE_KINDS` and `MAINTENANCE_ARGS` from this module, so no separate vocabulary is created.
- `tests/audit_store/test_maintenance_protocol.py` pins the closed sets; `tools/check_plan_citations.py` style pins elsewhere are unaffected.

## Security considerations
- Argument values are never read as SQL: the whitelist and the bound parameters live in the query module, and the protocol keeps every argument a named typed field.

## Rollback considerations
- Revert the commit; no persisted shape changes, and the reply codes come from the unchanged closed set in `scripts/audit_store/ipc_protocol.py`.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/maintenance_protocol.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_protocol.py -q` | The updated pins and the new argument and reply-shape cases pass |
| Reply size | Unit | `uv run pytest tests/audit_store/test_maintenance_protocol.py -q` | The largest reply fits inside the amended maintenance frame limit of 1048576 B (AC-4) |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run lint-imports` | No new finding |

## Completion criteria
- The kind set has seven members, the two vocabularies still refuse each other's kinds, every new kind has an argument allow-list and required set, `REPLY_FIELDS` includes `rows`, `manifest` and `truncated`, `QUERY_ROW_FIELDS` (new) holds the 17 confirmation-listed names, and the pins pass.

## Out of Scope
- The whitelist enforcement, period and row bounds, and the projection itself (row 10).
- The maintenance frame limit value (row 7 configuration) and the socket read path (row 18).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-100747 | 20261208-100747 | Files: scripts/audit_store/maintenance_protocol.py, tests/audit_store/test_maintenance_protocol.py. Findings: the 17-field projection confirmed by owner (idempotency_key_hash excluded); frame limit amended to 1048576 B because the full-cap reply measures 651056 B, recorded in the plan Blocker Log with approval. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-100747 | 20261208-100747 | 37 targeted tests pass. Pins updated: kind set 7, reply fields, parse equality (dataclass gained arguments), typed-name AC-8 test. New: reply shape rules, largest reply inside 1048576 B and outside 524288 B. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-100747 | 20261208-100747 | gates pass; mypy clean on scripts/audit_store/maintenance_protocol.py; ruff format applied; tests/audit_store/ 385 passed; end-of-batch full suite pending |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-100747 | 20261208-100747 | N/A: documentation owned by procedure 26 (docs/41_db/db_10_audit_store.md) |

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
- **Requirement ID**: `REQ-001` (the three new maintenance kinds with typed arguments), `REQ-003` (the reply payload field set and its frame limit)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `scripts/audit_store/maintenance_protocol.py`, `tests/audit_store/test_maintenance_protocol.py`
