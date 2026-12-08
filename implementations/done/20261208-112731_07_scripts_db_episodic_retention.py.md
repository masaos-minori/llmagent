## Goal

Make `run_retention()` skip the `episodic_events_vec` delete when the database has no vector table (`REQ-004`).

## Scope
**Release unit**: mode-switch

`run_retention` and one private helper in this module.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- Deviation from the Plan wording, same outcome: the retention test fixtures use a fake helper without a mode property and the only production caller (`scripts/agent/services/db_maintenance_service.py`) is not a row of this Plan, so the engine derives the mode from the schema the fingerprint gate already enforces: the vector table exists exactly when the mode is enabled (checked in Step 3).
- `select_deletable_events` and `count_blocked_events` do not touch the vector table.
- The relation rows still follow through `ON DELETE CASCADE`.

## Design decisions

- `_vector_table_exists(db)` (new) runs `SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'episodic_events_vec'` through `db.fetchall` once per `run_retention` call.
- The per-id delete from `episodic_events_vec` runs only when that check is true; the FTS delete is unchanged.

## Alternatives considered

Passing a mode through `EpisodicRetentionPolicy` was rejected: it would need config plumbing in files outside this Plan. Reading `db.session_vector_enabled` was rejected: the fake helper has no such attribute.

## Implementation
### Target file
`scripts/db/episodic_retention.py`

### Procedure
- Add `_vector_table_exists` (new) and call it once before the batch loop.
- Wrap the `DELETE FROM episodic_events_vec` statement in the flag.
- Document the schema-derived behavior in the `run_retention` docstring.

### Method
- The check is read-only and runs outside the batch transactions.

### Details
- Do not change `EpisodicRetentionResult` or the policy dataclass.

### Companion test files
- `tests/db/test_episodic_retention.py`
  - Procedure: Add a disabled-mode fixture (the canonical DDL with `vector_enabled=False`, no vec stand-in); assert eligible events are deleted with their FTS rows, protected rows survive, and no error is raised; keep the enabled-mode cases.
  - Validation: `uv run pytest tests/db/test_episodic_retention.py` passes.

## Compatibility considerations

Enabled-mode behavior is identical because the table exists. Disabled-mode databases no longer fail with `no such table`.

## Security considerations

N/A: the SQL is a literal with no input.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_episodic_retention.py`.

## Completion criteria

- Retention completes on a vector-disabled database and on an enabled one with identical deletion semantics.

## Out of Scope

- Policy or scheduling changes.
- `db_maintenance_service.py` (unchanged).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-124705 | 20261208-124705 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261208-124705 | 20261208-124705 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-124705 | 20261208-124705 |  |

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
- **Requirement ID**: `REQ-004` (retention runs without the vector table)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `scripts/db/episodic_retention.py`, `tests/db/test_episodic_retention.py`
