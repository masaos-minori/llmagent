# Cover the Canonical Tables in the Recovery Drill Fixtures

## Goal

Make the per-domain recovery-drill fixtures cover the canonical session tables, so a backup that lacks them is
detected at the three validation points (`REQ-013`).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/db/test_recovery_drill.py` changes.
- The backup coverage is the `scripts/db/recovery.py` row; the verification at the three points is the
  `scripts/db/recovery_verification.py` row.

## Assumptions

- The canonical table names follow `UNK-05` through the DDL row; the fixture asserts the names the DDL declares rather
  than naming a table of its own.
- `tests/` is not a scan root of the fence inventory test, so no fence enumeration changes, and the legacy fallback
  DDL for `memories_vec` stays because the extension may be unavailable.
- The existing negative fixtures for each damage class stay, since the recovery classification behavior is unchanged.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

## Design decisions

- The session fixture set grows with the canonical tables instead of replacing the legacy fallback, so the drift and
  damage fixtures continue to describe the additive shape.
- The new case is a negative fixture: a backup whose `sqlite_master` lacks the canonical event table must be refused
  before activation.

## Alternatives considered

- Assert canonical coverage only through the consistency report in the drill: rejected, `AC-06` requires the backup to
  be refused at the identity check, which this fixture drives.

## Implementation
### Target file
`tests/db/test_recovery_drill.py`

### Procedure

- Add the canonical session tables to the per-domain fixture set and add the case that a backup missing the canonical
  event table is refused.
- Keep the existing `memories_vec` fallback DDL, the damage-class fixtures, and the JSON audit assertions.

### Method

- Fixture and case additions only; the drill entry point and the sandbox file handling stay unchanged.

### Details

- The canonical fixture is derived from the production DDL source when the extension is available, matching the
  existing SSOT fallback rule.

### Companion test files
- N/A: this row is its own implementation row.

## Compatibility considerations

- `scripts/db/recovery.py`'s domain-identity expectation must name the same canonical table this fixture asserts.

## Security considerations

- N/A: test fixtures only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/db/test_recovery_drill.py`
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The drill fixtures cover the canonical session shape and assert that a backup missing it is refused at the identity
  check.

## Out of Scope

- Backup coverage (`scripts/db/recovery.py`), verification at the three points (`recovery_verification.py`), and the
  table names (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the canonical session tables to the drill fixtures | Completed | 20261202-165848 | 20261202-165848 | Deviation: the canonical Vector table is added to this file's plain stand-in set, following the existing rule that the fixture is the session DDL with one plain stand-in per vec0 table, so it builds without the extension and keeps the names the DDL declares. Deviation: the coverage case reads the names from the session DDL text and from the recovery module's session identity expectation, so no canonical table name is written in this file. |
| 2 | Add the backup-missing-canonical-table case | Completed | 20261202-165848 | 20261202-165848 | Deviation: the case is parametrized over the session identity expectation's entries instead of naming one table, so the canonical name is the one the source declares. Deviation: the refusal is observed through the drill as an archive-stage failure, which is the point where a backup is refused before any copy is put in place; the domain artifact is still written and the live DB is untouched. The identity verdict is not readable from the drill verification map for such a fixture, because the consistency layer's fingerprint gate raises on the same missing table. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-165848 | 20261202-165848 | tests/db/test_recovery_drill.py: 21 passed (3 added). ruff format and check pass; bandit reports no B608 on the added statement, so no suppression comment is used. Gates pass. The recorded allowed red state for this file (collection refused for the missing stand-in) is resolved, and tests/db/ as a whole is 658 passed. No docs change: docs/00_index.md has no task-scope row for the drill-test scope. Not part of a release unit, so no end-of-unit coverage run. |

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
- **Requirement ID**: `REQ-013` (test coverage of the canonical shape)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `tests/db/test_recovery_drill.py`
