## Goal
- Make the last uncovered part of `tests/mcp_servers` — the `git` and `file` sub-directories and the 14 top-level test files — mypy-clean with type-only edits, and gate the whole `tests/mcp_servers` directory as one entry, so CI sees new type errors across the entire tree.

## Priority
Low

## Scope
- **In-Scope**: type-only fixes in the 34 test files of `tests/mcp_servers/git`, `tests/mcp_servers/file`, and the top level of `tests/mcp_servers` that currently report errors; adding `tests/mcp_servers/__init__.py` (the package marker that resolves the measured `conftest` module clash with `tests/eventbus/conftest.py`); replacing the six `tests/mcp_servers/<sub>` gate entries added by the two preceding slices with the single `tests/mcp_servers` entry in the four gate places and updating the scope quotes in `rules/coding.md` and `skills/python-lint-typecheck/workflow.md`; updating the backlog paragraph and command lines in `rules/toolchain.md` section 2; verification runs (targeted mypy, targeted pytest, gates, full-suite runs before and after the package marker).
- **Out-of-Scope**: the four sub-directories of the slice frozen first and `github`/`cicd` of the slice frozen second (their files stay fixed; only their gate entries are replaced by the parent entry); `scripts/` production typing (a needed production typing change is reported, not made); mypy options other than `files`; the `pyright` run; the pre-commit hook entry (it runs the bare command reading `files` from `pyproject.toml` and is not to change until `NC-022` is decided).
- **Dependencies**: N/A: none at plan time; implementation sequencing against the sibling backlog slices (they edit the same gate places and scope-quoting files) is recorded in `Assumptions`.

## Background
Source issue: `issues/20261225-203646_tmmcp003_clear-mypy-errors-in.md` (tmmcp003). Source Plan: `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md`, whose `REQ-002` decision (seven naming places, per-directory gate steps) this slice executes; the package marker this Plan adds mirrors the already-gated packaged directory `tests/integration` (verified in Step 2).

Verification update (re-verified in this cycle's Step 2 and the shared backlog re-measurement):

- The Issue's totals drifted by one: `uv run mypy --no-namespace-packages tests/mcp_servers/git tests/mcp_servers/file <the 14 top-level test files>` now reports 206 errors in 34 files (checked 75 source files); the Issue said 205 in 33 (measured 2026-12-25 at plan time). Codes: `arg-type` 49, `index` 46, `attr-defined` 21, `misc` 14, `syntax` 12, `method-assign` 10, `union-attr` 9, `str-unpack` 9, `operator` 8, `call-arg` 7, `no-any-return` 5, `assignment` 4, `typeddict-item` 3, `call-overload` 2, `func-returns-value` 2, `type-var` 1, `valid-type` 1, `exit-return` 1, `list-item` 1, `dict-item` 1. The 12 `syntax` errors are malformed `type: ignore` comments in top-level files (checked in Step 2). The Issue names 8 of the 34 files; the full breakdown is in the Implementation Target Files table.
- The parent-directory clash is real and now measured: `uv run mypy --no-namespace-packages <gate paths> tests/mcp_servers` refuses with `Duplicate module named "conftest" (also at "tests/eventbus/conftest.py")` (measured 2026-12-25 at plan time). Adding an empty `tests/mcp_servers/__init__.py` resolves it — matching the packaged state of the already-gated `tests/integration` directory, whose `__init__.py` has existed since the suite was created (git log shows it added in `0e8690bda`, checked in Step 2) — and the probe then runs clean of clashes: `Found 559 errors in 87 files (checked 912 source files)`, exactly the whole remaining `tests/mcp_servers` backlog (measured 2026-12-25 at plan time; the marker file was removed again after the probe). `tests/mcp_servers/conftest.py` and `tests/mcp_servers/lifespan_fixtures.py` report no type errors themselves (checked in Step 2), so the parent gate entry pulls only clean support files beyond this slice's 34.
- The six sub-directory entries this slice replaces are those the two preceding frozen Plans add: `tests/mcp_servers/mdq`, `tests/mcp_servers/rag_pipeline`, `tests/mcp_servers/web_search`, `tests/mcp_servers/shell` (first slice) and `tests/mcp_servers/github`, `tests/mcp_servers/cicd` (second slice); the parent entry covers them all (verified from the two frozen target tables and `pyproject.toml:131-141`).
- Gate-add probe for pytest: with the probe `__init__.py` in place, `uv run pytest tests/mcp_servers/git tests/mcp_servers/test_mcp_server_base.py -q` collected and passed (618 passed; probe 2026-12-25 at plan time); the frozen slice baseline without the marker is 2141 passed, 6 skipped in 234.69 s (measured 2026-12-25 at plan time). The full-suite behavior under the new package marker is verified in Phase 3 (UNK-01).
- The four gate places are as the Issue describes: `pyproject.toml` `[tool.mypy] files` lists 8 entries (`pyproject.toml:131-141`); `.github/workflows/ci.yml:27` and `tox.ini:30` carry identical explicit-path commands; `tools/_validation_gate_toolchain.py:55-60` holds the `mypy` gate definition (checked in Step 2). The pre-commit mypy hook (`pass_filenames` false, `.pre-commit-config.yaml:18-24`) runs the bare `uv run mypy --no-namespace-packages --no-incremental`, which reads `files` from `pyproject.toml`, so it needs no edit and inherits the change (checked in Step 2).
- Scope-quoting places beyond the gate: `rules/coding.md:94` states the current scope, and `skills/python-lint-typecheck/workflow.md:38,43,55,173` quote the exact command (checked in Step 2). The source Plan testmypy001 (`REQ-002`) established that all seven naming places must state the scope identically; this Plan carries that requirement, so the Issue's "four gate places" is corrected to seven naming places throughout.
- Backlog cross-check: the Issue's corrected values re-measure as `tests/tools` 29 and `tests/integration` 48 (matching), but the `tests/mcp_servers` parent total (the sum of the three mcp slices) re-measures 559 against the Issue's 556, and `tests/agent` 1085 against 1096 (measured 2026-12-25 at plan time). The `rules/toolchain.md` edit therefore records the counts observed at implementation time, not this Plan's snapshot.
- Baselines: bare gate command `uv run mypy --no-namespace-packages --no-incremental` reports `Success: no issues found in 698 source files`; `tools/run_validation_gates.py drift` reports 55 checkers mapped (both measured 2026-12-25 at plan time).

## Problem
New type errors in these test files are invisible to CI, so they accumulate. This is the last slice for `tests/mcp_servers`: leaving it undone would keep 206 errors ungated and the six-entry path list growing instead of collapsing into one parent entry.

## Reason for Change
The cost of enabling the gate grows with the number of hidden errors, and each slice is small enough to review and to revert on its own; collapsing six entries into one also simplifies every future scope edit.

## Implementation Intent
Re-measure the scope, fix the errors with annotations, narrowing and `cast` (types only, no behavior change); add the empty `tests/mcp_servers/__init__.py`; then replace the six sub-directory entries with `tests/mcp_servers` in the four gate places and the two scope-quoting files in one commit with the last fix, and update the backlog paragraph and command lines in `rules/toolchain.md`. Fix file by file, re-running mypy on the file after each edit.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages tests/mcp_servers/git tests/mcp_servers/file` plus the 14 top-level test files reports no error; every error in the 34 Background-listed files is fixed with annotations, narrowing, or `cast`; the 12 malformed `type: ignore` comments are removed after fixing the errors they sit on, and any suppression mypy reports as unused is deleted, not kept.
- `REQ-002`: No test behavior change: assertions, values, and fixtures stay as they are; the added `tests/mcp_servers/__init__.py` is empty (no code); a production typing change (`scripts/`) found necessary is reported as a finding, not made here.
- `REQ-003`: `tests/mcp_servers` joins the mypy scope as a single parent entry in the four gate places — `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py` — replacing the six `tests/mcp_servers/<sub>` entries the two preceding slices added; the scope statements in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) name the parent instead (all seven naming places agree, testmypy001 `REQ-002` precedent); the bare `uv run mypy --no-namespace-packages --no-incremental` stays clean; the pre-commit hook entry is not changed.
- `REQ-004`: `rules/toolchain.md` section 2: the backlog paragraph drops `tests/mcp_servers` entirely and lists the counts re-measured at implementation time for the remaining slices; section 2's command lines name `tests/mcp_servers` as a parent path, matching the gate places.
- `REQ-005`: No `type: ignore` added without the justified `# type: ignore[code]  # — reason` form (`rules/coding.md`); fix the type instead wherever possible.
- `REQ-006`: The `tests/mcp_servers` slice suites and the full suite results are unchanged from the plan-time baselines with the package marker present; `uv run python tools/run_validation_gates.py` is green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/test_mdq_audit.py` | Edit: type-only fixes | 23 errors (`index` 19, `operator` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Edit: type-only fixes | 20 errors (`str-unpack` 7, `misc` 7, `index` 6) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Edit: type-only fixes | 18 errors (`attr-defined` 12, `arg-type` 4, `valid-type` 1, `exit-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_mcp_server_base.py` | Edit: type-only fixes | 18 errors (`syntax` 6 (malformed `type: ignore`), `attr-defined` 4, then singles) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_health_response.py` | Edit: type-only fixes | 15 errors (`index` 8, `arg-type` 3, `call-overload` 2, `no-any-return` 1, `list-item` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Edit: type-only fixes | 13 errors (`method-assign` 8, `index` 3, `union-attr` 1, `attr-defined` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_repository_state.py` | Edit: type-only fixes | 12 errors (`arg-type` 9, `misc` 1, `operator` 1, `union-attr` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/file/test_delete_service.py` | Edit: type-only fixes | 10 errors (`index` 9, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Edit: type-only fixes | 8 errors (`arg-type` 6, `func-returns-value` 1, `assignment` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | Edit: type-only fixes | 8 errors (`syntax` 3 (malformed `type: ignore`), `attr-defined` 3, `assignment` 1, `typeddict-item` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_mcp_git.py` | Edit: type-only fixes | 8 errors (`arg-type` 6, `dict-item` 1, `index` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_call_state_api.py` | Edit: type-only fixes | 6 errors (`union-attr` 6) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Edit: type-only fixes | 5 errors (`misc` 2, `operator` 2, `attr-defined` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_git_security_validation.py` | Edit: type-only fixes | 4 errors (`arg-type` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_git_models.py` | Edit: type-only fixes | 4 errors (`call-arg` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Edit: type-only fixes | 4 errors (`call-arg` 3, `assignment` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Edit: type-only fixes | 4 errors (`str-unpack` 2, `misc` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/file/test_file_read_health_posture.py` | Edit: type-only fixes | 4 errors (`arg-type` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/file/test_file_write_health_posture.py` | Edit: type-only fixes | 3 errors (`arg-type` 3) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_git_security.py` | Edit: type-only fixes | 2 errors (`syntax` 1 (malformed `type: ignore`), `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_execution_context.py` | Edit: type-only fixes | 2 errors (`syntax` 1 (malformed `type: ignore`), `misc` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/file/test_file_health_posture.py` | Edit: type-only fixes | 2 errors (`no-any-return` 1, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/file/test_file_delete_health_posture.py` | Edit: type-only fixes | 2 errors (`arg-type` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_mcp_tool_validators.py` | Edit: type-only fixes | 1 errors (`arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_input_schema_source.py` | Edit: type-only fixes | 1 errors (`syntax` 1 (malformed `type: ignore`), fix-then-remove) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_catalog_capability_agreement.py` | Edit: type-only fixes | 1 errors (`type-var` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_git_concurrency.py` | Edit: type-only fixes | 1 errors (`operator` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_format_output.py` | Edit: type-only fixes | 1 errors (`arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_bounded_fetch.py` | Edit: type-only fixes | 1 errors (`no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_mcp_dispatch.py` | Edit: type-only fixes | 1 errors (`arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Edit: type-only fixes | 1 errors (`misc` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_git_live_enforcement.py` | Edit: type-only fixes | 1 errors (`no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_git_health_posture.py` | Edit: type-only fixes | 1 errors (`func-returns-value` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/git/test_git_call_tool_validation.py` | Edit: type-only fixes | 1 errors (`no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/__init__.py` | Create: new empty package marker | resolves the measured `conftest` duplicate-module clash with `tests/eventbus/conftest.py`; matches the packaged state of the already-gated `tests/integration` (marker present since suite creation, checked in Step 2) | `REQ-002`, `REQ-003` / `AC-1`, `AC-2` | clash measured at plan time: `Duplicate module named "conftest" (also at "tests/eventbus/conftest.py")` (checked in Step 2) | `itself` | Verified |
| `pyproject.toml` | Edit: replace the six `tests/mcp_servers/<sub>` entries with `tests/mcp_servers` in `[tool.mypy] files` | the parent entry covers all six sub-directories | `REQ-003` / `AC-2` | `pyproject.toml:131-141`, the six entries added by the two preceding frozen Plans (checked in Step 2) | bare mypy run; `tests/tools/test_run_validation_gates.py` (gate-definition consumer) | Verified |
| `.github/workflows/ci.yml` | Edit: replace the six sub-directory paths with the parent in the mypy step | keep the CI command identical to the other gate places | `REQ-003` / `AC-2` | `ci.yml:27` explicit-path command (checked in Step 2) | CI mypy step; gate drift check | Verified |
| `tox.ini` | Edit: replace the six sub-directory paths with the parent | keep identical parity | `REQ-003` / `AC-2` | `tox.ini:30` (checked in Step 2) | tox typecheck env | Verified |
| `tools/_validation_gate_toolchain.py` | Edit: replace the six sub-directory paths with the parent in the mypy gate definition | the local gate orchestrator must run the same scope | `REQ-003` / `AC-2` | `mypy` gate definition at `:55-60` (checked in Step 2) | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/coding.md` | Edit: scope statement in Suppression governance | `:94` names the current gate scope verbatim and would go stale | `REQ-003` / `AC-2` | `rules/coding.md:94` quotes the current scope (checked in Step 2) | `check_skill_size.py --headroom rules/coding.md` | Verified |
| `skills/python-lint-typecheck/workflow.md` | Edit: quoted scope mentions and commands | `:38,43,55,173` quote the exact mypy command and would go stale; the parent entry shortens them | `REQ-003` / `AC-2` | `skills/python-lint-typecheck/workflow.md:38,43,55,173` (checked in Step 2) | `check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | Verified |
| `rules/toolchain.md` | Edit: backlog paragraph and section 2 command lines | the Issue requires `tests/mcp_servers` removed from the backlog and the command lines to show the parent path | `REQ-004` / `AC-5` | section 2 backlog line lists `tests/mcp_servers` 557; command line at `:26` (checked in Step 2) | `tools/run_validation_gates.py drift` parity check; `check_skill_size.py --headroom rules/toolchain.md` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| the `scripts/mcp_servers/` modules imported by the 34 test files (read-only) | their typed APIs drive the `arg-type`, `index`, and `attr-defined` errors; production typing changes are out of scope and only reported | `REQ-001`, `REQ-002` |
| `tests/mcp_servers/conftest.py`, `tests/mcp_servers/lifespan_fixtures.py` | support files the parent gate entry pulls in; both are type-clean today (checked in Step 2) and must stay so | `REQ-001`, `REQ-003` |
| `pyproject.toml` `[tool.coverage.*]` sections (read-only) | confirm coverage configuration excludes test paths so the added marker cannot move the diff-cover floor (Phase 3 re-check) | `REQ-003`, `REQ-006` |
| `.pre-commit-config.yaml` | mypy hook runs the bare command (`:18-24`); confirms the hook needs no edit | `REQ-003` |
| `rules/coding.md` (Suppression governance) | the only allowed `type: ignore` justification form; governs the 12 malformed comments this slice removes | `REQ-001`, `REQ-005` |
| `skills/python-lint-typecheck/workflow.md` | the fix-at-the-source workflow the implementation follows; quotes the scope at `:38,43,55,173` | `REQ-001`, `REQ-003` |
| `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md` | the source Plan whose decision this slice executes; its `REQ-002` fixes the seven-naming-places parity; the package-marker shape mirrors the already-gated packaged `tests/integration` directory | `REQ-002`, `REQ-003`, `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run mypy --no-namespace-packages tests/mcp_servers/git tests/mcp_servers/file` plus the 14 top-level test files prints `Success: no issues found`; the 12 malformed `type: ignore` comments are gone, and any suppression added in the scope is in the justified `# type: ignore[code]  # — reason` form.
- `AC-2` (`REQ-003`): `tests/mcp_servers` appears as a single parent entry in the mypy path lists of `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`, with the six sub-directory entries removed; the scope statements of `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` name the parent (all seven naming places agree); the `ci.yml` and `tox.ini` commands are identical strings; `tests/mcp_servers/__init__.py` exists and is empty; `uv run mypy --no-namespace-packages --no-incremental` reports `Success`; `.pre-commit-config.yaml` shows no diff.
- `AC-3` (`REQ-002`, `REQ-005`): the diff touches only annotations, casts, narrowing expressions, deleted/justified suppression comments, and the empty `__init__.py` — no changed assertion, fixture, or stubbing behavior; `uv run pytest tests/mcp_servers/git tests/mcp_servers/file <the 14 top-level test files> -q` still reports 2141 passed, 6 skipped.
- `AC-4` (`REQ-006`): the full-suite result with the package marker present matches the plan-time baseline (no new failure) and `uv run python tools/run_validation_gates.py` exits 0.
- `AC-5` (`REQ-004`): `rules/toolchain.md` section 2 no longer lists `tests/mcp_servers` in the backlog, quotes the widened command with the parent path, and records the re-measured remaining-slice counts; `check_skill_size.py --headroom rules/toolchain.md` and `run_validation_gates.py drift` pass.

## Tests
- `REQ-001`, `REQ-006`: the existing slice suites (2141 passed, 6 skipped) are the behavior-preservation check — they must pass with the same counts before and after, and the full suite must stay at baseline with the new `__init__.py` present (the marker changes module identity for the tree, so the full run is the regression check for it). The mypy runs are the correctness check for the type edits (no new test modules: the design adds no runtime branch).
- `REQ-003`: `tests/tools/test_run_validation_gates.py` pins the gate-definition shape and must keep passing with the parent entry; the drift checker verifies `rules/tool-gates.md`/hook parity.

## Documentation Impact
No `docs/*.md` behavioral document changes. The rule/skill files that quote the mypy scope — `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` — are updated as target rows under `REQ-003` (the testmypy001 precedent: all seven naming places agree), alongside `rules/toolchain.md` section 2 under `REQ-004`. `tools/TOOL_DESCRIPTIONS.md` quotes the generic `mypy --no-namespace-packages` flag of `run_refactor_validation.py` but not the gate scope paths (checked with grep in Step 2), so the tool registry is unaffected.

## Assumptions
- Sibling slices: the remaining backlog Issues edit the same gate places and scope-quoting files, and the two preceding `tests/mcp_servers` slices already added the six sub-directory entries this slice collapses (they will be implemented before this one, in the filing order this Plan assumes). Assumption: slices are implemented sequentially in the filing order, and each slice's `rules/toolchain.md` edit re-measures the remaining backlog at its own implementation time, so per-Plan count tables need not stay mutually in sync.
- Gate overlap judgment (Step 8b, taken after freezing): the seven naming places also appear in the target tables of the Frozen Plans toolcov002 (section 7 only), tmaudit001, tmtools001, tmdb001, tmintg001, tmmcp001, and tmmcp002. Judged compatible / sequencing-only: this slice replaces the mcp sub-entries the tmmcp001/tmmcp002 Plans add, so implementing it after those two (filing order) is required; measured headrooms at plan time (toolchain 4814 B, coding.md 12704 B, workflow.md 2451 B) cover collapsing six entries into one (the quotes shrink); a slice that lands last should re-measure headroom before editing.
- An empty `__init__.py` is the right clash resolution (not a `mypy` `files` remapping or an exclude): it matches the packaged state of the already-gated `tests/integration` directory, keeps `--no-namespace-packages` semantics, and makes the pytest module identity `tests.mcp_servers.*` for the tree; the sub-directories need no markers of their own (checked in Step 2: pytest collected with only the parent marker).
- The `arg-type`/`index`/`attr-defined` cluster points at call-site shapes into `scripts/mcp_servers/` APIs; fixes are expected local to the tests. A `scripts/` signature genuinely mistyped for its contract would be reported as a finding under `REQ-002`, not fixed here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How the full suite behaves once `tests/mcp_servers/__init__.py` changes module identity for ~90 test modules (import-mode collection, fixture resolution) | Only partial probes ran at plan time (618 passed on a subset with the marker) | Phase 2 adds the marker before Phase 3 runs the full suite; any collection failure is fixed by adjusting the marker decision (report to owner; the gated packaged `tests/integration` directory suggests it is safe) | False |
| UNK-02 | Whether removing the 12 malformed suppressions exposes new type errors on the same lines beyond the counted 206 | The suppression history is undocumented | Phase 1 fix-then-removes per `REQ-001`, re-measures each file, and fixes any newly exposed errors with types (the audit_store slice saw this pattern) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/test_mdq_audit.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_write_postconditions.py` | Modify | Low: type-only edits, one test module | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_server_base.py` | Modify | Low: type-only edits, one test module | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_health_response.py` | Modify | Low: type-only edits, one test module | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Low: type-only edits, one test module | 16 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Low: type-only edits, one test module | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_delete_service.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_posture_gate_characterization.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_config_isolation_fail_closed.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_mcp_git.py` | Modify | Low: type-only edits, one test module | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_call_state_api.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_security_validation.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_models.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Modify | Low: type-only edits, one test module | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_delete_mcp_service.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_read_health_posture.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_write_health_posture.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_security.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_execution_context.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_health_posture.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/file/test_file_delete_health_posture.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_tool_validators.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_input_schema_source.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_catalog_capability_agreement.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_concurrency.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_format_output.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_bounded_fetch.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | Low: type-only edits, one test module | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/test_posture_gate_start_path.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_live_enforcement.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_health_posture.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_call_tool_validation.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `pyproject.toml` | Modify | Medium: widens mypy scope for CI, tox, pre-commit, and the gate orchestrator | 17 | High (96% single author) | not applicable (not rsynced) |
| `.github/workflows/ci.yml` | Modify | Medium: widens the CI mypy step | 5 | High (100% single author) | not applicable (not rsynced) |
| `tox.ini` | Modify | Low: widens the typecheck env command | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: widens the local mypy gate definition | 3 | High (100% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low: scope sentence update only | 10 | High (97% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low: quoted command updates only | 7 | High (94% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low: section 2 backlog and command text only | 25 | High (99% single author) | not applicable (not rsynced) |
| `tests/mcp_servers/__init__.py` | Create | Medium: package marker changes pytest module identity for the whole tests/mcp_servers tree | N/A (new) | N/A (new) | not applicable (rsynced) |

## Design
- Classification: Path B (25 target files; CI and gate configuration change), the same shape as the six slices frozen before it, and the only slice that both adds a file and shortens the gate lists.
- Architecture: three coordinated pieces. Piece 1, the 34 test files: fix each reported error at its use site with annotations, narrowing, or `cast`; fix-then-remove the 12 malformed `type: ignore` comments; the error mix is the familiar backlog spread (`arg-type` 49, `index` 46, `attr-defined` 21, then singles) with no dominant single file. Piece 2, the empty `tests/mcp_servers/__init__.py`: resolves the measured `conftest` duplicate-module clash with `tests/eventbus/conftest.py`, mirroring the testmypy001 `tests/integration/__init__.py` precedent. Piece 3, the seven naming places: replace the six `tests/mcp_servers/<sub>` entries with `tests/mcp_servers` in the four gate places and the two scope-quoting files, and update `rules/toolchain.md` section 2; the pre-commit hook stays untouched (`pass_filenames` false, `.pre-commit-config.yaml:18-24`), checked in Step 2). No `scripts/` production file gains code.
- Dependency graph (Step 5): the 34 test files import `scripts/mcp_servers/` modules whose typed APIs drive the errors (read-only context) and use `tests/mcp_servers/conftest.py` and `lifespan_fixtures.py`, which the parent entry pulls into the gate (both type-clean, checked in Step 2); the gate-config chain (`pyproject.toml` `files` → bare command → hook; `ci.yml`/`tox.ini`/gate-definition parity via `tools/run_validation_gates.py drift`; `rules/toolchain.md:26,32` command quotes; `rules/coding.md:94` and `skills/python-lint-typecheck/workflow.md:38,43,55,173` scope quotes) is identical to the one mapped in the six preceding slice Plans; `rules/tool-gates.md` carries no mypy scope text (grep at plan time), so it needs no edit.
- Order: fix all 34 files to a clean per-group mypy run first (Phase 1); Phase 2 adds the marker, collapses the six gate entries into the parent, and updates the rules; Phase 3 verifies (the full suite with the marker present is the regression gate for the module-identity change) — neither the marker nor the parent entry lands before the files are clean, so CI never goes red.
- Historical analysis (Step 5): the slice drifted 205 → 206 errors between Issue filing and plan time (the ungated tree gains roughly one error per re-measurement day); the parent `tests/mcp_servers` total moved 556 → 559 the same way. `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` for the target rows. The six earlier Plans in this cycle are the shape precedents; testmypy001 supplies the package-marker precedent.
- Predictable fallout check (results):
  - Clash probe (run at plan time): gate paths + `tests/mcp_servers` without a marker → `Duplicate module named "conftest" (also at "tests/eventbus/conftest.py")`; with a probe `tests/mcp_servers/__init__.py` → `Found 559 errors in 87 files (checked 912 source files)`, no clash; the marker was removed after probing (checked in Step 2).
  - pytest-with-marker probe (run at plan time): subset collection clean (618 passed); the full-suite check is Phase 3 (UNK-01).
  - `rules/tool-gates.md`: no mypy Run cell to sync (grep at plan time); `tools/run_validation_gates.py drift` currently reports 55 checkers mapped, hooks in parity.
  - Doc sizes: `check_skill_size.py --headroom` at plan time — `rules/toolchain.md` 4814 B, `rules/coding.md` 12704 B, `skills/python-lint-typecheck/workflow.md` 2451 B headroom; this slice shrinks the quotes (six paths collapse to one), so headroom increases.
  - Known-failure baseline: the plan changes no assertions, so `tools/known_test_failures_baseline.txt` entries are unaffected; the slice baseline is 2141 passed, 6 skipped (measured at plan time).
- Operational dependency inspection: N/A — no dependency additions; type-only edits use existing imports.

## Implementation steps
1. **Phase 1: Type-only fixes in the 34 test files**
   - [ ] Fix each error in `tests/mcp_servers/test_mdq_audit.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_health_response.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/file/test_delete_service.py`, `tests/mcp_servers/test_posture_gate_characterization.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/test_call_state_api.py`, `tests/mcp_servers/test_mcp_dispatch_concurrency.py`, `tests/mcp_servers/git/test_git_security_validation.py`, `tests/mcp_servers/git/test_git_models.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py`, `tests/mcp_servers/file/test_file_read_health_posture.py`, `tests/mcp_servers/file/test_file_write_health_posture.py`, `tests/mcp_servers/git/test_git_security.py`, `tests/mcp_servers/test_execution_context.py`, `tests/mcp_servers/file/test_file_health_posture.py`, `tests/mcp_servers/file/test_file_delete_health_posture.py`, `tests/mcp_servers/test_mcp_tool_validators.py`, `tests/mcp_servers/test_input_schema_source.py`, `tests/mcp_servers/test_catalog_capability_agreement.py`, `tests/mcp_servers/git/test_git_concurrency.py`, `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/test_bounded_fetch.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/mcp_servers/test_posture_gate_start_path.py`, `tests/mcp_servers/git/test_git_live_enforcement.py`, `tests/mcp_servers/git/test_git_health_posture.py`, `tests/mcp_servers/git/test_git_call_tool_validation.py` (descending error count) with annotations, narrowing, or `cast`; fix-then-remove the 12 malformed `type: ignore` comments and delete any suppression mypy reports as unused (add a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed); re-run mypy on each file after editing it (`REQ-001`, `REQ-002`, `REQ-005`)
2. **Phase 2: Package marker, gate collapse, and rule update**
   - [ ] Add the empty `tests/mcp_servers/__init__.py` (no code); replace the six `tests/mcp_servers/<sub>` entries with `tests/mcp_servers` in the four gate places: `pyproject.toml` `[tool.mypy] files`, `.github/workflows/ci.yml` mypy step, `tox.ini` typecheck env command, and the `mypy` gate definition paths in `tools/_validation_gate_toolchain.py`, keeping the explicit commands identical; update the quoted scope in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) to the parent path; the pre-commit hook entry stays unchanged (`REQ-002`, `REQ-003`)
   - [ ] Update `rules/toolchain.md` section 2: drop `tests/mcp_servers` from the backlog sentence, record the remaining-slice counts re-measured at implementation time, and show `tests/mcp_servers` as a parent path in section 2's quoted command lines; then `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and `uv run python tools/run_validation_gates.py drift` (`REQ-004`)
3. **Phase 3: Verification**
   - [ ] Run `uv run mypy --no-namespace-packages tests/mcp_servers` (expect clean, covering the whole directory including `conftest.py` and `lifespan_fixtures.py`), `uv run mypy --no-namespace-packages --no-incremental` (expect Success on the widened file set), `uv run pytest tests/mcp_servers/git tests/mcp_servers/file <the 14 top-level test files> -q`, the full suite with the marker present, and `uv run python tools/run_validation_gates.py`; no `scripts/` or deploy file changed, so no deploy step applies — the scripts-touching gate set is verified via `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`, which skips `diff-cover` per `rules/toolchain.md` section 7 when no `scripts/` file changed (`REQ-006`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| slice typing | Static check | `uv run mypy --no-namespace-packages tests/mcp_servers/git tests/mcp_servers/file <the 14 top-level test files>` | `Success: no issues found` | 206 errors in 34 files, 75 source files (measured 2026-12-25 at plan time) |
| parent-directory clash probe | Static check | `uv run mypy --no-namespace-packages <gate paths> tests/mcp_servers` with the marker present | No `Duplicate module named "conftest"` | probe today: without marker `Duplicate module named "conftest" (also at "tests/eventbus/conftest.py")`; with probe marker `Found 559 errors in 87 files (checked 912 source files)`, no clash (probe 2026-12-25 at plan time) |
| Bare gate command | Static check | `uv run mypy --no-namespace-packages --no-incremental` | `Success: no issues found` on the widened file set | `Success: no issues found in 698 source files` (2026-12-25) |
| slice suites | Unit | `uv run pytest tests/mcp_servers/git tests/mcp_servers/file <the 14 top-level test files> -q` | 2141 passed, 6 skipped, unchanged counts | 2141 passed, 6 skipped in 234.69 s (2026-12-25) |
| Whole suite with marker present | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt`; collection counts unchanged despite the new module identity | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run) |
| Gate parity | Static check | `uv run python tools/run_validation_gates.py drift` | All checkers mapped, hooks in parity | `OK: 55 rules/tool-gates.md checker(s) all mapped; pre-commit hooks in parity` (2026-12-25) |
| Doc sizes of the edited rule/skill files | Static check | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`; `--headroom rules/coding.md`; `--headroom skills/python-lint-typecheck/workflow.md` | No finding after the edits (quotes shrink) | headroom 4814 B / 12704 B / 2451 B (2026-12-25) |

## Risks
- **Risk**: the `tests/mcp_servers/__init__.py` marker changes pytest module identity for the whole tree and could break fixture resolution or collection in ways the subset probe missed → **Mitigation**: the marker is added only in Phase 2, immediately followed by the full-suite run in Phase 3 (UNK-01); the already-gated `tests/integration` directory (with its `__init__.py`) shows no collection or type issues in today's baselines; if the full run breaks, the marker decision is reported to the owner before any further gate edit.
- **Risk**: collapsing the six sub-entries into the parent silently pulls `conftest.py`, `lifespan_fixtures.py`, and any future support file into the gate → **Mitigation**: the two support files are verified type-clean at plan time (checked in Step 2); Phase 3 runs `uv run mypy --no-namespace-packages tests/mcp_servers` over the whole directory, which is exactly the widened gate check.
- **Risk**: this slice edits gate lines that the tmmcp001/tmmcp002 Plans also edit (it removes entries they add), so out-of-order implementation would conflict or leave stale entries → **Mitigation**: implement in the filing order — this slice lands after both sibling mcp slices (stated in `Assumptions`); re-read the gate lines before editing (the Issue states the same).
- **Risk**: counts drift between plan time and implementation (this slice already moved 205 → 206) → **Mitigation**: Phase 1's first action is a fresh re-measurement; the Requirement, not the count table, defines done.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Type-only fixes in the 34 test files | Completed | — | 20261226-110937 | Phase 1 |
| 2 | Package marker, gate collapse, and rule update | Completed | — | 20261226-110937 | Phase 2 |
| 3 | Verification runs | Completed | 20261226-111327 | 20261226-111327 | plan-level gate: all 42 procedure docs closed with per-doc proofs; tests/mcp_servers mypy 205 -> 0 (221 source files) and the mypy gate now covers the whole directory as a single entry in pyproject.toml, CI, tox and the gate toolchain; primary mypy Success (1144 source files); drift, skill-size, suppression and docs-consistency gates Pass; full suite green |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-001028_01_tests_mcp_servers_test_mdq_audit.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_02_tests_mcp_servers_file_test_file_write_mcp_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_03_tests_mcp_servers_git_test_git_write_postconditions.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_04_tests_mcp_servers_test_mcp_server_base.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_05_tests_mcp_servers_test_health_response.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_06_tests_mcp_servers_git_test_git_security_compliance.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_07_tests_mcp_servers_git_test_repository_state.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_08_tests_mcp_servers_file_test_delete_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_09_tests_mcp_servers_test_posture_gate_characterization.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_10_tests_mcp_servers_test_config_isolation_fail_closed.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_11_tests_mcp_servers_git_test_mcp_git.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_12_tests_mcp_servers_test_call_state_api.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_13_tests_mcp_servers_test_mcp_dispatch_concurrency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_14_tests_mcp_servers_git_test_git_security_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_15_tests_mcp_servers_git_test_git_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_16_tests_mcp_servers_git_test_git_service_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_17_tests_mcp_servers_file_test_file_delete_mcp_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_18_tests_mcp_servers_file_test_file_read_health_posture.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_19_tests_mcp_servers_file_test_file_write_health_posture.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_20_tests_mcp_servers_git_test_git_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_21_tests_mcp_servers_test_execution_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_22_tests_mcp_servers_file_test_file_health_posture.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_23_tests_mcp_servers_file_test_file_delete_health_posture.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_24_tests_mcp_servers_test_mcp_tool_validators.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_25_tests_mcp_servers_test_input_schema_source.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_26_tests_mcp_servers_test_catalog_capability_agreement.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_27_tests_mcp_servers_git_test_git_concurrency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_28_tests_mcp_servers_git_test_format_output.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_29_tests_mcp_servers_test_bounded_fetch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_30_tests_mcp_servers_test_mcp_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_31_tests_mcp_servers_test_posture_gate_start_path.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_32_tests_mcp_servers_git_test_git_live_enforcement.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_33_tests_mcp_servers_git_test_git_health_posture.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_34_tests_mcp_servers_git_test_git_call_tool_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001028_35_tests_mcp_servers___init__.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001028_36_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001028_37_.github_workflows_ci.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001028_38_tox.ini.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001028_39_tools__validation_gate_toolchain.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001028_40_rules_coding.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001028_41_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001028_42_rules_toolchain.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-203646_tmmcp003_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 22:09
- **Evidence revision**: 3c6e99f25f875ece78ca2edc1b9a5ac9243c6737 — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `tests/mcp_servers/test_mdq_audit.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/test_mcp_server_base.py`, `tests/mcp_servers/test_health_response.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/file/test_delete_service.py`, `tests/mcp_servers/test_posture_gate_characterization.py`, `tests/mcp_servers/test_config_isolation_fail_closed.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/test_call_state_api.py`, `tests/mcp_servers/test_mcp_dispatch_concurrency.py`, `tests/mcp_servers/git/test_git_security_validation.py`, `tests/mcp_servers/git/test_git_models.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/file/test_file_delete_mcp_service.py`, `tests/mcp_servers/file/test_file_read_health_posture.py`, `tests/mcp_servers/file/test_file_write_health_posture.py`, `tests/mcp_servers/git/test_git_security.py`, `tests/mcp_servers/test_execution_context.py`, `tests/mcp_servers/file/test_file_health_posture.py`, `tests/mcp_servers/file/test_file_delete_health_posture.py`, `tests/mcp_servers/test_mcp_tool_validators.py`, `tests/mcp_servers/test_input_schema_source.py`, `tests/mcp_servers/test_catalog_capability_agreement.py`, `tests/mcp_servers/git/test_git_concurrency.py`, `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/test_bounded_fetch.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/mcp_servers/test_posture_gate_start_path.py`, `tests/mcp_servers/git/test_git_live_enforcement.py`, `tests/mcp_servers/git/test_git_health_posture.py`, `tests/mcp_servers/git/test_git_call_tool_validation.py`, `tests/mcp_servers/__init__.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `rules/coding.md`, `skills/python-lint-typecheck/workflow.md`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_mdq_audit.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_mdq_audit.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_mdq_audit.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/file/test_file_write_mcp_service.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/file/test_file_write_mcp_service.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/file/test_file_write_mcp_service.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_git_write_postconditions.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_git_write_postconditions.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_git_write_postconditions.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_mcp_server_base.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_mcp_server_base.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_mcp_server_base.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_health_response.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_health_response.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_health_response.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_git_security_compliance.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_git_security_compliance.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_git_security_compliance.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_repository_state.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_repository_state.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_repository_state.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/file/test_delete_service.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/file/test_delete_service.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/file/test_delete_service.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_posture_gate_characterization.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_posture_gate_characterization.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_posture_gate_characterization.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_config_isolation_fail_closed.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_config_isolation_fail_closed.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_config_isolation_fail_closed.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_mcp_git.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_mcp_git.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_mcp_git.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_call_state_api.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_call_state_api.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_call_state_api.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_git_security_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_git_security_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_git_security_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_git_models.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_git_models.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_git_models.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_git_service_dispatch.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_git_service_dispatch.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_git_service_dispatch.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/file/test_file_delete_mcp_service.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/file/test_file_read_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/file/test_file_read_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/file/test_file_read_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/file/test_file_write_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/file/test_file_write_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/file/test_file_write_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_git_security.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_git_security.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_git_security.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_execution_context.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_execution_context.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_execution_context.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/file/test_file_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/file/test_file_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/file/test_file_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/file/test_file_delete_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/file/test_file_delete_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/file/test_file_delete_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_mcp_tool_validators.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_mcp_tool_validators.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_mcp_tool_validators.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_input_schema_source.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_input_schema_source.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_input_schema_source.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_catalog_capability_agreement.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_catalog_capability_agreement.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_catalog_capability_agreement.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_git_concurrency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_git_concurrency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_git_concurrency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_format_output.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_format_output.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_format_output.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_bounded_fetch.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_bounded_fetch.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_bounded_fetch.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_mcp_dispatch.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_mcp_dispatch.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_mcp_dispatch.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/test_posture_gate_start_path.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/test_posture_gate_start_path.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/test_posture_gate_start_path.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_git_live_enforcement.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_git_live_enforcement.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_git_live_enforcement.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_git_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_git_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_git_health_posture.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (206 errors while ungated; malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/git/test_git_call_tool_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/git/test_git_call_tool_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/git/test_git_call_tool_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; empty __init__.py; production typing reported, not made) | `tests/mcp_servers/__init__.py` | 2 | AC-1, AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the parent to the gate, identically; replace the six sub-entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tests/mcp_servers/__init__.py` | 2 | AC-1, AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the parent to the gate, identically; replace the six sub-entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `pyproject.toml` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the parent to the gate, identically; replace the six sub-entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `.github/workflows/ci.yml` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the parent to the gate, identically; replace the six sub-entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tox.ini` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the parent to the gate, identically; replace the six sub-entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tools/_validation_gate_toolchain.py` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the parent to the gate, identically; replace the six sub-entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `rules/coding.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the parent to the gate, identically; replace the six sub-entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `skills/python-lint-typecheck/workflow.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-004 | Required Changes (update rules/toolchain.md backlog and commands); Documentation Impact | `rules/toolchain.md` | 2, 3 | AC-5 | N/A | Explicit in issue |
| REQ-006 | Acceptance Criteria (full suite unchanged); Testing Expectations | N/A: verification only, no file row | 3 | AC-4 | pytest slice suites; full-suite run; run_validation_gates.py | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-001028 -->
