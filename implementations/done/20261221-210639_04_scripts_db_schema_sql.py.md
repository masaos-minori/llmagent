## Goal

Compose the episodic vocabulary literals in `scripts/db/schema_sql.py` from the shared
contract home (Plan REQ-003, row 4) while keeping the built session DDL byte-identical.

## Scope

**Release unit**: Contract home and derivation

Modify `scripts/db/schema_sql.py`. Drift pins live in Plan row 6
(`tests/db/test_session_consistency.py`, own procedure document).

## Assumptions

- `scripts/shared/episodic_values.py` exists with `EVENT_TYPE_VALUES`,
  `RESOLUTION_STATE_VALUES`, `RELATION_TYPE_VALUES`, `RESOLUTION_STATE_DEFAULT` before this
  step runs (Plan Phase 1).
- The vocab sites at HEAD are `:115` (`event_type`), `:116` (`DEFAULT 'unresolved'` plus the
  `resolution_state` `CHECK`), `:134` (`relation_type`); the template `_SESSION_SCHEMA_TEMPLATE`
  (`:84`) is consumed only by `build_session_schema_sql` (`:178-188`), which already does a
  `.replace("DIMS", str(dims))`.
- The fingerprint manifest `registry/manifests/db_schema_versions.yaml` has no `schema_sql.py`
  entry (its three `kind: schema` sources are `audit_store/ddl.py`, `eventbus/schema.sql`,
  `shared/mcp_dedup_schema.py`), so "regenerate the manifest" is N/A; the live gate is the
  runtime `assert_matches` at `scripts/db/create_schema.py:63`.

## Design decisions

- Keep the template readable: replace the four vocab sites with unique placeholder tokens and
  substitute them in `build_session_schema_sql`, following the existing `DIMS` mechanism rather
  than converting the whole template to an f-string.
- Composition must reproduce HEAD bytes exactly: single-quoted values, `", "` separators, the
  column alignment at `:115`/`:116`/`:134`, and the `DEFAULT 'unresolved'` clause built from
  `RESOLUTION_STATE_DEFAULT`. The before/after snapshot is the acceptance gate (AC-002), not a
  nicety.
- Add the mirror-pin comment inside the session tables in the workflow-status style (the
  precedent comments at `:201`/`:212`), naming `shared/episodic_values` and the pin test.

## Alternatives considered

- f-string template (rejected: changes the constant shape the Plan pins as a plain string and
  makes the byte-identity diff harder to read).
- Leaving the DDL literals as literals and only adding pins (rejected by the Plan's chosen
  route A; route B remains recorded in UNK-01).

## Implementation

### Target file
`scripts/db/schema_sql.py`

### Procedure

1. Snapshot `build_session_schema_sql(384)` in both `vector_enabled` modes and the workflow DDL
   text hash before editing.
2. Replace the four vocab sites with placeholder tokens and substitute them from the shared
   tuples in `build_session_schema_sql`.
3. Add the mirror-pin comment in the workflow-status style.
4. Re-run the snapshot and confirm byte-identity.

### Method

Token substitution at build time; no change to the template's structural text.

### Details

- `tests/db/test_create_schema.py:98-134` embeds a copy of the session DDL text; it must stay
  green without editing the embedded copy (AC-002).
- The module docstring header must still resolve (`tools/check_docstrings.py` covers
  `db/schema_sql.py`).
- Do not touch the workflow-status comments at `:201`/`:212`: the workflow vocabularies are Plan
  Out-of-Scope.

## Compatibility considerations

- Built DDL is byte-identical, so live databases, the runtime fingerprint gate, and the
  deployment schema gate see no diff; no persisted schema change.
- `build_session_schema_sql` signature and return shape are unchanged.

## Security considerations

N/A: DDL text composition only, no execution path change.

## Rollback considerations

Restore the literal vocab sites; the shared module remains used by rows 2-3 and 5, so a
rollback here does not invalidate them.

## Validation plan

- Snapshot diff empty for `build_session_schema_sql(384)` in both modes.
- Targeted tests: `uv run pytest tests/db/test_create_schema.py -q` (embedded DDL copies
  unchanged), plus the new pins from Plan row 6.
- Gates: `uv run ruff check scripts/ tests/`, `uv run mypy scripts/`, `uv run lint-imports`
  (`db-only-uses-shared` stays kept), `uv run python tools/check_docstrings.py`.
- Full suite: `uv run pytest`; `uv run python tools/run_validation_gates.py --full` (the schema
  gate sees no DDL diff).

## Completion criteria

- The four vocab sites in the template no longer contain value literals.
- Before/after snapshots are byte-identical in both modes.
- `tests/db/test_create_schema.py` is green without editing its embedded copies.

## Out of Scope

- The workflow `status` vocabulary mirrors (`:201`, `:212`) — already pinned by
  `tests/db/test_create_schema.py:764-771`, Plan Out-of-Scope.
- Regenerating the schema fingerprint manifest (N-A with evidence, Assumptions).
- Drift-pin tests (Plan row 6) and the docs naming row (Plan row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-094338 | 20261222-094338 | Snapshot before edit recorded; four vocab sites replaced with unique tokens (EVENT_TYPES, RESOLUTION_STATES, RELATION_TYPES, STATE_DEFAULT), substituted in `build_session_schema_sql` via a `_quoted_values` helper (single-quoted, `, ` separators, alignment kept). Deviation (owner-approved): the mirror-pin comment is a Python comment block outside the template string; inside-template SQL comments conflicted with the raw sha256 pins in `tests/db/test_create_schema.py` (`test_enabled_ddl_is_byte_identical_to_the_historical_ddl[4]/[1024]` failed with SQL comments) |
| 2 | Add or update tests per Validation plan | Completed | 20261222-094338 | 20261222-094338 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-094338 | 20261222-094338 | After snapshot: raw byte-identical in both modes and workflow hash unchanged (also equal via normalize_ddl as backup); tests green without editing embedded copies (102); ruff/mypy/lint-imports/check_docstrings Pass; end-of-batch full suite Pass, diff-cover Pass |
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
- **Requirement ID**: REQ-003, REQ-005
- **Source issue**: `issues/done/20261221-055134_dbrev006_db-enum-value-mirrors.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-141136_dbrev006_db-enum-value-mirrors.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-21 21:06:39 JST
- **Related target files**: `scripts/db/schema_sql.py`
