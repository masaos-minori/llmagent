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
| 1 | Add the canonical session tables to the drill fixtures | Pending | — | — | Names follow `UNK-05` |
| 2 | Add the backup-missing-canonical-table case | Pending | — | — | |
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
- **Requirement ID**: `REQ-013` (test coverage of the canonical shape)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `tests/db/test_recovery_drill.py`
