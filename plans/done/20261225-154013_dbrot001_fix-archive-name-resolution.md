## Goal
- Make `db.config.resolve_unique_path` reserve every file candidate it returns atomically, so two concurrent rotation, recovery, or drill runs resolving the same timestamped name can never be given the same path and silently overwrite each other's recovery-point files.

## Priority
Medium

## Scope
- **In-Scope**: exclusive-create reservation inside `resolve_unique_path`; a keyword-only `is_dir` parameter for the directory candidate that keeps check-only resolution; docstring guarantee updates in `scripts/db/config.py` and `scripts/db/recovery_restore.py`; updated and new pins in `tests/db/test_db_maintenance.py`; patched-stub updates in `tests/db/test_db_recovery.py`.
- **Out-of-Scope**: changing archive or artifact name formats or retention rules; maintenance scheduling or service wiring (owned by the agentdb001 plan); bandit `# nosec` comment noise cleanup and suppression-allowlist work (taudit005 plan); `scripts/eventbus` and `scripts/audit_store` stores, which do not use `resolve_unique_path`.
- **Dependencies**: N/A: none. Related to the agentdb001 plan (it makes concurrent maintenance runs plausible; it lists `scripts/db/recovery_restore.py` and `scripts/db/rotation.py` only as reference files, so no target overlap) and to the taudit002 plan (compatible overlap on `tests/db/test_db_recovery.py`, different defs).

## Background
- Filed from the `python-code-review` review of `scripts/db` (finding F-001, Medium) run at
  commit `0c97a41d8`.
- `resolve_unique_path` was introduced to make second-granularity generated names collision
  safe; its docstring states the search is capped and directory creation stays with the
  caller. Its callers are `db.rotation.archive_db_file`, `db.recovery_restore.build_restore_paths`
  and the quarantine staging in `db.recovery_restore`, and `db.recovery_drill` (isolated copy
  file and JSON audit artifact path).
- `db.recovery_restore` states that same-second second recoveries cannot overwrite each other
  through `resolve_unique_path`; that guarantee holds only when one process does the resolving.
- The open agentdb001 plan wires a maintenance service that can run maintenance work while
  operator CLI entry points also exist, which is what makes concurrent same-second runs
  plausible rather than hypothetical.

## Problem
`resolve_unique_path` tests candidate paths with `Path.exists()` and returns the first free
one; the file is created only after it returns. `archive_db_file` then opens the chosen name
with `sqlite3.connect` and runs the online backup API into it, which replaces the content of
an already-existing destination file (measured on this host: a backup over a valid sqlite
archive replaced its content). Between the existence test and the creation, another
process resolving the same timestamped base name sees the same candidate as free. The result
is one archive silently replaced by another, or two runs racing on the same staged restore
path — precisely the recovery-point corruption the collision counter was added to prevent.

## Reason for Change
Recovery-point archives are the fail-closed recovery input for the rag, session, and
workflow domains (ADR-020 policy). A silent overwrite of one verified archive by a concurrent
run destroys the only recovery point for that second. The review found no mechanism in code
or documented operations today that forbids two same-second runs against the same archive
directory.

## Implementation Intent
- Reserve the chosen candidate inside the single allocation function (`resolve_unique_path`)
  with an exclusive create before returning it; treat the "already exists" signal as
  "occupied, continue the counter loop".
- Keep the directory candidate (the sidecar quarantine directory) check-only under an
  explicit `is_dir=True` keyword, because its documented lazy-creation contract forbids
  eager directory creation and mkdir cannot overwrite an artifact.
- Update the two docstrings that currently state allocation guarantees the code does not
  implement, and pin the new behavior with tests that fail against the current
  implementation.

## Requirements
- `REQ-001`: `resolve_unique_path` SHALL reserve every file candidate it returns as a 0-byte exclusively created file inside the same call; the counter-suffix scheme, the 10000-candidate cap, and its `RuntimeError` stay unchanged.
- `REQ-002`: The one directory candidate (sidecar quarantine directory) SHALL resolve check-only under an explicit keyword-only `is_dir=True` at `build_restore_paths`; lazy directory creation and all generated name formats stay unchanged.
- `REQ-003`: The docstrings in `scripts/db/config.py` and `scripts/db/recovery_restore.py` SHALL state exactly which allocation guarantee the code implements (cross-process file reservation; documented directory carve-out).
- `REQ-004`: `tests/db` SHALL pin the reservation semantics and demonstrate that two concurrent resolutions of the same timestamped base name never return the same path.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/config.py` | Modify: `resolve_unique_path` reserves each returned file candidate via exclusive create (`os.open` `O_CREAT \| O_EXCL`), continuing the counter loop on `FileExistsError`, keeping `Path.exists()` as a fast-skip pre-check so the cap stays reachable when creation would otherwise succeed; add a keyword-only `is_dir` parameter whose `True` keeps check-only resolution; reword its docstring. | Its exists-then-return allocation lets two processes claim the same name; the fix belongs at the single allocation site all seven call sites share. | `REQ-001`, `REQ-003`; AC-1, AC-3, AC-4 | `scripts/db/config.py:221-253` `resolve_unique_path` (lines updated after implementation); `scripts/db/rotation.py:54-59` `archive_db_file` `sqlite3.connect(str(dest))` + `src.backup(dst)` replaces existing destination content (host sqlite run confirmed backup over a reserved 0-byte file succeeds); the cap pin `tests/db/test_db_maintenance.py:1771-1774` `test_cap_raises_runtime_error` simulates contention by patching `db.config.Path.exists`, which is why the fast-skip pre-check must stay (checked in Step 2, Step 3; re-verified in Step 3a) | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/db/recovery_restore.py` | Modify: pass `is_dir=True` at the sidecar quarantine directory candidate in `build_restore_paths`; update the `build_restore_paths` docstring guarantee sentence to match the reservation behavior; drop a failed sidecar copy's own fresh reservation in `_quarantine_sidecar_files` so the documented rollback can empty the directory (discovered in code-implementation Step 4). | The directory candidate must stay check-only under the new default; the docstring claims a cross-process guarantee the current code does not implement; the reservation made every copy failure strand an unrecorded stub. | `REQ-002`, `REQ-003`; AC-2, AC-4 | `scripts/db/recovery_restore.py:25-49` `build_restore_paths` (third candidate is a directory), `:94-97` `_quarantine_sidecar_files` lazy `mkdir` before resolving sidecar copies, `build_restore_paths` docstring `:31-36` (updated); rollback pin `tests/db/test_db_recovery.py:884` `test_quarantine_sidecar_files_self_rolls_back_mid_failure` (checked in Step 3; re-verified in Step 3a and code-implementation Step 4) | `tests/db/test_db_recovery.py` | Verified |
| `tests/db/test_db_maintenance.py` | Modify: update the `TestResolveUniquePath` pins for the reserved-file return and the `is_dir` keyword; add reservation, concurrent-resolution, occupied-directory, and cap tests. | Current pins assert the check-only contract (`test_directory_path_handled_the_same` asserts `not resolved.exists()`); each branch the design adds needs a test that fails before the fix. | `REQ-004`; AC-1, AC-3 | `tests/db/test_db_maintenance.py` `TestResolveUniquePath` defs `test_free_path_returned_unchanged`, `test_collision_gets_counter_suffix`, `test_directory_path_handled_the_same` (checked in Step 3) | itself | Verified |
| `tests/db/test_db_recovery.py` | Modify: extend the seven `resolve_unique_path` patch stubs to accept the new keyword-only argument. | The stubs `side_effect=lambda p: p` would raise `TypeError` once `build_restore_paths` passes `is_dir=True`. | `REQ-002`; AC-2 | `tests/db/test_db_recovery.py:92`, `:378`, `:460`, `:504`, `:548`, `:592`, `:637` stubs `side_effect=lambda p, *, is_dir=False: p` after the extension (lines updated after implementation; checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/rotation.py` | `archive_db_file` resolves a file candidate and `mkdir`s `dest_dir` before resolving, so the reserved empty file needs no call-site edit; its `backup` compatibility was measured on host. | `REQ-001` |
| `scripts/db/recovery_drill.py` | `:265-270` isolated copy (`shutil.copy2` onto the reserved file) and `:311-316` JSON artifact (`write_bytes` onto the reserved file) stay compatible with reserved empty files. | `REQ-001` |
| `scripts/db/recovery.py` | Consumer of `build_restore_paths`; its creation steps (`os.replace` / `shutil.move` onto the staged names at `:261-274`, SQLite connect onto the reserved temp file) replace only the caller's own reservations. | `REQ-001` |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Documents the archive name format, quarantine directory semantics, and retention classes this Plan must preserve unchanged. | `REQ-002` |
| `tests/db/test_recovery_drill.py` | Drill artifact and isolated-copy naming pins that must keep passing. | `REQ-001` |
| `tests/db/test_db_public_api.py` | Public-surface pin; `resolve_unique_path` is not pinned there (checked in Step 3), so the package surface does not change. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `resolve_unique_path` on a free file candidate returns a path that exists as a 0-byte reserved file, and two threaded resolutions of the same timestamped base name return distinct paths; the new concurrency test fails against the pre-fix implementation.
- `AC-2` (`REQ-002`): The sidecar quarantine directory candidate still resolves check-only; a sidecar-free restore still leaves no empty quarantine directory; all seven patched stubs accept the keyword.
- `AC-3` (`REQ-004`): Counter-suffix skipping and the cap `RuntimeError` keep passing unchanged pins.
- `AC-4` (`REQ-003`): The updated docstrings match the implemented behavior, and `uv run pytest tests/db -q`, `uv run ruff check scripts/db`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run lint-imports`, `uv run python tools/check_db_separation.py`, and the filtered full suite (no new failure against `tools/known_test_failures_baseline.txt`) all pass; diff-cover reaches `rules/toolchain.md` section 7's 90% threshold on the diff.

## Tests
- (`REQ-001`) Reservation test: a free candidate is returned and already exists as an empty file after the call.
- (`REQ-001`, `REQ-004`) Concurrency test: two threads resolving the same base name in the same second receive distinct paths; this detector must fail against the current code before the fix lands.
- (`REQ-002`) `is_dir=True` tests: an occupied directory candidate continues the counter loop, the returned directory is not created, and a file candidate name occupied by a directory is skipped with the counter suffix.
- (`REQ-004`) Existing pins keep passing: free-name ordering, counter suffix scheme, cap `RuntimeError`, and all recovery and drill flow pins.

## Documentation Impact
N/A: no `docs/*.md` update. The archive name format and quarantine retention classes on the db operations page stay unchanged; the allocation guarantee lives in the module docstrings changed by target rows 1-2 (`REQ-003`).

## Assumptions
- The Issue's open design choice is decided toward code-enforced atomic reservation rather than a documented single-writer guarantee, per the owner instruction to proceed with the recommended option; the two live production database files on this host are held by running processes (`fuser` observation), and the db layer has no lock today.
- The taudit002 overlap on `tests/db/test_db_recovery.py` is compatible: that plan edits only the `test_classify_error_health_invariant` body, this Plan only the seven `resolve_unique_path` patch stubs.
- The production venv runs the same Python 3.14 stdlib `sqlite3` under which the reserved-empty-file backup compatibility was measured on this host.
- `resolve_unique_path` is internal to `scripts/db`: no call sites exist outside it (checked in Step 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether production operations currently run rotation, recovery, or drill concurrently against the same archive directory. | No operator runbook or schedule evidence; `/opt/llm/db/archive` does not exist on this host yet, so no archive-side contention has been observable here. | Operator confirmation at deploy time; the adopted code-level reservation is protective regardless of the answer. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/config.py` | Modify | Medium: imported by 20 `scripts/` modules and all seven `resolve_unique_path` call sites; the changed symbol itself has 4 in-package consumers. | 7 | High (97% single author) | not applicable (rsynced) |
| `scripts/db/recovery_restore.py` | Modify | Low: one call gains a keyword; behavior of the directory path is unchanged. | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_maintenance.py` | Modify | Low: test-only. | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_recovery.py` | Modify | Low: test-only, seven stub signatures. | 8 | High (100% single author) | not applicable (rsynced) |

## Design
Path B analysis (architecture, dependency graphing, historical, operational) was run per `workflow-path-b.md`; `grimp`/`pyan3`/`networkx`/`pydeps`/`universal-ctags` are not installed on this host, so the import-graph and call-graph work used the installed substitutes (`lint-imports`, `tools/scan_change_consumers.py`, direct `rg` import scans) per `rules/skill-runtime.md` Tool availability guard. `pip-audit` was not run: this Plan adds no dependency (checked in Step 5).

Allocation call-site map (checked in Step 3): seven call sites, six file candidates (`archive_db_file` dest; `build_restore_paths` corrupt archive, temp restore, sidecar quarantine copy; `recovery_drill` isolated copy and JSON artifact) and one directory candidate (sidecar quarantine directory). All creation steps are compatible with a reserved 0-byte file: `sqlite3.backup` (measured on host), `shutil.copy2`, `os.replace`/`shutil.move`, `Path.write_bytes`. Parent directories are `mkdir`-ed before resolution at every file call site, so reservation never sees a missing parent.

Consumer scan classification (`tools/scan_change_consumers.py --seed resolve_unique_path`, checked in Step 3): candidates outside `tests/db` are tests that merely executed `scripts/db/config.py` (testmon noise); they do not import the symbol (`rg` for `from db.config import` shows no importers of it outside `scripts/db`) — `not affected: no symbol import`. `tests/db/test_db_public_api.py` — `not affected: symbol not pinned`. `scripts/db/rotation.py`, `scripts/db/recovery_drill.py`, `scripts/db/recovery.py` — recorded as Reference Files rows above, no edit. Predictable fallout check (checked in Step 3): module-size gate unaffected (change is a few lines under the 32768 B bound; `tools/check_module_size.py` green at plan time), no pinned counts, no tool inventory, no generated blocks.

Design decisions (narrow `python-design` Step 4 entries):
- Decision D1 (adopted): reserve the candidate inside `resolve_unique_path` itself (exclusive create; `FileExistsError` continues the counter loop). Alternatives: (a) a separate `reserve_unique_path` function — rejected, it keeps the check-then-use API reachable from call sites and doubles the allocation surface; (b) per-caller exclusive creation — rejected, it replicates the counter-suffix scheme and the 10000-cap `RuntimeError` semantics across four modules; (c) a documented operational single-writer guarantee — rejected, no single-writer mechanism exists today in the db layer or the operations docs, the eventbus domain already serializes its own retention through a db lock (precedent that DB-file concurrency is treated as real), and the live production database files are process-held. Compatibility impact: none for the six file call sites (keyword default keeps their source unchanged); seven test stubs need the keyword.
- Decision D2 (adopted): the directory candidate stays check-only behind `is_dir=True`. Exclusive `mkdir` reservation was rejected: `_quarantine_sidecar_files` documents that the directory is created only when a sidecar actually quarantines, so eager reservation would leave an empty quarantine directory after every sidecar-free restore and feed empty directories into the quarantine retention class documented on the db operations page; `mkdir` can never overwrite an existing artifact, so the directory candidate has no overwrite race to close. The residual directory-sharing exposure (two same-second recoveries sharing one quarantine directory while each file inside stays exclusively reserved) is recorded as a bounded forensic-mixing risk, not a corruption path.
- Persisted schema check: `N/A` — no DDL, schema version, or migration is touched.

## Implementation steps
1. **Phase 1: Allocation reservation**
   - [ ] Implement exclusive-create reservation and the keyword-only `is_dir` parameter in `resolve_unique_path`, continuing the counter loop on `FileExistsError`, and rewrite its docstring to state the reservation contract (REQ-001, REQ-003; `scripts/db/config.py`)
2. **Phase 2: Call-site and guarantee alignment**
   - [ ] Set `is_dir=True` at the sidecar quarantine directory candidate in `build_restore_paths` and update the module docstring guarantee sentence (REQ-002, REQ-003; `scripts/db/recovery_restore.py`)
3. **Phase 3: Regression and reservation tests**
   - [ ] Update the `TestResolveUniquePath` pins for the reserved-file return and the `is_dir` keyword (REQ-004; `tests/db/test_db_maintenance.py`)
   - [ ] Add reservation, concurrent same-second resolution (must fail pre-fix), occupied-directory skipping, and unchanged cap tests (REQ-004; `tests/db/test_db_maintenance.py`)
4. **Phase 4: Patched stub alignment**
   - [ ] Change the seven `db.recovery_restore.resolve_unique_path` patch stubs to accept the keyword-only argument (REQ-002; `tests/db/test_db_recovery.py`)
5. **Phase 5: Verification & deployment hand-off**
   - [ ] Run the full Validation plan table, including `uv run pytest tests/db -q`, `uv run python tools/check_db_separation.py`, `uv run lint-imports`, and the filtered full suite, and record results (REQ-001 to REQ-004; `scripts/db/config.py`, `scripts/db/recovery_restore.py`, `tests/db/test_db_maintenance.py`, `tests/db/test_db_recovery.py`)
   - [ ] Deploy: hand off to `skills/deploy/SKILL.md` once the change is committed and pushed; deploying is the user's decision (REQ-001; `scripts/db/config.py`)

### Release units
**Unit**: allocation-reservation-change | **Phases**: 1, 2, 3, 4 | **Reason**: Phase 1's new default reserves directory candidates as files and breaks the `TestResolveUniquePath` and recovery-stub pins until Phases 2-4 land; no intermediate phase passes `tests/db` alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/config.py` | Unit (new reservation and concurrency pins) | `uv run pytest tests/db/test_db_maintenance.py -q` | Updated pins and new tests pass; the concurrency test fails against the pre-fix code | `tests/db` ran `760 passed` at `0c97a41d8` in this cycle |
| `scripts/db/recovery_restore.py`, `tests/db/test_db_recovery.py` | Unit (recovery and drill flow pins) | `uv run pytest tests/db/test_db_recovery.py tests/db/test_recovery_drill.py -q` | All recovery and drill pins pass with the keyword | Passing as part of the 760-passed `tests/db` run |
| Connection ownership | Static gate | `uv run python tools/check_db_separation.py` | No violations; no new `sqlite3.connect` site | `No violations found` at plan time |
| Import contracts | Static gate | `uv run lint-imports` | 10 contracts kept | 10 kept at plan time |
| Style and typing | Static gates | `uv run ruff check scripts/db`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | Clean | Clean at plan time (687 source files) |
| Module size | Static gate | `uv run python tools/check_module_size.py` | ALL OK | ALL OK at plan time |
| Diff coverage and full suite | CI gate | `rules/toolchain.md` section 7 commands with `--fail-under=90`; filtered full run `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"` | diff-cover ≥ 90% on the implementation diff; no new failure against `tools/known_test_failures_baseline.txt` | `20601 passed` filtered full run at plan time; diff-cover reported `No lines with coverage information in this diff` (no code diff yet) |

## Risks
- **Risk**: A reserved 0-byte file stays behind when a later creation step (for example a failed backup) raises, occupying the candidate name. → **Mitigation**: partial archives are already the documented left-in-place forensic behavior, and the db operations page's stale `_restored`/`.tmp_` crashed-run backstop sweeps keep working files bounded; reservation changes no retention rule. In the quarantine rollback path, where the documented contract is self-rollback (records moved back, emptied directory removed), a failed copy now drops its own fresh reservation instead of stranding an unrecorded stub (code-implementation Step 4 finding, recorded in procedure 02's Blocker Log).
- **Risk**: Ad-hoc test stubs beyond the seven found could raise `TypeError` on the new keyword. → **Mitigation**: the filtered full suite in the Validation plan surfaces any such site before merge.
- **Risk**: taudit002 edits the same `tests/db/test_db_recovery.py` file concurrently. → **Mitigation**: the touched defs are disjoint; whichever lands first, the other re-runs `tests/db` on top of it (recorded in Assumptions).
- **Risk**: A future directory call site forgets `is_dir=True` and creates an unintended empty file. → **Mitigation**: the docstring states the contract explicitly, and the added `is_dir` pins in `tests/db/test_db_maintenance.py` pin both modes.
- **Risk**: Two same-second recoveries can still share one quarantine directory (directory stays check-only by Decision D2). → **Mitigation**: every file inside is exclusively reserved, records are per-recovery, and the sharing is forensic-mixing only, not overwrite; UNK-01 tracks the operational answer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Allocation reservation in `resolve_unique_path` (`scripts/db/config.py`) | Completed | — | 20261225-162823 |  |
| 2 | Call-site and guarantee alignment (`scripts/db/recovery_restore.py`) | Completed | — | 20261225-162823 |  |
| 3 | Regression and reservation tests (`tests/db/test_db_maintenance.py`) | Completed | — | 20261225-162823 |  |
| 4 | Patched stub alignment (`tests/db/test_db_recovery.py`) | Completed | — | 20261225-162823 |  |
| 5 | Verification and deployment hand-off (all target files) | Completed | 20261225-164500 | 20261225-164500 | Verification complete: tests/db 763 passed; filtered full suite + diff-cover (>=90) Pass; run_validation_gates chain green; pre-fix concurrency test failed deterministically as required. Production deploy hand-off remains an owner decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-160648_01_scripts_db_config.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261225-160648_02_scripts_db_recovery_restore.py.md | 2,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-151020_dbrot001_fix-archive-name-resolution.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-154013
- **Evidence revision**: 0c97a41d89eaa9f6f6215770c3feed04f80cb5ae
- **Related target files**: `scripts/db/config.py`, `scripts/db/recovery_restore.py`, `tests/db/test_db_maintenance.py`, `tests/db/test_db_recovery.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem; host sqlite backup measurement (Step 2) | `scripts/db/config.py` | 1, 5 | AC-1, AC-4 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (docstring updates) | `scripts/db/config.py` | 1, 5 | AC-1, AC-4 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Constraints; `build_restore_paths` directory candidate (Step 3) | `scripts/db/recovery_restore.py` | 2, 5 | AC-2, AC-4 | `tests/db/test_db_recovery.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (docstring updates) | `scripts/db/recovery_restore.py` | 2, 5 | AC-2, AC-4 | `tests/db/test_db_recovery.py` | Explicit in issue |
| REQ-004 | Testing Expectations | `tests/db/test_db_maintenance.py` | 3, 5 | AC-1, AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Seven patched stubs in `tests/db/test_db_recovery.py` (Step 3) | `tests/db/test_db_recovery.py` | 4, 5 | AC-2 | `tests/db/test_db_recovery.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-160648 -->
