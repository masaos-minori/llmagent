## Goal

Add the drift-pin test class to `tests/db/test_session_consistency.py` (Plan REQ-005, row 6):
the `db` vocabularies must equal the `agent.memory.enums` members, and the built session DDL
`CHECK` sets must equal the shared tuples.

## Scope

**Release unit**: Pins and contract-home documentation

Modify `tests/db/test_session_consistency.py` only.

## Assumptions

- The implementation rows (Plan rows 1-4) land first: the pins assert the already-derived state,
  so they compare `shared.episodic_values` with `agent.memory.enums` and with the built DDL text,
  not two hand-written lists.
- Test modules may import `agent.memory.enums` even though `db` may not: import-linter contracts
  cover package imports, and `tests/db` already imports `agent.workflow.models` at
  `tests/db/test_create_schema.py:764` (assertion at `:766`).
- The parse pattern is the existing `_ddl_check_set` helper at
  `tests/db/test_create_schema.py:750-763`; the new class mirrors it against
  `build_session_schema_sql` rather than `build_workflow_schema_sql`.

## Design decisions

- New class (suggested name `TestEpisodicVocabularyPins` (new)) rather than extending
  `TestCanonicalValueChecks` (`:353`), which is behavior coverage for REQ-011 and must stay
  unchanged.
- Pins are set comparisons for the DDL side (the `CHECK` list is parsed as a set) and ordered
  tuple comparisons for the `db` side, so a reordering of a shared tuple is also caught.
- `RESOLUTION_STATE_DEFAULT` is pinned separately from the `CHECK` set: the `DEFAULT 'unresolved'`
  clause in `scripts/db/schema_sql.py:116` is a single value, not a membership set.

## Alternatives considered

- Asserting only against the module tuples (rejected: it would not catch the DDL copy, which is
  the third mirror the Issue names).
- Importing `_ddl_check_set` from `tests/db/test_create_schema.py` (rejected: cross-test-file
  helper imports are not the house style; duplicate the small parser locally).

## Implementation

### Target file
`tests/db/test_session_consistency.py`

### Procedure

1. Add the local `CHECK`-set parser for the session DDL.
2. Add pins: `db` tuples equal the shared tuples; DDL `CHECK` sets equal the shared tuples;
   `db` tuples equal the enum member values; `RESOLUTION_STATE_DEFAULT` equals the
   `DEFAULT 'unresolved'` clause.

### Method

Static equality assertions over generated DDL text and imported constants; no database is
created by the pins.

### Details

- The pins live in this file only; `tests/db/test_db_store_impl.py:19` imports the three enums
  at HEAD but is deleted by `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, so it
  cannot host a pin.
- `tests/db/test_session_vector_mode.py` episodic-shape tests stay green because the built DDL
  is byte-identical (`docs/10_adr/adr_01_index.md:232`, INV-21).
- Mutation drill (Plan T-004): edit one value in `scripts/shared/episodic_values.py`, run the
  pins, confirm at least one failure, then revert.

## Compatibility considerations

- No existing test in this file changes; the class is additive.
- The test file keeps its existing imports and fixtures (`_FakeSQLiteHelper`, `:23`).

## Security considerations

N/A: no I/O beyond parsing DDL text.

## Rollback considerations

Delete the added class; the implementation rows do not depend on it.

## Validation plan

- Targeted: `uv run pytest tests/db/test_session_consistency.py -q`.
- Mutation drill recorded in Details, then reverted.
- Gates: `uv run ruff check scripts/ tests/`, `uv run mypy scripts/`,
  `PYTHONPATH=scripts uv run lint-imports`.
- Full suite: `uv run pytest`.

## Completion criteria

- The four pin assertions pass against the derived state.
- The mutation drill fails at least one pin and is reverted with a clean tree.

## Out of Scope

- The `_EXPIRING_STATES` pin (Plan row 7, own procedure document).
- The workflow-status pins at `tests/db/test_create_schema.py:764-771` (Plan Out-of-Scope).
- Naming row in `docs/40_shared/shared_01_overview.md` (Plan row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-094338 | 20261222-094338 | Class `TestEpisodicVocabularyPins` added; local `CHECK`-set parser mirrors `tests/db/test_create_schema.py:750-763` against `build_session_schema_sql`; four pin groups green; existing tests unchanged |
| 2 | N/A: this document is the test procedure for Step 1 | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-094338 | 20261222-094338 | Targeted 30 passed; mutation drill (T-004): single-value edit `RESOLUTION_STATE_VERIFIED` to `verify` made `tests/db/test_episodic_retention.py::TestProtectionPrecedence::test_resolved_and_verified_states_reach_the_age_rule` fail (DDL CHECK IntegrityError), then reverted with a clean tree (revert by file rewrite; the leaf was untracked at drill time); ruff/format Pass; end-of-batch full suite Pass, diff-cover Pass. Deviation: the assumed function-level import style drifted to a module-level import list |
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
- **Related target files**: `tests/db/test_session_consistency.py`
