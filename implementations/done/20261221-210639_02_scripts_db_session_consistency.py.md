## Goal

Replace the hand-written episodic value tuples in `scripts/db/session_consistency.py` with
imports from `scripts/shared/episodic_values.py` (Plan REQ-002, row 2), and update the
mirror comment that currently explains the duplication.

## Scope

**Release unit**: Contract home and derivation

Modify `scripts/db/session_consistency.py`; the drift-pin tests are in Plan row 6
(`tests/db/test_session_consistency.py`, own procedure document).

## Assumptions

- `scripts/shared/episodic_values.py` exists with the names recorded in Plan row 1 before
  this step runs (Plan execution order Phase 1 → row 1 first).
- The three tuples are the only value definitions in this module: the import already exists
  (`from shared.types import ConsistencyReport`, `:17`), so the layer contract is not new.
- `ruff` `RUF005` (grandfathered baseline `:156`) is unrelated to this change.

## Design decisions

- The private tuple names stay (`_EVENT_TYPE_VALUES`, `_RESOLUTION_STATE_VALUES`,
  `_RELATION_TYPE_VALUES`), bound to the shared tuples, so the consistency checks and the
  existing tests that read them are untouched by the rename-free swap.
- The comment at `:25-28` is reworded, not deleted: it currently states the values are read
  as copies "from the db side rather than importing the DTO contract", which becomes false
  once the values come from `shared`. The replacement sentence should say the values come
  from `shared.episodic_values` and that the pin lives in `tests/db/test_session_consistency.py`.

## Alternatives considered

- Importing `agent.memory.enums` directly (rejected by the Plan: `db` → `agent` is contract-
  illegal, `.importlinter` `db-only-uses-shared` at `:34`).
- Deleting the module-level names and reading the shared tuples at each check site (rejected:
  larger diff and it breaks the existing test fixtures that import the names).

## Implementation

### Target file
`scripts/db/session_consistency.py`

### Procedure

1. Add `from shared.episodic_values import ...` alongside the existing `shared.types` import.
2. Replace the tuple literals at `:29-36`, `:37`, `:38-42` with assignments from the shared
   tuples.
3. Reword the comment at `:25-28` per Design decisions.

### Method

Literal-to-import swap; no logic change in the consistency checks.

### Details

- Do not touch `_IMPORTANCE_MIN` / `_IMPORTANCE_MAX` (`:43` and the following line): numeric
  bounds are Plan Out-of-Scope.
- Keep the type annotations (`tuple[str, ...]`) on the three module-level names so mypy sees
  the same shapes.
- The mirror comment's "SSOT for the canonical shape" wording stays accurate: the DDL
  constraint is still the shape authority, now composed from the same shared values (row 4).

## Compatibility considerations

- No signature, return shape, or error type changes; `tools/check_docstrings.py` baseline
  entry `:104` (`db/session_consistency.py`) still applies — the header line must resolve at
  HEAD after the comment rewrite.
- Existing callers of `check_session_consistency` are unaffected.

## Security considerations

N/A: no I/O, no secrets, no subprocess.

## Rollback considerations

Restore the three tuple literals and the original comment; the shared module can stay unused
without breaking this module.

## Validation plan

- Gate: `uv run ruff check scripts/ tests/`, `uv run mypy scripts/`, `uv run lint-imports`
  (`db-only-uses-shared` must stay kept).
- Targeted tests: `uv run pytest tests/db/test_session_consistency.py` (existing behavior
  tests plus the new pins from Plan row 6).
- Full suite: `uv run pytest`.
- `tools/run_validation_gates.py` per `rules/tool-gates.md` (no `docs/` row applies to this
  document; the docs gate belongs to Plan row 8).

## Completion criteria

- No value literal for the three vocabularies remains in this module.
- Behavior tests still pass with the same report counts.
- The module-level comment no longer claims a copy that no longer exists.

## Out of Scope

- The new drift-pin tests (Plan row 6, own procedure document).
- Naming row in `docs/40_shared/shared_01_overview.md` (Plan row 8, own procedure document).
- Importance bounds and the workflow status mirrors (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-094338 | 20261222-094338 | Import added to the existing shared block; tuple literals swapped; comment reworded per Design decisions. Deviations: the `:17` import citation drifted (shared block at `:18`, `ConsistencyReport` now via `db.models` `:21`); the baseline entry `:104` claim is stale (file not in baseline at HEAD, clean pass kept); annotation dropped because AC-001's `NAME: tuple` pattern conflicts with keeping it — mypy still sees `tuple[str, ...]` via inference from the annotated shared tuples (AC-001 wins) |
| 2 | Add or update tests per Validation plan | Completed | 20261222-094338 | 20261222-094338 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-094338 | 20261222-094338 | Targeted tests green (26); ruff/mypy/lint-imports/check_docstrings Pass; no value literals remain (AC-001 rg clean); end-of-batch full suite Pass, diff-cover Pass |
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
- **Requirement ID**: REQ-002
- **Source issue**: `issues/done/20261221-055134_dbrev006_db-enum-value-mirrors.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-141136_dbrev006_db-enum-value-mirrors.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-21 21:06:39 JST
- **Related target files**: `scripts/db/session_consistency.py`
