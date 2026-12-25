## Goal
- Align `scripts/db/recovery_restore.py` with the new reservation default: pass `is_dir=True` at the sidecar quarantine directory candidate and state the implemented guarantee in the module docstring (REQ-002: directory candidate stays check-only; REQ-003: docstring matches behavior).

## Scope
**Release unit**: allocation-reservation-change

## Assumptions
- Procedure 01 (same Plan, earlier seq) lands first: its new file-mode default would reserve the quarantine directory candidate as an empty file without the `is_dir=True` keyword here.
- The taudit002 plan overlap on the companion file is compatible (different defs; Plan Assumptions): re-run `tests/db` on top of whichever lands first.

## Design decisions
- `is_dir=True` is passed at exactly one call site (`build_restore_paths` third candidate, `scripts/db/recovery_restore.py:25-44`); the other two candidates keep the file default (Plan Decision D2: eager directory reservation would leave empty quarantine directories after sidecar-free restores).
- The docstring sentence "Directory creation stays with the caller" is qualified to the directory case, since file candidates are now pre-reserved by `resolve_unique_path`.

## Alternatives considered
- N/A: the alternatives are the Plan-level Decision D1/D2 rejections recorded in the Plan Design section.

## Implementation
### Target file
`scripts/db/recovery_restore.py`

### Procedure
1. In `build_restore_paths`, change the third call to `resolve_unique_path(db_path.parent / f"{db_path.stem}_sidecar_quarantine_{ts}", is_dir=True)` (implemented at `scripts/db/recovery_restore.py:47`).
2. Update the docstring guarantee sentence (`scripts/db/recovery_restore.py:31-36`): file candidates are returned pre-reserved by `resolve_unique_path`; the quarantine directory candidate stays check-only and its creation stays with `_quarantine_sidecar_files` (`:94` lazy `mkdir`).

### Method
- N/A: nothing beyond the keyword argument and docstring wording that a reader cannot infer from the Plan REQ-002/REQ-003 text.

### Details
- `_quarantine_sidecar_files` correction found during execution (code-implementation Step 4): the resolver now reserves the sidecar copy candidate before `shutil.copy2`, and a copy that fails left the unrecorded 0-byte reservation in the quarantine directory, breaking the rollback pin `test_quarantine_sidecar_files_self_rolls_back_mid_failure` (`tests/db/test_db_recovery.py:884`) because `rmdir` saw a non-empty directory. The procedure was corrected and implemented accordingly: a failed copy drops its own fresh reservation (`quarantine_path.unlink(missing_ok=True)` before re-raising, `scripts/db/recovery_restore.py:99-106`), matching the documented self-rollback contract; the lazy `mkdir` behavior itself was unchanged.

### Companion test files
- `tests/db/test_db_recovery.py`
  - Procedure: all seven patch stubs now carry the keyword (`tests/db/test_db_recovery.py:92`, `:378`, `:460`, `:504`, `:548`, `:592`, `:637` `side_effect=lambda p, *, is_dir=False: p`); without the keyword they raise `TypeError` once `build_restore_paths` passes `is_dir=True`.
  - Validation: `uv run pytest tests/db/test_db_recovery.py tests/db/test_recovery_drill.py -q` passes.

## Compatibility considerations
- No behavior change for the directory path (check-only both before and after); no other module imports change (`from db.config import format_timestamp, resolve_unique_path` stays).

## Security considerations
- N/A: no new trust boundary or path handling in this file.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/db/test_db_recovery.py tests/db/test_recovery_drill.py -q` — all recovery and drill pins pass with the keyword (AC-2).
- `uv run pytest tests/db -q` and the Plan Phase 5 gates: `uv run python tools/check_db_separation.py`, `uv run lint-imports`, `uv run ruff check scripts/db`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run python tools/check_module_size.py`, and the filtered full suite (no new failure against `tools/known_test_failures_baseline.txt`); diff-cover ≥ 90% on the implementation diff per `rules/toolchain.md` section 7.

## Completion criteria
- A sidecar-free restore still leaves no empty quarantine directory (AC-2), every quarantine-directory resolution is keyword-qualified, and the seven stubs accept the keyword (AC-4); the module docstring states the reservation carve-out exactly.

## Out of Scope
- `resolve_unique_path` itself and its pins (procedure 01), `scripts/db/recovery.py` creation steps (Reference only — they replace their own reservations unchanged), and any `docs/*.md` update (Plan Documentation Impact: N/A).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-164000 | 20261225-164000 | Modified scripts/db/recovery_restore.py: is_dir=True at quarantine candidate, docstring updates, failed-copy reservation drop in _quarantine_sidecar_files |
| 2 | Add or update tests per Validation plan | Completed | 20261225-164000 | 20261225-164000 | Updated seven patch stubs in tests/db/test_db_recovery.py; rollback pin found and fixed (Blocker Log) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-162812 | 20261225-162812 | tests/db 763 passed; static gates green; end-of-unit full suite + diff-cover pending (release unit) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-164000 | 20261225-164000 | N/A: docs out of scope (Plan Documentation Impact N/A); docs/00_index.md DB-layer task-scope row checked, documented contracts unchanged |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | `test_quarantine_sidecar_files_self_rolls_back_mid_failure` failed: unrecorded 0-byte reservation left by a failed `shutil.copy2` blocked the rollback `rmdir` | Yes — procedure corrected; failed copy now drops its own reservation before re-raising | 20261225 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261225-151020_dbrot001_fix-archive-name-resolution.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-154013_dbrot001_fix-archive-name-resolution.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-160648
- **Related target files**: `scripts/db/recovery_restore.py`, `tests/db/test_db_recovery.py`
