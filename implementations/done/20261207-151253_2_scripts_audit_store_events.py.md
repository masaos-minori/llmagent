## Goal
- Add the purge event type to the closed audit vocabulary with its own detail keys, so a retention run leaves its own record in the store it purged (REQ-006, `retention_purged` (new)).

## Scope
**Release unit**: N/A: not part of a release unit

- `EVENT_TYPES` and `DETAILS_ALLOW_LIST` in this file. The `AuditEvent` dataclass, `OUTCOMES`, `ERROR_CODES`, `MAX_EVENT_BYTES` and the logic of `validate_event` are not changed.

## Assumptions
- The event is written by the retention module through the normal append path, so it must pass `validate_event`; the maintenance authorizer already allows INSERT on `audit_events`.
- Detail values follow the file's existing convention: counts as string values, no path-like values, so no hash-carrying key is needed.
- The five key names below are this procedure's choice; the Plan names the facts (deleted, blocked, failed counts, batches) without fixing identifiers.

## Design decisions
- One new member in `EVENT_TYPES` and one new entry in `DETAILS_ALLOW_LIST`; nothing else in the vocabulary moves, which keeps the diff inside AC-6.
- The detail keys describe one batch, not store state: `run_id` (new), `stream_id` (new), `rows_deleted` (new), `rows_blocked` (new), `batches_run` (new), plus the existing `_PREVIEW_KEYS` group as every other entry has.
- `validate_event` gains no branch: the allow-list lookup is data-driven, so the existing grade C block keeps its size (`radon cc` baseline of the Plan).

## Alternatives considered
- Record the purge as an existing type such as `privileged_action`: rejected, a retention fact would then live under an unrelated type and the detail allow-list could not name its counts.
- Emit the counts without registering the keys: rejected, `test_key_outside_allow_list_is_rejected` refuses the event at append time.

## Implementation
### Target file
`scripts/audit_store/events.py`
### Procedure
- Add `retention_purged` (new) to the `EVENT_TYPES` frozenset (twelve members today, line 35).
- Add the entry for `retention_purged` (new) to `DETAILS_ALLOW_LIST` (line 115) with the five keys above plus `_PREVIEW_KEYS`.
- Keep the provenance comment above the allow-list accurate; add one short line for the new entry only if its origin is not the 2026-12-03 enumeration.
### Method
- The file is a vocabulary definition plus one validator, so the change is set membership with no control-flow change.
- `validate_event` resolves `DETAILS_ALLOW_LIST[event.event_type]` (line 272), so a type without an entry raises; both additions must land in the same change.
### Details
- The member name follows the existing style of the set (`stage_completed`), and the keys are snake_case like the rest of the allow-list.
- `error_code` stays `""` for a successful purge: no new failure value is introduced.

## Compatibility considerations
- `tests/audit_store/test_events.py` iterates `EVENT_TYPES` and asserts the allow-list covers every member, so both tests follow automatically; the companion is listed below.
- The event vocabulary is described in `docs/41_db/db_10_audit_store.md`, whose row is covered by its own procedure.
- `scripts/audit_store/ddl.py` owns the persisted shape; this document does not touch it.

## Security considerations
- No new capability: an event type is a label. Deletion capability comes from the maintenance authorizer, not from this file.

## Rollback considerations
- Revert the commit. No store is deployed, so no row carries the new type; a store of the earlier shape is refused as `schema_mismatch`, never upgraded.

## Validation plan
- `uv run pytest tests/audit_store/test_events.py -q` — the enumerated-value test (line 41) and the allow-list coverage test (line 149) pass with the new member.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file; `uv run bandit -r scripts/ -c pyproject.toml` reports no new finding.

## Completion criteria
- `validate_event` accepts `retention_purged` (new) with its five detail keys, still refuses an unknown type, and the diff shows no other vocabulary change (AC-6).

## Out of Scope
- The purge algorithm that emits the event, the anchor table, verification, and the operator commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-07 | 2026-12-07 | retention_purged added to EVENT_TYPES (13 members) and its entry added to DETAILS_ALLOW_LIST with run_id, stream_id, rows_deleted, rows_blocked, batches_run plus _PREVIEW_KEYS; provenance line added because this entry is not part of the 2026-12-03 enumeration. Line references re-verified: EVENT_TYPES line 35, allow-list line 116. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-07 | 2026-12-07 | Added test_retention_purged_accepts_its_registered_keys and test_retention_purged_rejects_a_key_outside_its_entry to TestDetailsAllowList; test_event_types_accept_every_enumerated_value and test_allow_list_covers_every_event_type pick up the member without change. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format/check pass; mypy clean on scripts/audit_store/events.py. tests/audit_store/test_events.py reports 5 pre-existing arg-type errors at its fixture helper (line 32), outside this row and outside the CI mypy scope (scripts/, tests/eventbus, tools). pytest tests/audit_store/test_events.py: 25 passed. bandit and lint-imports run once at the end of the batch. |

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
- **Requirement ID**: `REQ-006` (`retention_purged` (new) joins the closed event vocabulary)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/events.py`, `tests/audit_store/test_events.py`

### Companion test files
- `tests/audit_store/test_events.py`
  - Procedure: `test_event_types_accept_every_enumerated_value` (line 41) picks up the new member; add a case that builds a `retention_purged` event with the five registered keys and one that rejects a key outside the entry.
  - Validation: `uv run pytest tests/audit_store/test_events.py -q` passes.
