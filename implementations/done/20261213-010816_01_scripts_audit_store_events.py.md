## Goal
- Add one allow-listed details key for `maintenance_op` that carries the original `operation_id` of a resolved
  operation, and keep it refused for every other event type (REQ-001; AC-1).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `DETAILS_ALLOW_LIST["maintenance_op"]` entry in `scripts/audit_store/events.py` and the comment
  above it.
- Out of scope: `EVENT_TYPES`, the preview keys, every other event type's entry, size limits.

## Assumptions
- Key name: `resolved_operation` (new), chosen from the existing key naming style (`path_hash`, `backup_id`,
  `rows_returned`); only its meaning (the original `operation_id`) is fixed by the maintainer decision. Falsifiable
  by a reviewer rejecting the name.
- The comment at lines 85-86 says the entry is the values of one maintenance run; a link key is not a run
  measurement, so the comment must state the run keys plus the link key rather than keep the closed phrasing.
- The key is registered for `maintenance_op` only, which is what keeps the other event types refusing it
  (`test_events.py` line 156 pins that every event type has an entry, and validation refuses a key outside the
  entry for that type).

## Design decisions
- The link lives in `details_json`, not in a schema column: `operation_id` and `idempotency_key_hash` must stay
  empty on the resolution record so retention cannot read it as a completion (`scripts/audit_store/retention.py`
  lines 118-135 and 152-159), so no DDL change is involved.

## Alternatives considered
- Reusing the `operation_id` column: rejected, retention then reads an `ok` record as the completion and
  unprotects the intent record.

## Implementation
### Target file
`scripts/audit_store/events.py`

### Procedure
- Add `resolved_operation` (new) to the `maintenance_op` entry at lines 87-88, keeping the entry as the preview keys
  plus the run keys plus the link key.
- Reword the comment at lines 85-86 so the link key is named as a separate addition to the run keys, and keep the
  requirement citation.

### Method
- No validation code changes: `validate_event` reads the allow-list entry, so the key is accepted for
  `maintenance_op` and refused elsewhere by the existing rule.

### Details
- Keep the entry readable as one set expression per event type; do not introduce a new constant for one key.
- Module size: 12348 B plus one key, far below the 32768 B gate.

## Compatibility considerations
- `tests/audit_store/test_events.py` pins the run keys exactly (row 2), so both land in the same commit.
- No consumer reads a specific key name: `scripts/audit_store/maintenance_resolve.py` (row 3) writes it, and the
  documentation rows state it.

## Security considerations
- No new boundary. The key holds an identifier, so the value stays subject to `detail_value` and the existing
  redaction rules; no free text enters the details.

## Rollback considerations
- Revert the commit. A record already appended with the key would then fail validation, so rollback happens before
  any resolution is recorded, or the recorded store is left as an archived generation.

## Validation plan
- `uv run pytest tests/audit_store/test_events.py -v` with the pin updated by row 2.
- `uv run ruff format --check scripts/audit_store/events.py`, `uv run ruff check scripts/audit_store/events.py`,
  `uv run mypy --no-namespace-packages scripts/`, `PYTHONPATH=scripts uv run lint-imports`.
- `uv run python tools/check_module_size.py` (no growth past the gate).

## Completion criteria
- `DETAILS_ALLOW_LIST["maintenance_op"]` contains `resolved_operation` (new); every other event type still refuses it;
  the allow-list coverage test still passes.

## Out of Scope
- Registering the key for another event type; a verdict or free-text key.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `resolved_operation` (new) to the `maintenance_op` entry and update its comment | Completed | 20261213-120000 | 20261213-103149 | Files: scripts/audit_store/events.py; stale check clean; key added, comment reworded |
| 2 | Add or update tests per Validation plan (row 2 owns the pin) | Completed | 20261213-103155 | 20261213-103336 | pin test passed after sibling procedure 02 landed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-103155 | 20261213-113354 | 5 failed, all baselined in tools/known_test_failures_baseline.txt (tests/tools/test_legacy_memory_surface_inventory.py, owned by issues/done/20261127-085936_amem008_legacy-memory-removal.md, unrelated to this batch), 19630 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261213-103149 | 20261213-113031 | 5 failed (pre-existing at HEAD, tests/tools/test_legacy_memory_surface_inventory.py, legacy memory fence enumerations, unrelated to this batch), 19630 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | Red state, batch policy: `test_maintenance_op_entry_carries_the_run_keys` fails until the pin is updated by sibling procedure 02 (the pin is out of this document's scope); attributed to procedure 02 under the approved plan-batch red-state policy | Yes | 20261213-103155 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (the one allow-listed link key for `maintenance_op`)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `scripts/audit_store/events.py`
