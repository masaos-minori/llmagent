## Goal
- The rag and session logical pass rule is written once, in `db/recovery_verification.py`, and the recovery drill uses it without any change to its artifacts.

## Priority
Low

## Scope
- **In-Scope**: A public verification function in `recovery_verification.py`, its use in `recovery_drill._verify_rag_session`, the test patch move and an error-path test.
- **Out-of-Scope**: What is verified, the drill's open mode, the drill's exception handling, workflow verification, and `_run_logical_verification` behavior.
- **Dependencies**: Runs after the dbref004 Plan; the dbref007 Plan also edits `recovery_drill.py` and follows this one.
  - **Depends on**: plans/20261223-022631_dbref004_private-helper-cross-imports.md | phase all | both edit `scripts/db/recovery_drill.py` and `tests/db/test_recovery_drill.py`

## Background
`recovery_drill._verify_rag_session` repeats the rag fail-closed rule (unverified dimensions or an inconsistent report) and the session consistency rule that `recovery_verification._verify_rag_logic` and `_verify_session_logic` implement.

## Problem
Two copies of one pass rule.

## Reason for Change
If the pass rule changes in recovery only, a drill would certify a backup that recovery rejects.

## Implementation Intent
Give `recovery_verification` one public function over an open `SQLiteHelper` and the domain that returns `(consistent, detail)`; the drill keeps its own open call and exception handling and stores only the boolean.

## Requirements
- `REQ-001`: `recovery_verification` exposes `verify_logical(db, domain, *, session_vector_enabled=None)` for `rag` and `session`; `None` keeps the current `db.session_vector_enabled` choice, so recovery behaves as before.
- `REQ-002`: `_verify_rag_session` obtains `rag_consistency` and `session_consistent` from it and holds no rule of its own.
- `REQ-003`: Drill artifact keys and values are unchanged, including when the verification raises.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/recovery_verification.py` | Modify: add `verify_logical`, and let `_verify_session_logic` accept an optional vector mode. | Public owner of the pass rule. | REQ-001 / AC-1, AC-3 | `_verify_rag_logic`, `_verify_session_logic`, `_LOGICAL_VERIFIERS`; `_verify_session_logic` passes `db.session_vector_enabled` (checked in Step 3) | `tests/db/test_db_recovery.py`, `tests/db/test_recovery_drill.py` | Verified |
| `scripts/db/recovery_drill.py` | Modify: call `verify_logical` in `_verify_rag_session`, passing `session_vector_enabled`, and remove the four consistency imports. | Removes the copy. | REQ-002, REQ-003 / AC-1, AC-2 | `_verify_rag_session` computes both booleans inline and passes `vector_enabled=session_vector_enabled` (checked in Step 3) | `tests/db/test_recovery_drill.py` | Verified |
| `tests/db/test_recovery_drill.py` | Modify: move the `db.recovery_drill.check_rag_consistency` patch to `db.recovery_verification` and add a test for the `restore_error` artifact. | The patch target moves, and no test covers the error artifact. | REQ-003 / AC-2, AC-4 | `patch("db.recovery_drill.check_rag_consistency", ...)`; `rg -n restore_error tests` returns nothing; `_config()` supplies no `sqlite_vec_so` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/helper.py` | `session_vector_enabled` of an explicit-path helper is `bool(sqlite_vec_so)`. | REQ-001 |
| `scripts/db/session_consistency.py` | `vector_enabled` selects the fingerprinted schema. | REQ-001, REQ-003 |
| `scripts/db/config.py` | `build_db_config` rejects an empty `sqlite_vec_so`. | REQ-001 |
| `tests/db/test_db_recovery.py` | Imports the private verifiers and patches `recovery_verification`. | REQ-001 |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Names both consumers of the fail-closed rule. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-002): `rg -n 'rag_is_consistent|session_is_consistent|check_rag_consistency|check_session_consistency' scripts/db/recovery_drill.py` returns nothing.
- `AC-2` (REQ-002): `uv run pytest tests/db/test_recovery_drill.py` passes with no existing assertion changed.
- `AC-3` (REQ-001): `uv run pytest tests/db/test_db_recovery.py` passes unchanged.
- `AC-4` (REQ-003): The new test shows `verification` equal to `integrity: False`, `restore_error: False`, `schema_matches: True` when the patched `db.recovery_drill.run_integrity_check` raises `sqlite3.Error`, on both the old and new code.

## Tests
- `REQ-003`: new error-path case, written and run before the refactor.
- `REQ-001`, `REQ-002`: existing drill and recovery tests; only the one patch target changes.

## Documentation Impact
N/A: `db_06` section 8 names `_verify_rag_logic` and the drill as consumers of the flags, and both statements stay true (the Issue asks to update only if it becomes wrong).

## Assumptions
- The drill passes its configured `session_vector_enabled` to `verify_logical`. This departs from the Issue's statement that deriving the mode from the helper behaves the same: that holds only when `sqlite_vec_so` is non-empty, and the drill tests build a `DbConfig` without it.
- The name `verify_logical` is free (`rg -nw verify_logical scripts tests` returns nothing).
- Overlap judgment: the dbref004 Plan also targets `recovery_drill.py` and `test_recovery_drill.py`; sequencing dependency, a rename that does not contradict this change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/recovery_verification.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/recovery_drill.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_recovery_drill.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (new public function). Consumers of `_verify_rag_logic` / `_verify_session_logic` (`rg`, checked in Step 3): `_LOGICAL_VERIFIERS` in the same module and `tests/db/test_db_recovery.py` (not affected: their signatures stay compatible, the new argument is optional).

- Function: `verify_logical(db: SQLiteHelper, domain: str, *, session_vector_enabled: bool | None = None) -> tuple[bool, str | None]`; `session` goes to `_verify_session_logic`, other domains to `_LOGICAL_VERIFIERS[domain]`. The drill calls it for `rag` and `session` only.
- Alternative rejected: `(db, domain)` only, reading `db.session_vector_enabled`. With an empty `sqlite_vec_so` and vector mode on, the drill would fingerprint the vector-disabled schema and record `restore_error`, changing its artifact.
- Alternative rejected: reuse `_run_logical_verification`; it turns exceptions into `False` and changes the artifact (Issue).
- Architecture: `recovery_drill` already reaches `recovery_verification` through `db.recovery`; no cycle.
- Fallout: no schema, generated block or size concern.

## Implementation steps
1. **Phase 1: Add the public function**
   - [ ] Add `verify_logical` to `scripts/db/recovery_verification.py` (REQ-001).
2. **Phase 2: Use it in the drill**
   - [ ] Replace the inline rules in `scripts/db/recovery_drill.py` (REQ-002, REQ-003).
3. **Phase 3: Update tests**
   - [ ] Add the error-path test and move the patch in `tests/db/test_recovery_drill.py`; run the new test on the unchanged code first (REQ-003).
4. **Phase 4: Verification**
   - [ ] Run the Validation plan for `scripts/db/recovery_drill.py` (REQ-001, REQ-002, REQ-003).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/recovery_drill.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: move-rule | **Phases**: 2, 3 | **Reason**: the existing drill patch targets the module that stops importing the check

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/recovery_drill.py` | Static | AC-1 `rg` | No match | Matches (the inline rules) |
| `tests/db` | Unit | `uv run pytest tests/db -q` | Pass | 769 passed (`tests/db` with the two capacity test modules) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A drill verdict changes for some mode. → **Mitigation**: The drill passes the same vector value as before; existing vector-disabled and mismatch tests stay unchanged.
- **Risk**: The old patch target silently stops injecting. → **Mitigation**: `patch` on a removed attribute raises, and the unverified cases assert failure.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add verify_logical | Completed | — | 20261223-165212 |  |
| 2 | Call it from the drill | Completed | — | 20261223-165212 |  |
| 3 | Move patch and add error test | Completed | — | 20261223-165212 |  |
| 4 | Run the checks | Completed | — | 20261223-165212 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-163709_01_scripts_db_recovery_verification.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-163709_02_scripts_db_recovery_drill.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-163709_03_tests_db_test_recovery_drill.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004405_dbref006_drill-reuse-logical-verification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-022722
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/db/recovery_verification.py`, `scripts/db/recovery_drill.py`, `tests/db/test_recovery_drill.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent, corrected | `scripts/db/recovery_verification.py` | 1 | AC-1, AC-3 | `tests/db/test_db_recovery.py`, `tests/db/test_recovery_drill.py` | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes | `scripts/db/recovery_drill.py` | 2, 4 | AC-1, AC-2 | `tests/db/test_recovery_drill.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints | `scripts/db/recovery_drill.py` | 2, 4 | AC-1, AC-2 | `tests/db/test_recovery_drill.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `tests/db/test_recovery_drill.py` | 3 | AC-2, AC-4 | `tests/db/test_recovery_drill.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-163709 -->
