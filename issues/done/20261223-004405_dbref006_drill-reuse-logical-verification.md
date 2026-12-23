# Make the recovery drill reuse the recovery logical verification

## Priority
Low

## Summary
The drill restates the logical pass/fail rules that `recovery_verification` already defines.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed, with one correction to the approach. The pass rules are duplicated. Reusing the whole of `_run_logical_verification` would change the drill artifact: it turns `sqlite3.Error` and `RuntimeError` into a `False` result, while the drill records `{"integrity": False, "restore_error": False}` for them. Only the pass rule on an already-open helper can be shared. For an explicit-path helper `session_vector_enabled` equals "an extension path was supplied", so the rule behaves the same for the drill. `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` names both consumers of the fail-closed rule.

## Problem
`Explicit in code`: `recovery_drill._verify_rag_session` repeats the rag fail-closed rule (unverified dimensions or an inconsistent report) and the session consistency rule, including when to load sqlite-vec, which `recovery_verification._verify_rag_logic`, `_verify_session_logic` and `_run_logical_verification` also implement.

## Reason for Change
If the pass rule changes in recovery only, a drill would certify a backup that recovery rejects.

## Implementation Intent
Recommended option: give `recovery_verification` one public function that takes an open `SQLiteHelper` and the domain and returns `(consistent, detail)`. The drill keeps its own open call (default mode, on a disposable copy) and its own exception handling, and stores only the boolean.

## Target Files or Areas
- `scripts/db/recovery_drill.py`
- `scripts/db/recovery_verification.py`
- `tests/db/test_recovery_drill.py`

## Required Changes
- Add the public verification function over `_LOGICAL_VERIFIERS`.
- Call it from `_verify_rag_session` and drop the drill's own rule.
- Move the `db.recovery_drill.check_rag_consistency` test patch to `db.recovery_verification`.

## Constraints
- The drill artifact keys and values are unchanged, including on the error path.
- The drill works on an isolated copy only.

## Acceptance Criteria
- The pass rule for rag and session is written once.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/db`.

## Documentation Impact
Check the sentence in `db_06` that names both consumers; update only if it becomes wrong.

## Out of Scope
- What is verified.

## Dependencies
- `issues/20261223-004403_dbref004_private-helper-cross-imports.md` and `issues/20261223-004406_dbref007_canonical-ddl-selection.md` also edit `recovery_drill.py`; do not run in parallel.

## Unresolved Questions
N/A: the drill keeps its current open mode (recommended option)

## AI Implementation Instruction
Preserve fail-closed handling of unverified dimensions.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004405
- **Related target files**: `scripts/db/recovery_drill.py`, `scripts/db/recovery_verification.py`, `tests/db/test_recovery_drill.py`
