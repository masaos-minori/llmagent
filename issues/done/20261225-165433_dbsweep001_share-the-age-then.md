# Share the age-then-count sweep in artifact retention

## Priority
Low

## Summary
Give the three artifact sweeps one age-then-count routine.

## Background
`issues/done/20261223-004402_dbref003_retention-delete-duplication.md` shared the `delete_by_age` and `delete_beyond_limit` primitives; the sequence around them is still repeated.

## Problem
`_sweep_rotation_archives` (`artifact_retention.py:87`), `_sweep_drill_artifacts` (`:133`), and `_sweep_quarantine_dirs` (`:174`) each call both primitives with a fresh candidate glob and log the same message shape. `_unlink_candidate` (`:77`) and `_rmtree_candidate` (`:82`) only wrap `Path.unlink` and `shutil.rmtree`.

## Reason for Change
A fix to the ordering or logging of a sweep has to be made three times.

## Implementation Intent
One private function taking the candidate factory, limits, key names, `min_keep`, delete callable, and log noun.

## Target Files or Areas
- `scripts/db/artifact_retention.py`
- `tests/db/test_db_maintenance.py`

## Required Changes
- Add the shared routine and use it in the three sweeps.
- Pass `Path.unlink` and `shutil.rmtree` directly, or keep a wrapper only where a test needs the patch seam and cannot use another.
- Update the two patch strings for `db.artifact_retention._unlink_candidate`.

## Constraints
`min_keep` per class (archives 1, drill 0, quarantine 1), the directory-name guard, key names in `ValueError`, counts, and log text are unchanged.

## Acceptance Criteria
- `delete_by_age` and `delete_beyond_limit` each have one call site in the module.
- Existing sweep tests pass.

## Testing Expectations
Run `ruff check`, `ruff format --check`, `mypy`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/db`.

## Documentation Impact
N/A: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` names the three `_sweep_*` functions, which remain.

## Out of Scope
`purge_corrupt_archives` and `_sweep_stale_work_files`.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the three `_sweep_*` names.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165433
- **Related target files**: scripts/db/artifact_retention.py

## Verification (adversarial, 2026-12-25)
- Confirmed. The wrappers are only needed by two tests, which can patch `pathlib.Path.unlink`, so both wrappers go.
