## Goal
- The helpers shared across `db` modules and `deploy/init_db.sh` have public names, and no old name remains in `scripts/`, `deploy/`, `tests/` or `docs/`.

## Priority
Low

## Scope
- **In-Scope**: Renaming `_handle_maintenance_error`, `_resolve_archive_dir` and `_archive_db_file` to `handle_maintenance_error`, `resolve_archive_dir` and `archive_db_file`, with every user, patch string and mention. `_retention_guard` becomes public in the dbref003 Plan.
- **Out-of-Scope**: Private imports inside one split module family (`recovery` with `recovery_*`, `rag_consistency` with `rag_consistency_queries`), aliases for old names, and behavior changes.
- **Dependencies**: Runs after the dbref003 Plan. The dbref006 Plan (recovery_drill.py) and the dbref008 issue (rotation.py) edit shared files; do not run in parallel.
  - **Depends on**: plans/20261223-022556_dbref003_retention-delete-duplication.md | phase all | it moves `_retention_guard` to `db/retention.py` and edits `maintenance.py` and `artifact_retention.py`

## Background
`artifact_retention`, `recovery_drill` and the Python heredoc in `deploy/init_db.sh` import underscore-prefixed helpers from other `db` modules.

## Problem
Private names are used as cross-module interfaces.

## Reason for Change
A private name used by a deploy script can be renamed without anyone noticing the break until deployment.

## Implementation Intent
Rename the shared helpers to public names and update all users together.

## Requirements
- `REQ-001`: The three helpers are renamed, with no alias and no behavior change; `artifact_retention`, `recovery_drill` and the `init_db.sh` heredoc import no private name from `maintenance`, `rotation` or `retention`.
- `REQ-002`: Tests use the new names in imports and patch strings.
- `REQ-003`: `db_06`, `db_07` and code docstrings name the new names.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/maintenance.py` | Modify: rename `_handle_maintenance_error` to `handle_maintenance_error` and update the docstrings that name it and `db.rotation._resolve_archive_dir`. | Imported by `artifact_retention`. | REQ-001, REQ-003 / AC-1 | `def _handle_maintenance_error`, its calls in `_stopped_or_error` and `purge_corrupt_archives`, and the `DbMaintenanceConfig` docstring (checked in Step 3) | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/db/rotation.py` | Modify: rename `_resolve_archive_dir` and `_archive_db_file` and their internal calls. | Both are imported by other modules. | REQ-001 / AC-1 | `def _resolve_archive_dir`, `def _archive_db_file` (checked in Step 3) | `tests/db/test_db_maintenance.py`, `tests/db/test_recovery_drill.py` | Verified |
| `scripts/db/artifact_retention.py` | Modify: import and call `handle_maintenance_error` and `resolve_archive_dir`. | Imports the private names. | REQ-001 / AC-1 | Imports from `db.maintenance` and `db.rotation` (checked in Step 3) | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/db/recovery_drill.py` | Modify: import and call `archive_db_file` and `resolve_archive_dir`, and update the module docstring. | Imports the private names. | REQ-001, REQ-003 / AC-1 | `from db.rotation import _archive_db_file, _resolve_archive_dir`; docstring `rotation._archive_db_file` (checked in Step 3) | `tests/db/test_recovery_drill.py` | Verified |
| `deploy/init_db.sh` | Modify: import and call `resolve_archive_dir` in the archive-dir heredoc. | Deploy script imports a private name. | REQ-001 / AC-1, AC-3 | `from db.rotation import _resolve_archive_dir` in the `ARCHIVE_DIR` heredoc (checked in Step 3) | N/A: shell heredoc; AC-1 and `bash -n` | Verified |
| `tests/db/test_db_maintenance.py` | Modify: update imports, calls, the `db.artifact_retention._resolve_archive_dir` patch string and docstrings. | Uses the old names. | REQ-002 / AC-1, AC-2 | Imports of `_handle_maintenance_error` and `_archive_db_file`, `monkeypatch.setattr` string (checked in Step 3) | itself | Verified |
| `tests/db/test_recovery_drill.py` | Modify: update the `_archive_db_file` import and the `db.recovery_drill._archive_db_file` patch string. | Uses the old name. | REQ-002 / AC-1, AC-2 | `from db.rotation import _archive_db_file as real_archiver` and the patch string (checked in Step 3) | itself | Verified |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify: replace `rotation._resolve_archive_dir()` with the new name. | It names an old name; the Issue lists only `db_07`. | REQ-003 / AC-1 | Section 7 paragraph naming `rotation._resolve_archive_dir()` (checked in Step 2) | N/A: documentation | Verified |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify: replace `_archive_db_file()` with `archive_db_file()`. | It names an old name. | REQ-003 / AC-1 | `rotate_all_dbs()` archives each database through `_archive_db_file()` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/retention.py` | Created by the dbref003 Plan; already exports `retention_guard`. | REQ-001 |
| `scripts/db/__init__.py` | Confirms none of the renamed helpers is re-exported. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-003`): `rg -nw '_handle_maintenance_error|_resolve_archive_dir|_archive_db_file|_retention_guard' scripts deploy tests docs` returns nothing.
- `AC-2` (REQ-002): `uv run pytest tests/db` passes.
- `AC-3` (REQ-001): `bash -n deploy/init_db.sh` passes, and `PYTHONPATH=scripts uv run python -c 'from db.rotation import resolve_archive_dir, archive_db_file'` succeeds.

## Tests
- `REQ-001`, `REQ-002`: existing rotation, retention and drill tests with renamed imports and patch strings; no new test.

## Documentation Impact
`db_06` section 7 and `db_07` (the archived-files bullet) get the new names (REQ-003). Selected through `docs/00_index.md` DB references; only the name changes.

## Assumptions
- The public names are the old names without the leading underscore; none of them exists yet (`rg -nw` returns nothing).
- Correction to the Issue: `db_06` also names `_resolve_archive_dir`, so it is a target; the Issue's acceptance criterion requires it.
- Overlap judgment: the dbref001-003 Plans also target `maintenance.py`, `artifact_retention.py` and `test_db_maintenance.py`; sequencing dependency through the `Depends on` chain, the rename does not contradict them.
- Overlap judgment: the dbref011 Plan also targets `db_06`; compatible, it corrects the workflow recreate command and this Plan renames one function mention in section 7.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/maintenance.py` | Modify | Low | 4 | High (96% single author) | not applicable (rsynced) |
| `scripts/db/rotation.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/artifact_retention.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/recovery_drill.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `deploy/init_db.sh` | Modify | Medium | 5 | High (100% single author) | not applicable (not rsynced) |
| `tests/db/test_db_maintenance.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_recovery_drill.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |

## Design
Path B. Consumers (`rg`, checked in Step 3) of `_handle_maintenance_error`, `_resolve_archive_dir`, `_archive_db_file`: every hit in `scripts/`, `deploy/`, `tests/` and `docs/` is a target row. `tools/` has none. Rename in place rather than a new module: each helper already sits with its owner.

- Architecture: no new import edge, so no cycle and no import-contract change.
- Compatibility: `deploy/init_db.sh` and `scripts/` ship together through the repository; the script falls back to a default archive dir when the heredoc fails, so a partial deploy would be silent. Deploy both from one commit.
- Operational: no schema, process or lock change. History: see `Affected areas`.

## Implementation steps
1. **Phase 1: Rename in code**
   - [ ] Rename in `scripts/db/maintenance.py` and `scripts/db/rotation.py` (REQ-001, REQ-003).
   - [ ] Update `scripts/db/artifact_retention.py`, `scripts/db/recovery_drill.py` and `deploy/init_db.sh` (REQ-001, REQ-003).
2. **Phase 2: Update tests**
   - [ ] Update `tests/db/test_db_maintenance.py` and `tests/db/test_recovery_drill.py` (REQ-002).
3. **Phase 3: Update documentation**
   - [ ] Update `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` (REQ-003).
4. **Phase 4: Verification**
   - [ ] Run the Validation plan for `scripts/db/rotation.py` and `deploy/init_db.sh` (REQ-001, REQ-002).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `deploy/init_db.sh` after commit and push; deploying is the user's decision.

### Release units
**Unit**: rename | **Phases**: 1, 2 | **Reason**: tests import the old names until they are updated

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Repository | Static | `rg -nw '_handle_maintenance_error\|_resolve_archive_dir\|_archive_db_file\|_retention_guard' scripts deploy tests docs` | No match | Matches (the names to rename) |
| `tests/db` | Unit | `uv run pytest tests/db -q` | Pass | 769 passed (`tests/db` with the two capacity test modules) |
| `deploy/init_db.sh` | Static | `bash -n deploy/init_db.sh` | Exit 0 | Exit 0 |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A patch string left on an old name makes a test pass without patching. → **Mitigation**: `monkeypatch.setattr` and `patch` fail on a missing attribute; AC-1 also searches.
- **Risk**: The `init_db.sh` heredoc failure is hidden by `2>/dev/null` and the fallback path. → **Mitigation**: AC-1 and AC-3 check the import directly.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename helpers and update users | Completed | — | 20261223-165036 |  |
| 2 | Update test imports and patches | Completed | — | 20261223-165036 |  |
| 3 | Rename in db_06 and db_07 | Completed | — | 20261223-165036 |  |
| 4 | Run the checks | Completed | — | 20261223-165036 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-163325_01_scripts_db_maintenance.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-163325_02_scripts_db_rotation.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-163325_03_scripts_db_artifact_retention.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-163325_04_scripts_db_recovery_drill.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-163325_05_deploy_init_db.sh.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-163325_06_tests_db_test_db_maintenance.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163325_07_tests_db_test_recovery_drill.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163325_08_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-163325_09_docs_41_db_db_07_api_and_operations-recovery-and-reference.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004403_dbref004_private-helper-cross-imports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-022631
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/db/maintenance.py`, `scripts/db/rotation.py`, `scripts/db/artifact_retention.py`, `scripts/db/recovery_drill.py`, `deploy/init_db.sh`, `tests/db/test_db_maintenance.py`, `tests/db/test_recovery_drill.py`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/db/maintenance.py` | 1 | AC-1 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-003 | Issue Documentation Impact, corrected | `scripts/db/maintenance.py` | 1 | AC-1 | `tests/db/test_db_maintenance.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes | `scripts/db/rotation.py` | 1, 4 | AC-1 | `tests/db/test_db_maintenance.py`, `tests/db/test_recovery_drill.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes | `scripts/db/artifact_retention.py` | 1 | AC-1 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes | `scripts/db/recovery_drill.py` | 1 | AC-1 | `tests/db/test_recovery_drill.py` | Confirmed by repository evidence |
| REQ-003 | Issue Documentation Impact, corrected | `scripts/db/recovery_drill.py` | 1 | AC-1 | `tests/db/test_recovery_drill.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes | `deploy/init_db.sh` | 1, 4 | AC-1, AC-3 | AC-1, AC-3 | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes | `tests/db/test_db_maintenance.py` | 2 | AC-1, AC-2 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes | `tests/db/test_recovery_drill.py` | 2 | AC-1, AC-2 | `tests/db/test_recovery_drill.py` | Confirmed by repository evidence |
| REQ-003 | Issue Documentation Impact, corrected | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 3 | AC-1 | AC-1 | Derived from confirmed evidence |
| REQ-003 | Issue Documentation Impact, corrected | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 3 | AC-1 | AC-1 | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-163325 -->
