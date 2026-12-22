## Goal

Add the retention-side drift pin to `tests/db/test_episodic_retention.py` (Plan REQ-005, row 7):
`episodic_retention._EXPIRING_STATES` must equal the shared expiring tuple and the protected-state
complement of the canonical vocabulary.

## Scope

**Release unit**: Pins and contract-home documentation

Modify `tests/db/test_episodic_retention.py` only.

## Assumptions

- The implementation rows land first: `scripts/db/episodic_retention.py:23` is the alias
  `_EXPIRING_STATES = EXPIRING_RESOLUTION_STATES` recorded in Plan row 3, so the name the pin
  asserts exists.
- The existing imports in this file are function-level (`:23-28`); the pin adds the module
  symbol or the shared tuple to the import list, per the house style of the file.
- `re` and `build_session_schema_sql` are already imported (`:17`, `:29`), so the DDL parse
  pattern from `tests/db/test_create_schema.py:750-763` can be mirrored locally.

## Design decisions

- The pin asserts three things: `_EXPIRING_STATES == EXPIRING_RESOLUTION_STATES`;
  `EXPIRING_RESOLUTION_STATES` equals the canonical state set minus the default state; and the
  tuple order matches the declaration order of `ResolutionState` (`scripts/agent/memory/enums.py:31-36`).
- It does not assert `_EXPIRING_STATES ==` the parsed DDL `CHECK` set: the DDL set includes
  `unresolved`, which the state rule protects, so equality there would be wrong by construction.
  The full-set pin belongs to Plan row 6.
- New class (suggested name `TestExpiringStatePins` (new)) rather than editing
  `TestFailClosedUnmappedTypes` (`:365`), which is behavior coverage.

## Alternatives considered

- Asserting only the alias equality (rejected: it would not catch the protected-state
  relationship, which is the semantic the Issue's drift requirement is about).

## Implementation

### Target file
`tests/db/test_episodic_retention.py`

### Procedure

1. Import `shared.episodic_values` and `agent.memory.enums.ResolutionState` (test-side imports
   are contract-legal).
2. Add the pin class asserting the three relations in Design decisions.

### Method

Static equality assertions over imported constants; no database is created by the pin.

### Details

- Mutation drill (Plan T-004): change one value in `scripts/shared/episodic_values.py`, run this
  pin plus the Plan row 6 pins, confirm at least one failure, then revert.
- `tests/db/test_db_store_impl.py:19` imports the three enums at HEAD but is deleted by
  `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, so it cannot host a pin.
- Existing eligibility tests (`TestEligibilityByEventTypePeriod` `:207`,
  `TestProtectionPrecedence` `:264`, `TestRelationProtection` `:332`) must stay green: the pin
  is additive.

## Compatibility considerations

- No existing test changes; the class is additive.
- The retention behavior tests keep their current fixtures (`_FakeSQLiteHelper`, `:37`).

## Security considerations

N/A: constant comparisons only.

## Rollback considerations

Delete the added class; the implementation row does not depend on it.

## Validation plan

- Targeted: `uv run pytest tests/db/test_episodic_retention.py -q`.
- Mutation drill recorded in Details, then reverted.
- Gates: `uv run ruff check scripts/ tests/`, `uv run mypy scripts/`,
  `PYTHONPATH=scripts uv run lint-imports`.
- Full suite: `uv run pytest`.

## Completion criteria

- The pin passes against the derived state.
- The mutation drill makes at least one `tests/db` pin fail and is reverted with a clean tree.

## Out of Scope

- The full vocabularies and DDL `CHECK` pins (Plan row 6, own procedure document).
- Retention period and importance policy behavior (Plan Out-of-Scope).
- Naming row in `docs/40_shared/shared_01_overview.md` (Plan row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-094338 | 20261222-094338 | Class `TestExpiringStatePins` added with the three asserted relations; existing classes and fixtures unchanged |
| 2 | N/A: this document is the test procedure for Step 1 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-094338 | 20261222-094338 | Targeted 30 passed; mutation drill recorded jointly with row 6 (1 test failed during the drill, reverted, clean tree); ruff/format Pass; end-of-batch full suite Pass, diff-cover Pass. Deviation: the `:19` alias and `:23-28` function-level import claims drifted to a module-level import list; pins added to the import list per house style |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-005
- **Source issue**: `issues/done/20261221-055134_dbrev006_db-enum-value-mirrors.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-141136_dbrev006_db-enum-value-mirrors.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-21 21:06:39 JST
- **Related target files**: `tests/db/test_episodic_retention.py`
