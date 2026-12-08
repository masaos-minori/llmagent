## Goal

Skip the vector insert in `_insert_event` when the session mode is disabled, so an FTS-only event is saved without touching `episodic_events_vec` (`REQ-004`).

## Scope
**Release unit**: mode-switch

`_insert_event` only; `save_event` and its signature are unchanged.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- The Memory services are not constructed in production code (`rg`, `Needs confirmation` for dynamic wiring); wiring is out of scope by user decision, so the change is verified at module and test level.
- `save_event` always opens a real `SQLiteHelper("session", ...)` or receives one from the caller, so `db.session_vector_enabled` (helper procedure) is available; the embedding/dedup Plan (memc002) later edits other functions of the memory package.
- An embedding passed in the disabled mode is ignored: the vector index is optional derived data.

## Design decisions

- `if embedding is not None and db.session_vector_enabled:` guards the `INSERT OR REPLACE INTO episodic_events_vec` statement.
- A `logger.debug` line records that the embedding was ignored in the disabled mode (no content).

## Alternatives considered

Raising on an embedding in the disabled mode was rejected: ingestion would then fail for a valid optional-vector configuration.

## Implementation
### Target file
`scripts/agent/memory/write_ops.py`

### Procedure
- Add the guard and the debug line in `_insert_event`.
- Update the `save_event` docstring: the Vector entry is optional and absent in the vector-disabled mode.

### Method
- The postcondition check and the FTS sync are unchanged.

### Details
- `scripts/agent/memory/sql_constants.py` holds an unused-by-this-path vec insert constant; it is out of scope.

### Companion test files
- `tests/agent/memory/test_memory_vec_session.py`
  - Procedure: Keep the enabled-mode tests; add a disabled-mode case that saves an event with an embedding into a database built with the disabled DDL and no sqlite-vec, then asserts the canonical and FTS rows exist and no vector table is touched.
  - Validation: `uv run pytest tests/agent/memory/test_memory_vec_session.py` passes.

## Compatibility considerations

Enabled mode is unchanged. The disabled mode is new behavior.

## Security considerations

N/A: no new input; the log line carries no event content.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/agent/memory`.

## Completion criteria

- An event saves in both modes; in the disabled mode no vector SQL runs.

## Out of Scope

- Retrieval and dedup (memc002).
- Wiring the memory services.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-124705 | 20261208-124705 | Step 3b correction: tests/db/test_db_store_impl.py uses a fake without session_vector_enabled, so write_ops uses _vector_enabled(db) (getattr default True) instead of reading the property directly. Files: scripts/agent/memory/write_ops.py |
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
- **Requirement ID**: `REQ-004` (event write without the vector table)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `scripts/agent/memory/write_ops.py`, `tests/agent/memory/test_memory_vec_session.py`
