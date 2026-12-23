## Goal
- Modify: move the `db.recovery_drill.check_rag_consistency` patch to `db.recovery_verification` and add a test for the `restore_error` artifact.

## Scope
**Release unit**: move-rule
- One file: `tests/db/test_recovery_drill.py`.

## Assumptions
- The drill passes its configured `session_vector_enabled` to `verify_logical`. This departs from the Issue's statement that deriving the mode from the helper behaves the same: that holds only when `sqlite_vec_so` is non-empty, and the drill tests build a `DbConfig` without it.
- The name `verify_logical` is free (`rg -nw verify_logical scripts tests` returns nothing).
- Overlap judgment: the dbref004 Plan also targets `recovery_drill.py` and `test_recovery_drill.py`; sequencing dependency, a rename that does not contradict this change.

## Design decisions
- Path B (new public function). Consumers of `_verify_rag_logic` / `_verify_session_logic` (`rg`, checked in Step 3): `_LOGICAL_VERIFIERS` in the same module and `tests/db/test_db_recovery.py` (not affected: their signatures stay compatible, the new argument is optional).
- Function: `verify_logical(db: SQLiteHelper, domain: str, *, session_vector_enabled: bool | None = None) -> tuple[bool, str | None]`; `session` goes to `_verify_session_logic`, other domains to `_LOGICAL_VERIFIERS[domain]`. The drill calls it for `rag` and `session` only.
- Alternative rejected: `(db, domain)` only, reading `db.session_vector_enabled`. With an empty `sqlite_vec_so` and vector mode on, the drill would fingerprint the vector-disabled schema and record `restore_error`, changing its artifact.
- Alternative rejected: reuse `_run_logical_verification`; it turns exceptions into `False` and changes the artifact (Issue).
- Architecture: `recovery_drill` already reaches `recovery_verification` through `db.recovery`; no cycle.
- Fallout: no schema, generated block or size concern.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/db/test_recovery_drill.py`
### Procedure
- Add the error-path test and move the patch in `tests/db/test_recovery_drill.py`; run the new test on the unchanged code first (REQ-003).
### Method
- The patch target moves, and no test covers the error artifact.
### Details
- The patch target moves, and no test covers the error artifact.
- `REQ-003`: Drill artifact keys and values are unchanged, including when the verification raises.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- AC-1 `rg`
- `uv run pytest tests/db -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-2` (REQ-002): `uv run pytest tests/db/test_recovery_drill.py` passes with no existing assertion changed.
- `AC-4` (REQ-003): The new test shows `verification` equal to `integrity: False`, `restore_error: False`, `schema_matches: True` when the patched `db.recovery_drill.run_integrity_check` raises `sqlite3.Error`, on both the old and new code.

## Out of Scope
- What is verified, the drill's open mode, the drill's exception handling, workflow verification, and `_run_logical_verification` behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-165212 | 20261223-165212 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-165212 | 20261223-165212 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-165212 | 20261223-165212 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261223-004405_dbref006_drill-reuse-logical-verification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-022722_dbref006_drill-reuse-logical-verification.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-163709
- **Related target files**: `tests/db/test_recovery_drill.py`
