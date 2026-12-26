## Goal
- Make the 15 named top-level files of `tests/agent` (group 3 of 4 in the tmagent split; `tests/agent/test_repl.py`, `tests/agent/test_repl_shutdown_machine.py`, `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/test_repository_gateway.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_signal_handler.py`, `tests/agent/test_repl_input_controller.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_shutdown_budget.py`, `tests/agent/test_session_store_repo.py`, `tests/agent/test_session_memory_boundary.py`, `tests/agent/test_session_title_preservation.py`, `tests/agent/test_removed_config_keys_rejected.py`, `tests/agent/test_security_audit_config_isolation.py`) mypy-clean with type-only edits and add them to the mypy gate as one entry per file, so CI sees new type errors in these test files.

## Priority
Low

## Scope
- **In-Scope**: type-only fixes in the 15 named files; adding the 15 file paths, one entry per file, to the mypy command in the four gate places and updating the scope quotes in `rules/coding.md` and `skills/python-lint-typecheck/workflow.md`; updating the backlog paragraph and command lines in `rules/toolchain.md` section 2; verification runs (targeted mypy, targeted pytest, gates, one full-suite run).
- **Out-of-Scope**: the `tests/agent` files covered by the other tmagent slices (tmagent001 to tmagent003 and tmagent005); `scripts/` production typing (a needed production typing change is reported, not made); mypy options other than `files`; the `pyright` run; the pre-commit hook entry (it runs the bare command reading `files` from `pyproject.toml` and is not to change until `NC-022` is decided).
- **Dependencies**: N/A: none at plan time; implementation sequencing against the sibling backlog slices (they edit the same gate lines, and this Issue instructs one-at-a-time implementation) is recorded in `Assumptions`.

## Background
Source issue: `issues/20261225-203647_tmagent004_clear-mypy-errors-in.md` (tmagent004). Source Plan: `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md`, whose `REQ-002` decision (seven naming places, per-directory gate steps) this slice executes. The gate already names individual test files, so naming these 15 files individually (as the Issue requires) follows existing precedent.

Verification update (re-verified in this cycle's Step 2 and the shared backlog re-measurement):

- The slice drifted down by two: `uv run mypy --no-namespace-packages` over the 15 named files now reports 198 errors in 15 files (checked 15 source files); the Issue said 200 (measured 2026-12-25 at plan time). Codes: `attr-defined` 46, `union-attr` 44, `method-assign` 38, `arg-type` 30, `no-any-return` 11, `syntax` 6, `assignment` 6, `unused-ignore` 6, `operator` 4, `misc` 3, `func-returns-value` 3, `return-value` 1. Suppression debt: 6 `unused-ignore` (all in `tests/agent/test_repl.py`) plus 6 malformed `type: ignore` comments (checked in Step 2). The two REPL files carry 128 of the 198 errors and are stub-driven — `tests/agent/test_repl.py` (94) reassigns REPL methods on hand-built objects, `tests/agent/test_repl_shutdown_machine.py` (34) accesses attributes through union-typed shutdown states. The Issue names 6 of the 15 files; the full breakdown is in the Implementation Target Files table.
- No package or conftest work is needed for this slice: none of the 15 files is an `__init__.py` or `conftest.py` — `tests/agent` has no conftest of its own (checked in Step 2). The simulated gate run with all frozen slices' paths plus these 15 files (with the `tests/mcp_servers/__init__.py` marker the last mcp slice adds present during the probe and removed after) reports `Found 2133 errors in 263 files (checked 1371 source files)` with no `Source file found twice` and no `Duplicate module named` (measured 2026-12-25 at plan time); 2133 equals the sum of the remaining slice counts (27 + 29 + 104 + 48 + 559 + 309 + 175 + 273 + 211 + 200 + 198).
- The four gate places are as the Issue describes: `pyproject.toml` `[tool.mypy] files` lists 8 entries (`pyproject.toml:131-141`); `.github/workflows/ci.yml:27` and `tox.ini:30` carry identical explicit-path commands; `tools/_validation_gate_toolchain.py:55-60` holds the `mypy` gate definition (checked in Step 2). The pre-commit mypy hook (`pass_filenames` false, `.pre-commit-config.yaml:18-24`) runs the bare `uv run mypy --no-namespace-packages --no-incremental`, which reads `files` from `pyproject.toml`, so it needs no edit and inherits the addition (checked in Step 2).
- Scope-quoting places beyond the gate: `rules/coding.md:94` states the current scope, and `skills/python-lint-typecheck/workflow.md:38,43,55,173` quote the exact command (checked in Step 2). The source Plan testmypy001 (`REQ-002`) established that all seven naming places must state the scope identically; this Plan carries that requirement, so the Issue's "four places" is corrected to seven naming places throughout.
- Backlog cross-check: the Issue's corrected values re-measure as `tests/tools` 29 and `tests/integration` 48 (matching), but `tests/mcp_servers` 559 (Issue: 556) and `tests/agent` 1085 (Issue: 1096) (measured 2026-12-25 at plan time). The `rules/toolchain.md` edit therefore records the counts observed at implementation time, not this Plan's snapshot.
- Baselines: bare gate command `uv run mypy --no-namespace-packages --no-incremental` reports `Success: no issues found in 698 source files`; `uv run pytest` over the 15 named files reports 410 passed in 12.61 s; `tools/run_validation_gates.py drift` reports 55 checkers mapped (all measured 2026-12-25 at plan time).

## Problem
New type errors in these test files are invisible to CI, so they accumulate: 90 of the 198 errors (`attr-defined` 46 + `union-attr` 44) are stub- and union-driven attribute debt in the REPL/shutdown files, 38 are `method-assign` rebindings, and 12 errors are suppression debt (6 malformed comments plus 6 suppressions mypy reports as unused).

## Reason for Change
The cost of enabling the gate grows with the number of hidden errors, and each slice is small enough to review and to revert on its own.

## Implementation Intent
Re-measure the scope, fix the errors with annotations, narrowing and `cast` (types only, no behavior change) — for the stub-driven families, typed local stub classes or `cast` at the use sites — delete the 6 unused suppressions and fix-then-remove the 6 malformed comments, then add the 15 file paths to the four gate places and the two scope-quoting files in one commit with the last fix, and update the backlog paragraph and command lines in `rules/toolchain.md`. Fix file by file, re-running mypy on the file after each edit. The Issue's note that planning may split a very large file but must not widen the scope is honored as implementation pacing: the 94-error file gets its own fix pass.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages tests/agent/test_repl.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_repository_gateway.py tests/agent/test_session_message_repo.py tests/agent/test_session_restore.py tests/agent/test_signal_handler.py tests/agent/test_repl_input_controller.py tests/agent/test_session_persister.py tests/agent/test_shutdown_budget.py tests/agent/test_session_store_repo.py tests/agent/test_session_memory_boundary.py tests/agent/test_session_title_preservation.py tests/agent/test_removed_config_keys_rejected.py tests/agent/test_security_audit_config_isolation.py` reports no error; every error in the 15 Background-listed files is fixed with annotations, narrowing, or `cast`; the 6 `unused-ignore` suppressions are deleted and the 6 malformed `type: ignore` comments are removed after fixing the errors they sit on.
- `REQ-002`: No test behavior change: assertions, values, and fixtures stay as they are; a production typing change (`scripts/`) found necessary is reported as a finding, not made here.
- `REQ-003`: The 15 named files join the mypy command identically in the four gate places — `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py` — as one entry per file; the scope statements in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) name them too, so all seven naming places agree (testmypy001 `REQ-002` precedent); the bare `uv run mypy --no-namespace-packages --no-incremental` stays clean; the pre-commit hook entry is not changed.
- `REQ-004`: `rules/toolchain.md` section 2: the backlog paragraph drops this slice and lists the counts re-measured at implementation time for the remaining slices; section 2's command lines name the 15 files, matching the gate places.
- `REQ-005`: No `type: ignore` added without the justified `# type: ignore[code]  # — reason` form (`rules/coding.md`); fix the type instead wherever possible.
- `REQ-006`: The slice suite and the full suite results are unchanged from the plan-time baselines; `uv run python tools/run_validation_gates.py` is green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_repl.py` | Edit: type-only fixes | 94 errors (`attr-defined` 39, `method-assign` 28, `union-attr` 10, `unused-ignore` 6 (stale suppressions to delete), `assignment` 5, `func-returns-value` 3, `arg-type` 2, `return-value` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_repl_shutdown_machine.py` | Edit: type-only fixes | 34 errors (`union-attr` 27, `method-assign` 7) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_resource_shutdown_coordinator.py` | Edit: type-only fixes | 17 errors (`attr-defined` 7, `union-attr` 4, `arg-type` 3, `method-assign` 2, `no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_repository_gateway.py` | Edit: type-only fixes | 14 errors (`arg-type` 10, `no-any-return` 2, `method-assign` 1, `assignment` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_session_message_repo.py` | Edit: type-only fixes | 8 errors (`arg-type` 7, `no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_session_restore.py` | Edit: type-only fixes | 7 errors (`operator` 4, `arg-type` 3) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_signal_handler.py` | Edit: type-only fixes | 6 errors (`syntax` 3 (malformed `type: ignore`), `union-attr` 2, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_repl_input_controller.py` | Edit: type-only fixes | 5 errors (`arg-type` 4, `syntax` 1 (malformed `type: ignore`)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_session_persister.py` | Edit: type-only fixes | 5 errors (`no-any-return` 3, `syntax` 1 (malformed `type: ignore`), `misc` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_shutdown_budget.py` | Edit: type-only fixes | 2 errors (`misc` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_session_store_repo.py` | Edit: type-only fixes | 2 errors (`no-any-return` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_session_memory_boundary.py` | Edit: type-only fixes | 1 errors (`no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_session_title_preservation.py` | Edit: type-only fixes | 1 errors (`no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_removed_config_keys_rejected.py` | Edit: type-only fixes | 1 errors (`syntax` 1 (malformed `type: ignore`)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_security_audit_config_isolation.py` | Edit: type-only fixes | 1 errors (`union-attr` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `pyproject.toml` | Edit: add the 15 named `tests/agent` files as individual entries in `[tool.mypy] files` | the gate entries make the slice's type checks run in CI | `REQ-003` / `AC-2` | `pyproject.toml:131-141`, 8 current entries (checked in Step 2) | bare mypy run; `tests/tools/test_run_validation_gates.py` (gate-definition consumer) | Verified |
| `.github/workflows/ci.yml` | Edit: add the 15 named `tests/agent` files as individual paths to the mypy step | keep the CI command identical to the other gate places | `REQ-003` / `AC-2` | `ci.yml:27` explicit-path command (checked in Step 2) | CI mypy step; gate drift check | Verified |
| `tox.ini` | Edit: add the 15 named `tests/agent` files as individual paths to the typecheck env command | keep identical parity | `REQ-003` / `AC-2` | `tox.ini:30` (checked in Step 2) | tox typecheck env | Verified |
| `tools/_validation_gate_toolchain.py` | Edit: add the 15 named `tests/agent` files as individual paths to the mypy gate definition | the local gate orchestrator must run the same scope | `REQ-003` / `AC-2` | `mypy` gate definition at `:55-60` (checked in Step 2) | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/coding.md` | Edit: scope statement in Suppression governance | `:94` names the current gate scope verbatim and would go stale | `REQ-003` / `AC-2` | `rules/coding.md:94` quotes the current scope (checked in Step 2) | `check_skill_size.py --headroom rules/coding.md` | Verified |
| `skills/python-lint-typecheck/workflow.md` | Edit: quoted scope mentions and commands | `:38,43,55,173` quote the exact mypy command and would go stale | `REQ-003` / `AC-2` | `skills/python-lint-typecheck/workflow.md:38,43,55,173` (checked in Step 2) | `check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | Verified |
| `rules/toolchain.md` | Edit: backlog paragraph and section 2 command lines | the Issue requires the slice removed from backlog and the command lines to match the gate | `REQ-004` / `AC-5` | section 2 backlog line lists `tests/agent` 1096; command line at `:26` (checked in Step 2) | `tools/run_validation_gates.py drift` parity check; `check_skill_size.py --headroom rules/toolchain.md` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| the `scripts/agent/` modules imported by the 15 files (read-only) | their typed APIs drive the `arg-type` and `no-any-return` errors; production typing changes are out of scope and only reported | `REQ-001`, `REQ-002` |
| `tests/agent/test_repl.py` and `tests/agent/test_repl_shutdown_machine.py` stub constructions (read-only context) | the hand-built REPL objects and union-typed shutdown states drive the 90 `attr-defined`/`union-attr` and 38 `method-assign` errors; their local annotations must satisfy every use site | `REQ-001`, `REQ-002` |
| `.pre-commit-config.yaml` | mypy hook runs the bare command (`:18-24`); confirms the hook needs no edit | `REQ-003` |
| `rules/coding.md` (Suppression governance) | the only allowed `type: ignore` justification form; governs the 12 suppression-debt errors this slice clears | `REQ-001`, `REQ-005` |
| `skills/python-lint-typecheck/workflow.md` | the fix-at-the-source workflow the implementation follows; quotes the scope at `:38,43,55,173` | `REQ-001`, `REQ-003` |
| `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md` | the source Plan whose decision this slice executes; its `REQ-002` fixes the seven-naming-places parity | `REQ-003`, `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run mypy --no-namespace-packages tests/agent/test_removed_config_keys_rejected.py tests/agent/test_repl.py tests/agent/test_repl_input_controller.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_repository_gateway.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_security_audit_config_isolation.py tests/agent/test_session_memory_boundary.py tests/agent/test_session_message_repo.py tests/agent/test_session_persister.py tests/agent/test_session_restore.py tests/agent/test_session_store_repo.py tests/agent/test_session_title_preservation.py tests/agent/test_shutdown_budget.py tests/agent/test_signal_handler.py` prints `Success: no issues found`; the 6 unused suppressions and the 6 malformed `type: ignore` comments are gone, and any suppression added in the scope is in the justified `# type: ignore[code]  # — reason` form.
- `AC-2` (`REQ-003`): the 15 named files appear as individual entries in the mypy path lists of `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`, and the scope statements of `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` name them (all seven naming places agree); the `ci.yml` and `tox.ini` commands are identical strings; `uv run mypy --no-namespace-packages --no-incremental` reports `Success`; `.pre-commit-config.yaml` shows no diff.
- `AC-3` (`REQ-002`, `REQ-005`): the diff touches only annotations, casts, narrowing expressions, and deleted/justified suppression comments — no changed assertion, fixture, stub class behavior, or stubbing behavior; `uv run pytest tests/agent/test_removed_config_keys_rejected.py tests/agent/test_repl.py tests/agent/test_repl_input_controller.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_repository_gateway.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_security_audit_config_isolation.py tests/agent/test_session_memory_boundary.py tests/agent/test_session_message_repo.py tests/agent/test_session_persister.py tests/agent/test_session_restore.py tests/agent/test_session_store_repo.py tests/agent/test_session_title_preservation.py tests/agent/test_shutdown_budget.py tests/agent/test_signal_handler.py -q` still reports 410 passed.
- `AC-4` (`REQ-006`): the full-suite result matches the plan-time baseline (no new failure) and `uv run python tools/run_validation_gates.py` exits 0.
- `AC-5` (`REQ-004`): `rules/toolchain.md` section 2 no longer lists this slice in the backlog, quotes the widened command, and records the re-measured remaining-slice counts; `check_skill_size.py --headroom rules/toolchain.md` and `run_validation_gates.py drift` pass.

## Tests
- `REQ-001`, `REQ-006`: the existing slice suite (410 passed) is the behavior-preservation check — it must pass with the same counts before and after; deleting 12 suppressions must not change any test outcome (they are type comments, not runtime code). The mypy runs are the correctness check for the type edits (no new test modules: the design adds no runtime branch).
- `REQ-003`: `tests/tools/test_run_validation_gates.py` pins the gate-definition shape and must keep passing with the added entries; the drift checker verifies `rules/tool-gates.md`/hook parity.

## Documentation Impact
No `docs/*.md` behavioral document changes. The rule/skill files that quote the mypy scope — `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` — are updated as target rows under `REQ-003` (the testmypy001 precedent: all seven naming places agree), alongside `rules/toolchain.md` section 2 under `REQ-004`. `tools/TOOL_DESCRIPTIONS.md` quotes the generic `mypy --no-namespace-packages` flag of `run_refactor_validation.py` but not the gate scope paths (checked with grep in Step 2), so the tool registry is unaffected.

## Assumptions
- Sibling slices: the remaining tmagent Issues (tmagent001 to tmagent003 and tmagent005) edit the same gate lines, and the Issue itself instructs implementing one slice at a time and re-reading the lines first. Assumption: they are implemented sequentially in the filing order, and each slice's `rules/toolchain.md` edit re-measures the remaining backlog at its own implementation time, so per-Plan count tables need not stay mutually in sync. This Plan carries no ordering dependency on another Plan or Issue beyond the note that the last mcp slice's `tests/mcp_servers/__init__.py` marker must precede any full-scope verification run that gates the mcp parent directory (recorded there because the probe needed it).
- Gate overlap judgment (Step 8b, taken after freezing): the seven naming places also appear in the target tables of the Frozen Plans toolcov002 (section 7 only), tmaudit001, tmtools001, tmdb001, tmintg001, tmmcp001, tmmcp002, tmmcp003, tmrag001, tmshared001, tmagent001, tmagent002, and tmagent003. Judged compatible / sequencing-only: each slice appends its own entries to the same lists and drops its own backlog entry; implement slices sequentially to avoid textual conflicts. Headroom note carried from the frozen tmagent002 Plan: the individual-file gate lists grow with each tmagent slice, so `skills/python-lint-typecheck/workflow.md` (2451 B headroom at plan time) may need its quotes compressed; every slice re-measures `check_skill_size.py --headroom` before and after editing (tmagent002 added 22 paths before this slice's 15; the last slices must compress if a ceiling is reached).
- The 15 files need no package or conftest work: none is an `__init__.py` or `conftest.py`, and the simulated full-slice gate probe shows no duplicate module names for them.
- The 90 `attr-defined`/`union-attr` and 38 `method-assign` errors cluster in the REPL/shutdown files' hand-built objects; fixes are expected local to those tests. A `scripts/agent/` signature genuinely mistyped for its contract would be reported as a finding under `REQ-002`, not fixed here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether annotating the REPL fake objects in `tests/agent/test_repl.py` collapses the 39 `attr-defined` and 28 `method-assign` errors jointly (one typed stub protocol serves both), or each rebinding needs its own annotation | The stub shapes were only counted at plan time | Phase 1 annotates the fake-object constructions first, re-measures, and falls back to per-site narrowing or `cast`; the file is bounded by the gate running over it (no scope outside the 15 files can block acceptance) | False |
| UNK-02 | Whether removing the 12 suppressions exposes new type errors on the same lines beyond the counted 198 | The suppression history is undocumented | Phase 1 fix-then-removes per `REQ-001`, re-measures each file, and fixes any newly exposed errors with types (the audit_store slice saw this pattern) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_repl.py` | Modify | Low: type-only edits, one test module | 17 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repl_shutdown_machine.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_resource_shutdown_coordinator.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repository_gateway.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_message_repo.py` | Modify | Low: type-only edits, one test module | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_restore.py` | Modify | Low: type-only edits, one test module | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_signal_handler.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repl_input_controller.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_persister.py` | Modify | Low: type-only edits, one test module | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_shutdown_budget.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_store_repo.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_memory_boundary.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_title_preservation.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_removed_config_keys_rejected.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_security_audit_config_isolation.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `pyproject.toml` | Modify | Medium: widens mypy scope for CI, tox, pre-commit, and the gate orchestrator | 17 | High (96% single author) | not applicable (not rsynced) |
| `.github/workflows/ci.yml` | Modify | Medium: widens the CI mypy step | 5 | High (100% single author) | not applicable (not rsynced) |
| `tox.ini` | Modify | Low: widens the typecheck env command | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: widens the local mypy gate definition | 3 | High (100% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low: scope sentence update only | 10 | High (97% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low: quoted command updates only | 7 | High (94% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low: section 2 backlog and command text only | 25 | High (99% single author) | not applicable (not rsynced) |

## Design
- Classification: Path B (22 target files; CI and gate configuration change), the same shape as the twelve slices frozen before it: individual file entries, as in tmagent002 and tmagent003.
- Architecture: two independent layers. Layer 1, the 15 files: fix each reported error at its use site with annotations, narrowing, or `cast`. Dominant families: `attr-defined` (46) and `union-attr` (44) — annotate the hand-built REPL/shutdown objects and narrow the union-typed shutdown states so attribute access resolves; `method-assign` (38, reassignments of REPL methods — annotate the receiving variable with the stub protocol or `cast`); `arg-type` (30, call-site shapes into `scripts/agent/` session/repository APIs); `no-any-return` (11, tighten return annotations); suppression debt (6 `unused-ignore` suppressions deleted outright — `warn_unused_ignores = true` already reports them, checked in Step 2; 6 malformed comments fixed-then-removed); then `assignment` 6, `operator` 4, singles. Layer 2, the 4 gate places plus the two scope-quoting files plus `rules/toolchain.md`: append the 15 file paths to the existing path lists in one edit per place, keeping all quoted commands byte-identical (testmypy001 `REQ-002` seven-naming-places parity); the pre-commit hook stays untouched (`pass_filenames` false, `.pre-commit-config.yaml:18-24`), checked in Step 2). No `scripts/` production file gains code.
- Dependency graph (Step 5): the 15 files import `scripts/agent/` modules whose typed APIs drive the `arg-type` and `no-any-return` errors (read-only context); `tests/agent` has no conftest of its own and the parent `tests/conftest.py` is already gated; the gate-config chain (`pyproject.toml` `files` → bare command → hook; `ci.yml`/`tox.ini`/gate-definition parity via `tools/run_validation_gates.py drift`; `rules/toolchain.md:26,32` command quotes; `rules/coding.md:94` and `skills/python-lint-typecheck/workflow.md:38,43,55,173` scope quotes) is identical to the one mapped in the twelve preceding slice Plans; `rules/tool-gates.md` carries no mypy scope text (grep at plan time), so it needs no edit.
- Order: fix all 15 files to a clean run over the slice first (Phase 1, descending error count; the 94-error file in its own pass per UNK-01), then extend the seven naming places (Phase 2) — adding the files to the gate before they are clean would red CI.
- Historical analysis (Step 5): the slice measured 200 errors at Issue filing and 198 at plan time (two drifted down within the same day, mirroring the drift the sibling Issues record). `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` for the target rows. The twelve earlier Plans in this cycle are the shape precedents.
- Predictable fallout check (results):
  - Simulated full-slice gate probe (run at plan time): all frozen slices' paths + the 15 files → `Found 2133 errors in 263 files (checked 1371 source files)`, no duplicate module names (checked in Step 2).
  - `rules/tool-gates.md`: no mypy Run cell to sync (grep at plan time); `tools/run_validation_gates.py drift` currently reports 55 checkers mapped, hooks in parity.
  - Doc sizes: `check_skill_size.py --headroom` at plan time — `rules/toolchain.md` 4814 B, `rules/coding.md` 12704 B, `skills/python-lint-typecheck/workflow.md` 2451 B headroom; this slice appends 15 paths (~430 B) per place on top of tmagent002's 22-path addition, so the implementation follows the shared compress-if-needed path and re-measures headroom before and after each quote edit.
  - Known-failure baseline: the plan changes no assertions, so `tools/known_test_failures_baseline.txt` entries are unaffected; the slice baseline is 410 passed (measured at plan time).
- Operational dependency inspection: N/A — no dependency additions; type-only edits use existing imports.

## Implementation steps
1. **Phase 1: Type-only fixes in the 15 files**
   - [ ] Fix each error in `tests/agent/test_repl.py`, `tests/agent/test_repl_shutdown_machine.py`, `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/test_repository_gateway.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_signal_handler.py`, `tests/agent/test_repl_input_controller.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_shutdown_budget.py`, `tests/agent/test_session_store_repo.py`, `tests/agent/test_session_memory_boundary.py`, `tests/agent/test_session_title_preservation.py`, `tests/agent/test_removed_config_keys_rejected.py`, `tests/agent/test_security_audit_config_isolation.py` (descending error count) with annotations, narrowing, or `cast` — annotating the REPL fake objects in `tests/agent/test_repl.py` and `tests/agent/test_repl_shutdown_machine.py` first; delete the 6 `unused-ignore` suppressions, fix-then-remove the 6 malformed `type: ignore` comments, and delete any suppression mypy reports as unused (add a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed); re-run mypy on each file after editing it (`REQ-001`, `REQ-002`, `REQ-005`)
2. **Phase 2: Gate extension and rule update**
   - [ ] Add the 15 named files as individual entries to the mypy scope in the four gate places: `pyproject.toml` `[tool.mypy] files`, `.github/workflows/ci.yml` mypy step, `tox.ini` typecheck env command, and the `mypy` gate definition paths in `tools/_validation_gate_toolchain.py`, keeping the explicit commands identical; update the quoted scope in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) to match, compressing the quotes if a size ceiling would be exceeded (the shared compress-if-needed path); the pre-commit hook entry stays unchanged (`REQ-003`)
   - [ ] Update `rules/toolchain.md` section 2: drop this slice from the backlog sentence, record the remaining-slice counts re-measured at implementation time, and extend section 2's quoted command lines with the 15 files; then `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and `uv run python tools/run_validation_gates.py drift` (`REQ-004`)
3. **Phase 3: Verification**
   - [ ] Run `uv run mypy --no-namespace-packages tests/agent/test_repl.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_repository_gateway.py tests/agent/test_session_message_repo.py tests/agent/test_session_restore.py tests/agent/test_signal_handler.py tests/agent/test_repl_input_controller.py tests/agent/test_session_persister.py tests/agent/test_shutdown_budget.py tests/agent/test_session_store_repo.py tests/agent/test_session_memory_boundary.py tests/agent/test_session_title_preservation.py tests/agent/test_removed_config_keys_rejected.py tests/agent/test_security_audit_config_isolation.py` (expect clean), `uv run mypy --no-namespace-packages --no-incremental` (expect Success on the widened file set), `uv run pytest` over the 15 named slice files `-q`, `uv run python tools/run_validation_gates.py`, and the full suite; no `scripts/` or deploy file changed, so no deploy step applies — the scripts-touching gate set is verified via `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`, which skips `diff-cover` per `rules/toolchain.md` section 7 when no `scripts/` file changed (`REQ-006`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| slice typing | Static check | `uv run mypy --no-namespace-packages` over the 15 named files | `Success: no issues found` | 198 errors in 15 files, 15 source files (measured 2026-12-25 at plan time) |
| Full-slice gate probe | Static check | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/audit_store tests/tools tests/db tests/integration tests/mcp_servers tests/rag tests/shared tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context` plus the tmagent002 and tmagent003 group files plus the 15 named files (with the mcp marker present) | No `Source file found twice` / `Duplicate module named`; only backlog errors before Phase 1 | probe today: 2133 errors in 263 files, 1371 source files, no clash (probe 2026-12-25 at plan time) |
| Bare gate command | Static check | `uv run mypy --no-namespace-packages --no-incremental` | `Success: no issues found` on the widened file set | `Success: no issues found in 698 source files` (2026-12-25) |
| slice suite | Unit | `uv run pytest` over the 15 named files `-q` | 410 passed, unchanged counts | 410 passed in 12.61 s (2026-12-25) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run) |
| Gate parity | Static check | `uv run python tools/run_validation_gates.py drift` | All checkers mapped, hooks in parity | `OK: 55 rules/tool-gates.md checker(s) all mapped; pre-commit hooks in parity` (2026-12-25) |
| Doc sizes of the edited rule/skill files | Static check | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`; `--headroom rules/coding.md`; `--headroom skills/python-lint-typecheck/workflow.md` | No finding after the edits (compress quotes if needed) | headroom 4814 B / 12704 B / 2451 B (2026-12-25) |

## Risks
- **Risk**: `tests/agent/test_repl.py` (94 errors) is large and its 28 `method-assign` rebindings sit on objects its own tests also exercise; a fix pass could accidentally touch stub behavior → **Mitigation**: fix it in its own pass with per-edit mypy re-measurement and re-run the slice suite after each batch of edits (UNK-01); the slice suite run is the behavior check.
- **Risk**: deleting 12 suppressions (6 unused, 6 malformed) can expose previously masked type errors (the counted 198 could grow) → **Mitigation**: delete-and-re-measure per file inside Phase 1 (UNK-02); newly exposed errors are fixed with types under the same Requirement; the Requirement, not the count table, defines done.
- **Risk**: the remaining tmagent slice (tmagent005) edits the same seven naming places, so concurrent implementation creates textual conflicts and stale count claims → **Mitigation**: implement slices sequentially in the filing order (the Issue itself instructs one-at-a-time) and re-read the gate lines before editing; each slice re-measures the remaining backlog at implementation time before its `rules/toolchain.md` edit (recorded in `Assumptions`).
- **Risk**: counts drift between plan time and implementation (this slice drifted 200 → 198 within one day) → **Mitigation**: Phase 1's first action is a fresh re-measurement; the Requirement, not the count table, defines done.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Type-only fixes in the 15 files | Completed | — | 20261226-173209 | Phase 1 |
| 2 | Gate extension and rule update | Completed | — | 20261226-173209 | Phase 2 |
| 3 | Verification runs | Completed | 20261226-173200 | 20261226-173200 | plan-level gate: all 22 procedure docs closed with per-doc proofs; the 15 named tests/agent top-level files went mypy 198 -> 0 and joined the mypy gate as individual entries in pyproject.toml, CI, tox and the gate toolchain; the seven naming places agree (coding.md and toolchain.md enumerate the full scope, workflow.md points its prose lists, Step 0 Type check row and Step 6 command to the full enumeration in the canonical primary mypy command row in rules/toolchain.md section 2 per the Plan headroom assumption and the tmagent002 UNK-03 compress path); backlog re-measured 198 remaining across 19 files; primary mypy Success (1398 source files); gate-entry injection probe: an injected error in the newly gated test_shutdown_budget.py is reported by the bare CI mypy command and disappears when removed; drift, skill-size, suppression and docs-consistency gates Pass; the REQ-006 scripts-gate set reduces to the pytest gate (no scripts/ file changed, diff-cover skipped per rules/toolchain.md section 7) and the end-of-batch full suite run covers it; full suite green |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-002928_01_tests_agent_test_repl.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_02_tests_agent_test_repl_shutdown_machine.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_03_tests_agent_test_resource_shutdown_coordinator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_04_tests_agent_test_repository_gateway.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_05_tests_agent_test_session_message_repo.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_06_tests_agent_test_session_restore.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_07_tests_agent_test_signal_handler.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_08_tests_agent_test_repl_input_controller.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_09_tests_agent_test_session_persister.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_10_tests_agent_test_shutdown_budget.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_11_tests_agent_test_session_store_repo.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_12_tests_agent_test_session_memory_boundary.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_13_tests_agent_test_session_title_preservation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_14_tests_agent_test_removed_config_keys_rejected.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_15_tests_agent_test_security_audit_config_isolation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002928_16_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002928_17_.github_workflows_ci.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002928_18_tox.ini.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002928_19_tools__validation_gate_toolchain.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002928_20_rules_coding.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002928_21_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002928_22_rules_toolchain.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-203647_tmagent004_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 22:43
- **Evidence revision**: 0f1fef7a05a4c9899671dc26a022c6e94bd8c5c6 — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `tests/agent/test_repl.py`, `tests/agent/test_repl_shutdown_machine.py`, `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/test_repository_gateway.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_signal_handler.py`, `tests/agent/test_repl_input_controller.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_shutdown_budget.py`, `tests/agent/test_session_store_repo.py`, `tests/agent/test_session_memory_boundary.py`, `tests/agent/test_session_title_preservation.py`, `tests/agent/test_removed_config_keys_rejected.py`, `tests/agent/test_security_audit_config_isolation.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `rules/coding.md`, `skills/python-lint-typecheck/workflow.md`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_repl.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_repl.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_repl.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_repl_shutdown_machine.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_repl_shutdown_machine.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_repl_shutdown_machine.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_resource_shutdown_coordinator.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_resource_shutdown_coordinator.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_resource_shutdown_coordinator.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_repository_gateway.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_repository_gateway.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_repository_gateway.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_session_message_repo.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_session_message_repo.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_session_message_repo.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_session_restore.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_session_restore.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_session_restore.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_signal_handler.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_signal_handler.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_signal_handler.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_repl_input_controller.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_repl_input_controller.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_repl_input_controller.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_session_persister.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_session_persister.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_session_persister.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_shutdown_budget.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_shutdown_budget.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_shutdown_budget.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_session_store_repo.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_session_store_repo.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_session_store_repo.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_session_memory_boundary.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_session_memory_boundary.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_session_memory_boundary.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_session_title_preservation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_session_title_preservation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_session_title_preservation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_removed_config_keys_rejected.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_removed_config_keys_rejected.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_removed_config_keys_rejected.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (198 errors while ungated; stub/union-driven debt; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/test_security_audit_config_isolation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_security_audit_config_isolation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_security_audit_config_isolation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the files, one entry per file, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `pyproject.toml` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the files, one entry per file, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `.github/workflows/ci.yml` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the files, one entry per file, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tox.ini` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the files, one entry per file, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tools/_validation_gate_toolchain.py` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the files, one entry per file, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `rules/coding.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the files, one entry per file, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `skills/python-lint-typecheck/workflow.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-004 | Required Changes (update rules/toolchain.md backlog and commands); Documentation Impact | `rules/toolchain.md` | 2, 3 | AC-5 | N/A | Explicit in issue |
| REQ-006 | Acceptance Criteria (full suite unchanged); Testing Expectations | N/A: verification only, no file row | 3 | AC-4 | pytest over the 15 named files; full-suite run; run_validation_gates.py | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-002928 -->
