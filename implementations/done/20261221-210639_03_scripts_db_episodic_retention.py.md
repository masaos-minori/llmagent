## Goal

Replace the hand-written `_EXPIRING_STATES` tuple in `scripts/db/episodic_retention.py` with
the shared contract home (Plan REQ-002, row 3) and update the comment that explains it.

## Scope

**Release unit**: Contract home and derivation

Modify `scripts/db/episodic_retention.py`; the drift pin is in Plan row 7
(`tests/db/test_episodic_retention.py`, own procedure document).

## Assumptions

- `scripts/shared/episodic_values.py` defines `EXPIRING_RESOLUTION_STATES` before this step
  runs (Plan Phase 1, row 1 first).
- The membership order at HEAD is `("resolved", "verified")` (`:23`), which is what the
  retention SQL relies on (`:92`, `:98`): the placeholder count and the `WHEN ? THEN ?`
  pairs are built by iterating the tuple, so order and length must not change.

## Design decisions

- Keep the module-level name `_EXPIRING_STATES`, bound to `EXPIRING_RESOLUTION_STATES`,
  rather than importing the shared name and rewriting the two SQL sites. This keeps the
  existing SQL construction byte-identical and keeps the name that Plan row 7 pins.
- The comment at `:21-22` is reworded: it currently describes the tuple as a policy fact
  ("Resolution states the state rule does not protect"). The protection semantics stay, but
  the sentence must say the values come from `shared.episodic_values` and that the pin lives
  in `tests/db/test_episodic_retention.py`.

## Alternatives considered

- Import `EXPIRING_RESOLUTION_STATES` and drop the private alias (rejected: it changes the
  two call sites for no behavior gain and removes the symbol Plan row 7 pins; recorded here
  so the test procedure stays consistent with the alias).

## Implementation

### Target file
`scripts/db/episodic_retention.py`

### Procedure

1. Add `from shared.episodic_values import EXPIRING_RESOLUTION_STATES` with the existing
   imports.
2. Replace the literal at `:23` with `_EXPIRING_STATES = EXPIRING_RESOLUTION_STATES`.
3. Reword the comment at `:21-22` per Design decisions.

### Method

Literal-to-import swap; the retention SQL construction at `:92` and `:98` is untouched.

### Details

- The module docstring header line must still resolve at HEAD (`tools/check_docstrings.py`
  baseline entry `:93` covers `db/episodic_retention.py`).
- Do not touch `EpisodicRetentionPolicy` or the importance threshold logic.

## Compatibility considerations

- No public API change: the retention entry points and report shapes are unchanged.
- `tests/db/test_episodic_retention.py` currently reads the module through `import
  db.episodic_retention as episodic_retention` (`:19`), so the alias must stay module-level.

## Security considerations

N/A: constant values only, no I/O beyond the existing retention queries.

## Rollback considerations

Restore the literal tuple at `:23` and the original comment; the shared module stays
harmless if unused.

## Validation plan

- Gate: `uv run ruff check scripts/ tests/`, `uv run mypy scripts/`, `uv run lint-imports`
  (`db-only-uses-shared` stays kept).
- Targeted tests: `uv run pytest tests/db/test_episodic_retention.py -q` (eligibility,
  protection precedence, and the fail-closed tests stay green).
- Full suite: `uv run pytest`.
- `tools/run_validation_gates.py` per `rules/tool-gates.md` (no `docs/` row applies to this
  document; the docs gate belongs to Plan row 8).

## Completion criteria

- No value literal for the expiring states remains in this module.
- Retention behavior is unchanged for every existing test case.
- The comment names the contract home instead of restating the values.

## Out of Scope

- The drift-pin test (Plan row 7, own procedure document).
- Naming row in `docs/40_shared/shared_01_overview.md` (Plan row 8, own procedure document).
- Importance threshold and period policy logic (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-094338 | 20261222-094338 | Alias kept bound to the shared tuple; comment reworded per Design decisions; SQL sites `:92`/`:98` untouched. Deviation: the baseline entry `:93` claim is stale (file not in baseline at HEAD, clean pass kept). AC-001 rg clean over scripts/db after this row |
| 2 | Add or update tests per Validation plan | Completed | 20261222-094338 | 20261222-094338 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-094338 | 20261222-094338 | Targeted tests green (27); ruff/mypy/lint-imports/check_docstrings Pass; end-of-batch full suite Pass, diff-cover Pass |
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
- **Requirement ID**: REQ-002, REQ-005
- **Source issue**: `issues/done/20261221-055134_dbrev006_db-enum-value-mirrors.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-141136_dbrev006_db-enum-value-mirrors.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-21 21:06:39 JST
- **Related target files**: `scripts/db/episodic_retention.py`
