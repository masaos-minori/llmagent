## Goal

Derive the `EventType` / `ResolutionState` / `RelationType` member values in
`scripts/agent/memory/enums.py` from the shared contract home (Plan REQ-004, row 5), so the
agent classes stay the named public API but no longer own the literals.

## Scope

**Release unit**: Contract home and derivation

Modify `scripts/agent/memory/enums.py`. Pins live in Plan row 6
(`tests/db/test_session_consistency.py`, own procedure document).

## Assumptions

- `scripts/shared/episodic_values.py` provides the per-value constants before this step runs
  (Plan Phase 1).
- Only the right-hand sides change: member names, member values, class docstrings, and the
  `agent/shared` re-export are unchanged (AC-003).
- `agent` → `shared` is contract-legal (`.importlinter` hierarchy, `shared-is-leaf` at `:23`);
  the `db` → `agent` prohibition is untouched.

## Design decisions

- Assign each member from its shared constant (`FAILURE = EVENT_TYPE_FAILURE`, …) rather than
  iterating the tuple, so the declaration order stays readable and mypy keeps a concrete
  member type per name.
- Keep the class docstrings as they are: `docs/23_agent/agent_11_04_memory-module-reference-generated.md:46`
  is generated from them, so no regeneration is needed.

## Alternatives considered

- Building the enums from the shared tuples with a loop (rejected: loses per-member names and
  the generated documentation table's per-member rows).
- Keeping literals and only adding pins (Plan route B, recorded in UNK-01; the chosen route is A).

## Implementation

### Target file
`scripts/agent/memory/enums.py`

### Procedure

1. Import the shared per-value constants.
2. Replace each member's literal with the corresponding constant in `EventType` (`:20-28`),
   `ResolutionState` (`:31-36`), `RelationType` (`:39-44`).

### Method

Right-hand-side swap only; declaration order and member names unchanged.

### Details

- The module docstring header must still resolve at HEAD (`tools/check_docstrings.py` clean at
  HEAD; the file is not in the baseline).
- If mypy flags the non-literal assignment, keep the value annotation rather than reverting to
  a literal; the point of the row is that the literals move to `shared`.

## Compatibility considerations

- Member values are the same strings, so consumers that compare against `EventType.FAILURE`
  or serialize the value are unaffected (`tests/agent` memory tests stay green).
- `agent/shared/__init__.py` re-export surface is unchanged.

## Security considerations

N/A: constant values only.

## Rollback considerations

Restore the literal right-hand sides; the shared module stays valid for the `db` consumers.

## Validation plan

- Targeted tests: `uv run pytest tests/agent -q` (member values unchanged).
- Pins from Plan row 6 run in the same cycle.
- Gates: `uv run ruff check scripts/ tests/`, `uv run mypy scripts/`,
  `PYTHONPATH=scripts uv run lint-imports` (10 kept, 0 broken),
  `uv run python tools/check_docstrings.py`.
- Full suite: `uv run pytest`.

## Completion criteria

- No string literal for an episodic value remains in this module.
- Member names and values match HEAD exactly.
- Import contracts stay kept with the new `agent` → `shared` edge.

## Out of Scope

- The drift-pin tests (Plan rows 6-7, own procedure documents).
- The generated enum table in `docs/23_agent/` (docstrings unchanged, no regeneration).
- Naming row in `docs/40_shared/shared_01_overview.md` (Plan row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-094338 | 20261222-094338 | Right-hand-side swap only; member names, order, docstrings, RetrievalMode, and the `agent/shared` re-export unchanged (AC-003). Deviation: the file is in the baseline (`agent/memory/enums.py` missing separator, `:37`) contrary to the Details claim; no gate impact |
| 2 | Add or update tests per Validation plan | Completed | 20261222-094338 | 20261222-094338 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-094338 | 20261222-094338 | tests/agent 5881 passed; ruff/mypy/lint-imports (10 kept, 0 broken with the new agent to shared edge inside the existing contracts)/check_docstrings Pass; end-of-batch full suite Pass, diff-cover Pass |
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
- **Requirement ID**: REQ-004
- **Source issue**: `issues/done/20261221-055134_dbrev006_db-enum-value-mirrors.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-141136_dbrev006_db-enum-value-mirrors.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-21 21:06:39 JST
- **Related target files**: `scripts/agent/memory/enums.py`
