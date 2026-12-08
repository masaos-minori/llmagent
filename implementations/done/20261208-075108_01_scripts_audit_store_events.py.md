## Goal
- Add the single maintenance vocabulary member `maintenance_op` (new) and its detail keys, so a query, export or backup run records itself through the normal append path (REQ-008; AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/events.py`: `EVENT_TYPES` gains one member, `DETAILS_ALLOW_LIST` gains the entry for it. The other members, the value rules and `validate_event()` are not changed.

## Assumptions
- Adversarial verification of the Plan's claim: `EVENT_TYPES` has 13 members, not the 14 the Plan's Background stated (`scripts/audit_store/events.py:35-49`, counted 2026-12-08). The Plan was corrected in this cycle; the pin at `tests/audit_store/test_events.py:150` still changes because a member is added.
- The detail keys are the Plan's frozen list: `op`, `rows_returned` (new), `format`, `path_hash` (new), `backup_id` (new), `truncated`.
- `path_hash` (new) holds a hashed value written by the export module through `carry_value()` (`scripts/audit_store/events.py:297`), so the path-or-URL refusal at `scripts/audit_store/events.py:291` cannot fire on an emitter-supplied value.
- `op` is already a registered key for another event type (`scripts/audit_store/events.py:152`); a per-type entry is what changes, not the key vocabulary.
- Cross-plan overlap: the value rules and the pins of this file are shared with the retention Plan (id `auditops001`), which is executed; this row re-reads the file at implementation time.

## Design decisions
- One member for the three live operations rather than three members, per REQ-008: the reply already names the kind, so the event type stays a single maintenance record type and the pin keeps one entry per type.
- The entry follows `retention_purged` (`scripts/audit_store/events.py:169-173`): `_PREVIEW_KEYS` plus the counters of one run, not the store's state.

## Alternatives considered
- Three members (`query_op` (new), `export_op` (new), `backup_op` (new)): rejected by REQ-008, which names one member, and it would triple the pinned set.
- Reusing `privileged_action`: rejected, that member names a decision, not a maintenance run, and its keys cannot carry a row count or a generation identifier.

## Implementation
### Target file
`scripts/audit_store/events.py`

### Procedure
- Insert `"maintenance_op"` in the `EVENT_TYPES` literal at `scripts/audit_store/events.py:35-49`, immediately before `memory_op`, keeping the existing grouping order of the literal.
- Add the `DETAILS_ALLOW_LIST` entry `"maintenance_op": _PREVIEW_KEYS | {"op", "rows_returned", "format", "path_hash", "backup_id", "truncated"}` in the same position as the new member in the dict literal at `scripts/audit_store/events.py:116`.
- State in the entry comment that the keys are the contract values of one maintenance run, matching the comment style of the `retention_purged` entry.

### Method
- No function change: both closed sets are module-level literals, and `validate_event()` reads them, so the new member and entry take effect without a code path change.

### Details
- `rows_returned` (new) and `truncated` are the query counters, `format` the export format, `path_hash` (new) the hashed export path, `backup_id` (new) the generation identifier, `op` the kind that ran.
- `truncated` is a string value in `details_json` (`dict[str, str]`), so the writing modules pass it through `detail_value()` (`scripts/audit_store/events.py:310`) rather than a boolean.

### Companion test files
- `tests/audit_store/test_events.py`
  - Procedure: the pinned equality at `tests/audit_store/test_events.py:150` gains `maintenance_op` (new), and add one case that asserts the entry's key set is exactly the six keys above plus `_PREVIEW_KEYS`.
  - Validation: `uv run pytest tests/audit_store/test_events.py -q`.

## Compatibility considerations
- Consumers that read the closed sets are `tools/normalize_audit_capture_tests.py` and `tools/split_audit_capture_rules.py`, which import `EVENT_TYPES` rather than hard-coding a count, so they gain the member without change; a rule or prompt that enumerates the members must be regenerated with `uv run python tools/generate_reference_table.py --check`.

## Security considerations
- No new value enters unhashed: the entry adds no key that can hold a raw path, URL or secret, and the existing refusal in `validate_event()` still applies to the entry's values.

## Rollback considerations
- Revert the commit; the member and its entry are one literal change with no stored data behind it, so no persisted shape is affected.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/events.py` | Unit | `uv run pytest tests/audit_store/test_events.py -q` | The pinned set equality and the new entry case pass |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy` | No new finding |
| Whole repository | Full suite | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` | No new failure |

## Completion criteria
- `EVENT_TYPES` contains `maintenance_op` (new) and `DETAILS_ALLOW_LIST` has exactly one entry for it with the six contract keys plus `_PREVIEW_KEYS`; the pin that asserts the two sets are equal passes with the member present; no other member or entry changed.

## Out of Scope
- The modules that write the record (rows 10, 12, 14) and the reply shapes (row 3).
- The `record_hash` and append path, which stay owned by `scripts/audit_store/store.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-095412 | 20261208-095412 | Files: scripts/audit_store/events.py, tests/audit_store/test_events.py |
| 2 | Add or update tests per Validation plan | Completed | 20261208-095412 | 20261208-095412 | 26 targeted tests pass (testmon not used: cycle 1 baseline) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-095412 | 20261208-095412 | gates pass; mypy clean on scripts/audit_store/events.py; bandit unchanged from baseline; end-of-batch full suite pending |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-095412 | 20261208-095412 | N/A: documentation owned by procedure 26 (docs/41_db/db_10_audit_store.md) |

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
- **Requirement ID**: `REQ-008` (one maintenance vocabulary member with its detail keys)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `scripts/audit_store/events.py`, `tests/audit_store/test_events.py`
