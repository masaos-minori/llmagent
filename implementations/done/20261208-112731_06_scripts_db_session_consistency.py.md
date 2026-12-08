## Goal

Make `check_session_consistency()` use the mode DDL for the fingerprint and skip every vector query in the disabled mode (`REQ-004`).

## Scope
**Release unit**: mode-switch

`check_session_consistency`, `_check_schema_fingerprint`, `_check_canonical_relations` and `_check_canonical_values` in this module.

## Assumptions

- Owner decision 2026-12-08 (recorded in the Plan): the vector schema mode is the typed setting `session_vector_enabled`, default `True` (current behavior), independent of the runtime `memory_embed_enabled`; a mode mismatch is the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate, with no migration.
- The only production callers are `scripts/db/recovery_verification.py` and `scripts/db/recovery_drill.py`; both are rows of this Plan and pass the mode. Tests call the function with a fake helper that has no mode property, so the mode is a keyword argument, not read from the helper (checked in Step 3).
- In the disabled mode the vector counters of `SessionConsistencyReport` stay at their zero defaults; no report field is added or removed.
- `session_consistency.py` is 14137 B, under the 32768 B gate.

## Design decisions

- `check_session_consistency(db, *, vector_enabled: bool = True)` (new keyword) forwards the flag to the three helpers.
- `_check_schema_fingerprint(db, vector_enabled)` builds `build_session_schema_sql(get_embedding_dims(), vector_enabled=vector_enabled)`.
- `_check_canonical_relations` returns `vec = 0` and `vec_orphan = 0` and `_check_canonical_values` skips the single pass over `episodic_events_vec` when the flag is false; FTS, events and relations checks are unchanged and still required.

## Alternatives considered

Detecting the vector table by `sqlite_master` here was rejected: the fingerprint must know the expected mode, so an explicit flag is the single source.

## Implementation
### Target file
`scripts/db/session_consistency.py`

### Procedure
- Add the keyword parameter and thread it into the three helper functions.
- Guard the `episodic_events_vec` queries (count, orphan count, the embedding scan) with the flag.
- Update the module and function docstrings: the shape gate is mode-specific and a mismatch raises the same `RuntimeError`.

### Method
- Keep per-group `try/except sqlite3.Error` isolation as is.
- The default `True` keeps current behavior for every other caller.

### Details
- `is_consistent` and the report dataclass are unchanged.
- Do not skip the FTS gap check: FTS stays required in both modes.

### Companion test files
- `tests/db/test_session_consistency.py`
  - Procedure: Add a disabled-mode fixture built from `build_session_schema_sql(EMBED_DIMS, vector_enabled=False)`; assert a healthy disabled database is consistent with `vector_enabled=False`, that vector counts stay zero, that an FTS gap is still a finding, and that `vector_enabled=True` on a disabled database (and the reverse) raises the fingerprint `RuntimeError`.
  - Validation: `uv run pytest tests/db/test_session_consistency.py` passes.

## Compatibility considerations

Default argument preserves behavior for the enabled mode. Report shape is unchanged.

## Security considerations

N/A: read-only queries; no content leaves the report (counts only, as today).

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on the changed Python files, then `uv run python tools/run_validation_gates.py` after `git add -N` of new files.
- `uv run pytest tests/db/test_session_consistency.py tests/db/test_db_recovery.py`.

## Completion criteria

- Both modes pass the consistency check on a healthy database and both refuse a database of the other mode.
- No vector query runs in the disabled mode.

## Out of Scope

- Callers' mode plumbing (their rows).
- Report dataclass changes.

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
- **Requirement ID**: `REQ-004` (mode-aware consistency check)
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105236_memc001_vector-optional-sqlite-invariants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-112731
- **Related target files**: `scripts/db/session_consistency.py`, `tests/db/test_session_consistency.py`
