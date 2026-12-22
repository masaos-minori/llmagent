## Goal

Create the shared-leaf value home for the episodic vocabularies (Plan REQ-001, Route A):
per-value string constants plus four tuples (three full sets and the expiring subset),
imported by `scripts/db` and `scripts/agent/memory/enums.py` through the rest of this plan.

## Scope

**Release unit**: Contract home and derivation

Create `scripts/shared/episodic_values.py` (new).

## Assumptions

- Values are the literals at `scripts/db/session_consistency.py:29-42`,
  `scripts/db/episodic_retention.py:23`, and `scripts/agent/memory/enums.py:20-44`; the
  Plan fixes which source each tuple's order comes from (`:29-42` for the full sets,
  `:23` for the expiring subset).
- `shared` stays a leaf: stdlib-only imports, no `shared` → `db` or `shared` → `agent`
  import (`.importlinter` `shared-is-leaf` at `:23`).
- The plan's Design (UNK-01) already decided the shared-leaf route; nothing here reopens
  that decision.

## Design decisions

- Names are the Plan's REQ-001 names: `EVENT_TYPE_VALUES` (new), `RESOLUTION_STATE_VALUES` (new),
  `RELATION_TYPE_VALUES` (new), `EXPIRING_RESOLUTION_STATES` (new), `RESOLUTION_STATE_DEFAULT` (new). Module-level
  constants in `shared/` are uppercase in the house style (`scripts/shared/memory_defaults.py:8`,
  `scripts/shared/tool_constants.py:33`).
- Per-value constants (`EVENT_TYPE_FAILURE` (new), `RESOLUTION_STATE_UNRESOLVED` (new), …) let enum members in
  row 5 reference a single value; the tuples are built from those constants so a value and its
  tuple entry cannot drift inside the module.
- `EXPIRING_RESOLUTION_STATES` (new) is its own tuple rather than a computed subset, because the Plan
  pins its membership order to `episodic_retention.py:23` (the state-rule semantics stay in the
  caller); the relation between the expiring tuple and the default state is pinned in row 7, not
  computed here.

## Alternatives considered

- A mapping instead of constants + tuples (rejected: the DDL composition in row 4 needs
  ordered tuples, and enum assignment in row 5 needs single values).
- Keeping `skills/DESIGN.md` Shared Vocabulary rows (N/A per Plan Out-of-Scope: that
  section holds skill terminology, not module names).

## Implementation

### Target file
`scripts/shared/episodic_values.py` (new)

### Procedure

1. Create the module with a shebang and a module docstring in the house style of
   `scripts/shared/vector_validation.py` (the precedent leaf).
2. Define the per-value constants, then the four tuples assembled from them in the order
   the Plan pins.

### Method

Plain module-level constants and tuple literals; no functions, no runtime validation
(house rule: a validation function that does not validate is not defined here).

### Details

- The file is not in `tools/check_docstrings_baseline.txt`, so it must pass
  `tools/check_docstrings.py` from the start; the header line must resolve as a real path
  at HEAD once the file exists.
- Do not import `db` or `agent` here even for typing.

## Compatibility considerations

- Existing importers are unaffected: nothing imports this module yet; rows 2-5 add the
  imports.
- ruff annotation rules: annotate the module-level constants as str and tuple[str, ...].

## Security considerations

N/A: constant values only, no I/O, no secrets.

## Rollback considerations

A single new file: revert by deleting it, which also invalidates rows 2-5 that import it.

## Validation plan

- Gate: `uv run ruff check scripts/ tests/`, `uv run mypy scripts/`, `uv run lint-imports`
  (`shared-is-leaf` must stay kept), `uv run python tools/check_docstrings.py` (no baseline
  entry, so a clean pass is required).
- Tests: the pins live in `tests/db/test_session_consistency.py` (Plan row 6, own
  procedure document). A minimal import smoke test belongs there, not here.

## Completion criteria

- Module importable from both `db` and `agent.memory` with no contract violation.
- Tuple contents equal the HEAD literals of the three mirrored sources.

## Out of Scope

- Replacing the consumers (rows 2-5) and the drift-pin tests (rows 6-7).
- `skills/DESIGN.md` Shared Vocabulary rows (N/A per Plan Out-of-Scope).
- `docs/40_shared/shared_01_overview.md` naming row (Plan row 8, own procedure document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-094338 | 20261222-094338 | Created; house-style header resolves at HEAD; constants annotated, tuples assembled from constants; orders per Plan pins |
| 2 | Add or update tests per Validation plan | Completed | 20261222-094338 | 20261222-094338 | N/A per Validation plan: pins live in Plan row 6; import smoke check ran here |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-094338 | 20261222-094338 | ruff/ruff format/mypy/lint-imports (10 kept, 0 broken)/check_docstrings (no baseline entry, clean) Pass; tuple contents equal HEAD literals of the three sources (completion criteria); end-of-batch full suite Pass, diff-cover Pass |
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
- **Requirement ID**: REQ-001
- **Source issue**: `issues/done/20261221-055134_dbrev006_db-enum-value-mirrors.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-141136_dbrev006_db-enum-value-mirrors.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-21 21:06:39 JST
- **Related target files**: `scripts/shared/episodic_values.py`
