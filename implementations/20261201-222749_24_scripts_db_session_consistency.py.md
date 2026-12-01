# Consistency Checks for Canonical Events, FTS, Vector, and Relations

## Goal

Extend the session consistency checks to the canonical event, FTS, Vector, and relation tables, and validate enum
values, importance range, embedding dimension, and finite values (`REQ-011`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/db/session_consistency.py` changes: the canonical checks and the report fields they feed.
- The recovery verification that reads this report is the `scripts/db/recovery_verification.py` row.

## Assumptions

- `session_consistency.py` is a recorded legacy-token owner in the fence inventory, so the existing orphan
  `memory_links` count stays reported and the fence test passes without modification.
- The canonical relation table name follows `UNK-05` through the DDL row; this document does not fix a name.
- The companion test row is the record that pins the fixture schema, so the canonical fixtures and the assertions
  land in the same commit as this row.
- Embedding type, dimension, and finite-value rules are the ones `scripts/db/store_protocols.py` already defines; no
  second rule is declared here.

## Design decisions

- The canonical checks are added beside the existing referential checks rather than replacing them, so the legacy
  orphan count remains part of the report until the amem008 cutover.
- FTS and Vector consistency are checked against the canonical entries, and the FTS count uses the existing helper's
  fallback behavior, which is what keeps an empty FTS entry from being reported as unreadable.
- Enum and importance validation reads the canonical DTO contract, so the same range rule is not restated in the
  consistency module.

## Alternatives considered

- Report canonical inconsistencies through `diagnostic_errors` only: rejected, `AC-06` requires the counts to be
  reported per relation kind, and the recovery verification summarizes counts.

## Implementation
### Target file
`scripts/db/session_consistency.py`

### Procedure

- Add the event-to-FTS, event-to-Vector, and canonical-relation checks (`_check_canonical_relations` (new)).
- Add the enum, importance-range, dimension, and finite-value checks over the canonical rows
  (`_check_canonical_values` (new)).
- Keep `_collect_basic_counts`, `_collect_referential_validity`, `_check_read_smoke_test`,
  `_check_schema_fingerprint`, `check_session_consistency`, and `is_consistent` unchanged.

### Method

- Counts are collected in one pass per check so the report keeps its current shape; the new fields are additive on
  `SessionConsistencyReport` in `scripts/agent/memory/models.py`, which is the models row.

### Details

- The read smoke test stays the guard that a corrupted canonical index is reported as unreadable rather than as an
  empty result.
- The schema fingerprint check is what makes a persisted database that does not match the canonical DDL fail here as
  well, which is consistent with the archive-and-recreate decision.

### Companion test files
- `tests/db/test_session_consistency.py`
  - Procedure: derive the fixture schema from the canonical DDL and add the canonical relation, FTS, Vector, enum,
    importance, dimension, and finite-value cases, keeping the existing orphan `memory_links` case.
  - Validation: `uv run pytest tests/db/test_session_consistency.py`, which asserts the canonical checks report
    inconsistencies and the legacy orphan count is still reported.

## Compatibility considerations

- `scripts/db/__init__.py` re-exports the maintenance entry points, so the report field additions must not change the
  import path.
- `scripts/db/recovery_verification.py` summarizes the report, so a new field must be read there in the same release
  step.

## Security considerations

- No trust-boundary change; the checks read persisted values and report counts and identifiers only.

## Rollback considerations

- N/A: revert the commit; the added checks are not referenced until the read path lands.

## Validation plan

- `uv run pytest tests/db/test_session_consistency.py`
- `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py`
- Expected: the canonical checks report inconsistencies on the canonical tables; the legacy orphan count is still
  reported; the fence enumerations still pass.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- Event-to-FTS, event-to-Vector, relation, enum, importance, dimension, and finite-value validation run over the
  canonical shape, and the legacy orphan count is unchanged.

## Out of Scope

- Backup verification (`recovery_verification.py`), the relation table name (`UNK-05`), and the legacy relation
  removal (amem008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_check_canonical_relations` (new) and `_check_canonical_values` (new) | Pending | — | — | Table names follow `UNK-05` |
| 2 | Add the canonical cases to the companion test | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-011` (consistency validation of canonical rows)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/db/session_consistency.py`, `tests/db/test_session_consistency.py`
