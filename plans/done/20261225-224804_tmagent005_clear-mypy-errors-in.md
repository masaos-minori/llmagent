## Goal
- Make the 19 named top-level files of `tests/agent` (group 4 of 4 in the tmagent split) mypy-clean with type-only edits, and — as the last of the five tmagent slices — replace the sub-package and per-file `tests/agent/...` entries the sibling slices added with the single `tests/agent` directory entry in the mypy gate, so CI sees new type errors across the whole agent test tree.

## Priority
Low

## Scope
- **In-Scope**: type-only fixes in the 19 named files; replacing the six sub-package entries (tmagent001) and the 45 named-file entries (tmagent002 to tmagent004) with `tests/agent` in the four gate places and updating the scope quotes in `rules/coding.md` and `skills/python-lint-typecheck/workflow.md`; updating the backlog paragraph and command lines in `rules/toolchain.md` section 2; verification runs (targeted mypy, targeted pytest, gates, one full-suite run).
- **Out-of-Scope**: the `tests/agent` files covered by tmagent001 to tmagent004 (their fixes land in their own slices; this Plan only re-measures them through the directory probe); `scripts/` production typing (a needed production typing change is reported, not made); mypy options other than `files`; the `pyright` run; the pre-commit hook entry (it runs the bare command reading `files` from `pyproject.toml` and is not to change until `NC-022` is decided).
- **Dependencies**: this slice implements after tmagent001 to tmagent004 (the Issue states it replaces their gate entries with the directory); implementation sequencing against the other backlog slices (same gate places) is recorded in `Assumptions`.

## Background
Source issue: `issues/20261225-203647_tmagent005_clear-mypy-errors-in.md` (tmagent005). Source Plan: `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md`, whose `REQ-002` decision (seven naming places, per-directory gate steps) this slice executes. This is the collapsing slice of the tmagent group, the tmmcp003 precedent: the last slice of a directory group replaces the group's individual gate entries with the single directory entry.

Verification update (re-verified in this cycle's Step 2 and the shared backlog re-measurement):

- The Issue's totals re-confirm exactly: `uv run mypy --no-namespace-packages` over the 19 named files reports 203 errors in 19 files (checked 19 source files) (measured 2026-12-25 at plan time). Codes: `arg-type` 89, `method-assign` 81 (74 of them in `tests/agent/test_startup_rollback.py`), `attr-defined` 15, `no-any-return` 8, `typeddict-item` 5, `syntax` 2 (malformed `type: ignore` in `tests/agent/test_tool_loop_guard.py` and `tests/agent/test_tool_runner.py`), `misc` 1, `return-value` 1, `assignment` 1. No `unused-ignore` errors are in this slice's scope (checked in Step 2). The Issue names 6 of the 19 files; the full breakdown is in the Implementation Target Files table.
- The collapse is coverage-safe: `uv run mypy --no-namespace-packages tests/agent` reports 1085 errors in 102 files (checked 203 source files) — exactly the sum of the five tmagent slices' re-measured counts (273 + 211 + 200 + 198 + 203 = 1085), so the 203 files the directory checks are covered by the five slices' file sets plus type-clean files (measured 2026-12-25 at plan time). `tests/agent` has no `conftest.py` and no `__init__.py` (checked in Step 2); the directory scan produced no duplicate-module refusal, so unlike `tests/mcp_servers` it needs no package marker.
- The simulated gate run with all frozen slices' paths plus `tests/agent` (with the `tests/mcp_servers/__init__.py` marker the mcp group's last slice adds present during the probe and removed after) reports `Found 2336 errors in 282 files (checked 1452 source files)` with no `Source file found twice` and no `Duplicate module named` (measured 2026-12-25 at plan time); 2336 equals the sum of the remaining slice counts (27 + 29 + 104 + 48 + 559 + 309 + 175 + 1085). After this slice and the remaining backlog slices are implemented, the gate holds 27 entries-equivalent of clean paths; only `tests/audit_store` (27), `tests/tools` (29) remain before the full test tree is gated.
- The four gate places are as the Issue describes: `pyproject.toml` `[tool.mypy] files` lists 8 entries today (`pyproject.toml:131-141`) plus the entries the earlier slices add; `.github/workflows/ci.yml:27` and `tox.ini:30` carry identical explicit-path commands; `tools/_validation_gate_toolchain.py:55-60` holds the `mypy` gate definition (checked in Step 2). The pre-commit mypy hook (`pass_filenames` false, `.pre-commit-config.yaml:18-24`) runs the bare `uv run mypy --no-namespace-packages --no-incremental`, which reads `files` from `pyproject.toml`, so it needs no edit and inherits the change (checked in Step 2).
- Scope-quoting places beyond the gate: `rules/coding.md:94` states the current scope, and `skills/python-lint-typecheck/workflow.md:38,43,55,173` quote the exact command (checked in Step 2). The source Plan testmypy001 (`REQ-002`) established that all seven naming places must state the scope identically; this Plan carries that requirement, so the Issue's "four places" is corrected to seven naming places throughout.
- Backlog cross-check: the Issue's corrected values re-measure as `tests/tools` 29 and `tests/integration` 48 (matching), but `tests/mcp_servers` 559 (Issue: 556) and `tests/agent` 1085 (Issue: 1096) (measured 2026-12-25 at plan time). The `rules/toolchain.md` edit therefore records the counts observed at implementation time, not this Plan's snapshot.
- Baselines: bare gate command `uv run mypy --no-namespace-packages --no-incremental` reports `Success: no issues found in 698 source files`; `uv run pytest` over the 19 named files reports 1022 passed in 16.38 s; `tools/run_validation_gates.py drift` reports 55 checkers mapped (all measured 2026-12-25 at plan time).

## Problem
New type errors in these test files are invisible to CI for all but the files already named, so they accumulate: 81 `method-assign` errors — 74 in `tests/agent/test_startup_rollback.py` alone — rebind startup methods on hand-built fakes, and 89 `arg-type` errors are call-site mismatches against the typed tool/policy APIs.

## Reason for Change
This slice finishes the `tests/agent` backlog; collapsing 51 individual entries into one directory entry both completes coverage of the directory (including the 62 currently-ungated type-clean files under `tests/agent`) and shrinks the gate quotations the earlier slices had to stretch toward their doc-size ceilings.

## Implementation Intent
Implement after tmagent001 to tmagent004. Re-measure the scope, fix the errors with annotations, narrowing and `cast` (types only, no behavior change), fix-then-remove the 2 malformed comments, then replace the six sub-package entries and the 45 named-file entries with `tests/agent` in the four gate places and the two scope-quoting files in one commit with the last fix, and update the backlog paragraph and command lines in `rules/toolchain.md`. Fix file by file, re-running mypy on the file after each edit. The Issue's note that planning may split a very large file but must not widen the scope is honored as implementation pacing: the 80-error file gets its own fix pass.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages tests/agent/test_startup_rollback.py tests/agent/test_tool_loop_guard.py tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_tool_policy_comprehensive.py tests/agent/test_tool_policy.py tests/agent/test_tool_approval_request_binding.py tests/agent/test_tool_runner.py tests/agent/test_tool_round_completion.py tests/agent/test_startup_validation.py tests/agent/test_tool_arg_validator.py tests/agent/test_tool_run_recorder.py tests/agent/test_tool_loop_guard_wiring.py tests/agent/test_tool_audit.py tests/agent/test_startup_reporter.py tests/agent/test_turn_path_write_offload.py tests/agent/test_tool_preparation.py tests/agent/test_tool_approval_preflight.py tests/agent/test_startup_component_init.py tests/agent/test_startup_prompt_setup.py` reports no error; every error in the 19 Background-listed files is fixed with annotations, narrowing, or `cast`; the 2 malformed `type: ignore` comments are removed after fixing the errors they sit on.
- `REQ-002`: No test behavior change: assertions, values, and fixtures stay as they are; a production typing change (`scripts/`) found necessary is reported as a finding, not made here.
- `REQ-003`: `tests/agent` joins the mypy scope as a single directory entry in the four gate places — `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py` — replacing the six `tests/agent/<sub>` entries (tmagent001) and the 45 named `tests/agent/<file>.py` entries (tmagent002 to tmagent004); the scope statements in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) name the directory instead (all seven naming places agree, testmypy001 `REQ-002` precedent); the bare `uv run mypy --no-namespace-packages --no-incremental` stays clean; the pre-commit hook entry is not changed.
- `REQ-004`: `rules/toolchain.md` section 2: the backlog paragraph drops `tests/agent` and lists the counts re-measured at implementation time for the remaining slices; section 2's command lines name `tests/agent` as a directory, matching the gate places.
- `REQ-005`: No `type: ignore` added without the justified `# type: ignore[code]  # — reason` form (`rules/coding.md`); fix the type instead wherever possible.
- `REQ-006`: The slice suite and the full suite results are unchanged from the plan-time baselines; `uv run python tools/run_validation_gates.py` is green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_startup_rollback.py` | Edit: type-only fixes | 80 errors (`method-assign` 74, `attr-defined` 6) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_loop_guard.py` | Edit: type-only fixes | 46 errors (`arg-type` 43, `typeddict-item` 2, `syntax` 1 (malformed `type: ignore`)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_startup_mcp_lifecycle.py` | Edit: type-only fixes | 16 errors (`attr-defined` 8, `method-assign` 7, `assignment` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_policy_comprehensive.py` | Edit: type-only fixes | 11 errors (`arg-type` 11) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_policy.py` | Edit: type-only fixes | 8 errors (`arg-type` 8) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_approval_request_binding.py` | Edit: type-only fixes | 7 errors (`arg-type` 6, `no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_runner.py` | Edit: type-only fixes | 7 errors (`arg-type` 5, `syntax` 1 (malformed `type: ignore`), `no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_round_completion.py` | Edit: type-only fixes | 7 errors (`arg-type` 6, `return-value` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_startup_validation.py` | Edit: type-only fixes | 4 errors (`arg-type` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_arg_validator.py` | Edit: type-only fixes | 3 errors (`misc` 1, `arg-type` 1, `no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_run_recorder.py` | Edit: type-only fixes | 3 errors (`arg-type` 2, `no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_loop_guard_wiring.py` | Edit: type-only fixes | 3 errors (`typeddict-item` 3) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_audit.py` | Edit: type-only fixes | 2 errors (`no-any-return` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_startup_reporter.py` | Edit: type-only fixes | 1 errors (`arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_turn_path_write_offload.py` | Edit: type-only fixes | 1 errors (`arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_preparation.py` | Edit: type-only fixes | 1 errors (`no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_tool_approval_preflight.py` | Edit: type-only fixes | 1 errors (`arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_startup_component_init.py` | Edit: type-only fixes | 1 errors (`attr-defined` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/test_startup_prompt_setup.py` | Edit: type-only fixes | 1 errors (`no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `pyproject.toml` | Edit: replace the six `tests/agent/<sub>` entries and the 45 named `tests/agent/<file>.py` entries added by tmagent001 to tmagent004 with the single `tests/agent` entry in `[tool.mypy] files` | the directory entry covers every file the sibling slices named individually and the rest of `tests/agent` | `REQ-003` / `AC-2` | `pyproject.toml:131-141`, 8 current entries plus the 51 sibling-slice entries added before implementation (checked in Step 2) | bare mypy run; `tests/tools/test_run_validation_gates.py` (gate-definition consumer) | Verified |
| `.github/workflows/ci.yml` | Edit: replace the 51 sibling-slice `tests/agent/...` paths with `tests/agent` in the mypy step | keep the CI command identical to the other gate places | `REQ-003` / `AC-2` | `ci.yml:27` explicit-path command (checked in Step 2) | CI mypy step; gate drift check | Verified |
| `tox.ini` | Edit: replace the 51 sibling-slice `tests/agent/...` paths with `tests/agent` | keep identical parity | `REQ-003` / `AC-2` | `tox.ini:30` (checked in Step 2) | tox typecheck env | Verified |
| `tools/_validation_gate_toolchain.py` | Edit: replace the 51 sibling-slice `tests/agent/...` paths with `tests/agent` in the mypy gate definition | the local gate orchestrator must run the same scope | `REQ-003` / `AC-2` | `mypy` gate definition at `:55-60` (checked in Step 2) | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/coding.md` | Edit: scope statement in Suppression governance | `:94` names the current gate scope verbatim and would go stale | `REQ-003` / `AC-2` | `rules/coding.md:94` quotes the current scope (checked in Step 2) | `check_skill_size.py --headroom rules/coding.md` | Verified |
| `skills/python-lint-typecheck/workflow.md` | Edit: quoted scope mentions and commands | `:38,43,55,173` quote the exact mypy command and would go stale | `REQ-003` / `AC-2` | `skills/python-lint-typecheck/workflow.md:38,43,55,173` (checked in Step 2) | `check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | Verified |
| `rules/toolchain.md` | Edit: backlog paragraph and section 2 command lines | the Issue requires the whole `tests/agent` backlog removed and the command lines to show `tests/agent` as a directory | `REQ-004` / `AC-5` | section 2 backlog line lists `tests/agent` 1096; command line at `:26` (checked in Step 2) | `tools/run_validation_gates.py drift` parity check; `check_skill_size.py --headroom rules/toolchain.md` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| the `scripts/agent/` modules imported by the 19 files (read-only) | their typed APIs drive the `arg-type` (89) and `attr-defined` (15) errors; production typing changes are out of scope and only reported | `REQ-001`, `REQ-002` |
| `tests/agent/test_startup_rollback.py` fake-object constructions (read-only context) | the 74 `method-assign` rebindings on hand-built startup fakes dominate the slice; their local annotations must satisfy every use site | `REQ-001`, `REQ-002` |
| `.pre-commit-config.yaml` | mypy hook runs the bare command (`:18-24`); confirms the hook needs no edit | `REQ-003` |
| `rules/coding.md` (Suppression governance) | the only allowed `type: ignore` justification form; governs the 2 suppression-debt errors this slice clears | `REQ-001`, `REQ-005` |
| `skills/python-lint-typecheck/workflow.md` | the fix-at-the-source workflow the implementation follows; quotes the scope at `:38,43,55,173` | `REQ-001`, `REQ-003` |
| `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md` | the source Plan whose decision this slice executes; its `REQ-002` fixes the seven-naming-places parity | `REQ-003`, `REQ-004` |
| `plans/20261225-220946_tmmcp003_clear-mypy-errors-in.md` | the Frozen collapsing-slice precedent this Plan follows (individual sibling entries collapsed into the parent directory entry) | `REQ-003`, `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run mypy --no-namespace-packages tests/agent/test_startup_component_init.py tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_reporter.py tests/agent/test_startup_rollback.py tests/agent/test_startup_validation.py tests/agent/test_tool_approval_preflight.py tests/agent/test_tool_approval_request_binding.py tests/agent/test_tool_arg_validator.py tests/agent/test_tool_audit.py tests/agent/test_tool_loop_guard.py tests/agent/test_tool_loop_guard_wiring.py tests/agent/test_tool_policy.py tests/agent/test_tool_policy_comprehensive.py tests/agent/test_tool_preparation.py tests/agent/test_tool_round_completion.py tests/agent/test_tool_run_recorder.py tests/agent/test_tool_runner.py tests/agent/test_turn_path_write_offload.py` prints `Success: no issues found`; the 2 malformed `type: ignore` comments are gone, and any suppression added in the scope is in the justified `# type: ignore[code]  # — reason` form.
- `AC-2` (`REQ-003`): `tests/agent` appears as a directory entry in the mypy path lists of `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`, with the six `tests/agent/<sub>` entries and the 45 named `tests/agent/<file>.py` entries removed; the scope statements of `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` name the directory (all seven naming places agree); the `ci.yml` and `tox.ini` commands are identical strings; `uv run mypy --no-namespace-packages --no-incremental` reports `Success`; `.pre-commit-config.yaml` shows no diff.
- `AC-3` (`REQ-002`, `REQ-005`): the diff touches only annotations, casts, narrowing expressions, and deleted/justified suppression comments — no changed assertion, fixture, stub class behavior, or stubbing behavior; `uv run pytest tests/agent/test_startup_component_init.py tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_reporter.py tests/agent/test_startup_rollback.py tests/agent/test_startup_validation.py tests/agent/test_tool_approval_preflight.py tests/agent/test_tool_approval_request_binding.py tests/agent/test_tool_arg_validator.py tests/agent/test_tool_audit.py tests/agent/test_tool_loop_guard.py tests/agent/test_tool_loop_guard_wiring.py tests/agent/test_tool_policy.py tests/agent/test_tool_policy_comprehensive.py tests/agent/test_tool_preparation.py tests/agent/test_tool_round_completion.py tests/agent/test_tool_run_recorder.py tests/agent/test_tool_runner.py tests/agent/test_turn_path_write_offload.py -q` still reports 1022 passed.
- `AC-4` (`REQ-006`): the full-suite result matches the plan-time baseline (no new failure) and `uv run python tools/run_validation_gates.py` exits 0.
- `AC-5` (`REQ-004`): `rules/toolchain.md` section 2 no longer lists `tests/agent` in the backlog, quotes the command with `tests/agent` as a directory, and records the re-measured remaining-slice counts; `check_skill_size.py --headroom rules/toolchain.md` and `run_validation_gates.py drift` pass.

## Tests
- `REQ-001`, `REQ-006`: the existing slice suite (1022 passed) is the behavior-preservation check — it must pass with the same counts before and after. The mypy runs are the correctness check for the type edits (no new test modules: the design adds no runtime branch).
- `REQ-003`: `tests/tools/test_run_validation_gates.py` pins the gate-definition shape and must keep passing with the directory entry; the drift checker verifies `rules/tool-gates.md`/hook parity.

## Documentation Impact
No `docs/*.md` behavioral document changes. The rule/skill files that quote the mypy scope — `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` — are updated as target rows under `REQ-003` (the testmypy001 precedent: all seven naming places agree), alongside `rules/toolchain.md` section 2 under `REQ-004`. The collapse shortens those quotes (51 paths become one directory), recovering the headroom the earlier tmagent slices stretched. `tools/TOOL_DESCRIPTIONS.md` quotes the generic `mypy --no-namespace-packages` flag of `run_refactor_validation.py` but not the gate scope paths (checked with grep in Step 2), so the tool registry is unaffected.

## Assumptions
- Sibling slices: this Plan implements after tmagent001 to tmagent004 (the Issue states it replaces their gate entries) and after tmmcp003 (whose `tests/mcp_servers/__init__.py` marker the full-scope probe needs). The other backlog Issues (tmrag001, tmshared001 are frozen; only `tests/audit_store` and `tests/tools` backlog counts remain) touch the same gate places; the frozen Plans assume filing-order sequential implementation, and each slice's `rules/toolchain.md` edit re-measures the remaining backlog at its own implementation time, so per-Plan count tables need not stay mutually in sync.
- Gate overlap judgment (Step 8b, taken after freezing): the seven naming places also appear in the target tables of the Frozen Plans toolcov002 (section 7 only), tmaudit001, tmtools001, tmdb001, tmintg001, tmmcp001, tmmcp002, tmmcp003, tmrag001, tmshared001, tmagent001, tmagent002, tmagent003, and tmagent004. Judged compatible / sequencing-only, with one explicit ordering: tmagent001 to tmagent004 append their entries, then this slice collapses them into `tests/agent` (the tmmcp003 pattern). The collapse removes the per-file quoting pressure on `skills/python-lint-typecheck/workflow.md` noted in the frozen tmagent002 Plan; the implementation re-measures `check_skill_size.py --headroom` at each step.
- `tests/agent` needs no package or conftest work for the directory entry: the directory scan reports no duplicate module names without any `__init__.py` (checked in Step 2), unlike `tests/mcp_servers`, which needs the marker its last mcp slice adds before its parent entry lands.
- The collapse relies on the measured identity `tests/agent` total (1085) = sum of the five slices' re-measured counts (273 + 211 + 200 + 198 + 203): every file the siblings named is inside the directory, and the directory adds only type-clean files today. If implementation shows drift making some sibling file dirty beyond its slice's Requirement, that slice's Requirement (not this Plan) owns fixing it; the gate entry stays.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the 74 `method-assign` errors in `tests/agent/test_startup_rollback.py` are one repeated rebinding pattern (fixable with a single annotated startup fake protocol) or many independent sites (a long fix pass) | The error sites were only code-counted at plan time | Phase 1 fixes the file in one pass with per-edit re-measurement; if the shapes repeat, a local typed helper is added inside the test file only | False |
| UNK-02 | Whether the 62 currently-type-clean `tests/agent` files not named by any slice stay clean between plan time and this slice's Phase 2 (the directory entry gates them for the first time) | They were never gated; only the plan-time directory scan (1085 = sum of slices) shows them clean today | Phase 3 runs `uv run mypy --no-namespace-packages tests/agent`; if a never-gated file reports errors at implementation time, they are fixed with types under `REQ-001`'s method (the slice's scope is the whole directory at that point) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_startup_rollback.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_loop_guard.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify | Low: type-only edits, one test module | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_policy_comprehensive.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_policy.py` | Modify | Low: type-only edits, one test module | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_approval_request_binding.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low: type-only edits, one test module | 19 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_round_completion.py` | Modify | Low: type-only edits, one test module | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_validation.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_arg_validator.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_run_recorder.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_audit.py` | Modify | Low: type-only edits, one test module | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_reporter.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_turn_path_write_offload.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_preparation.py` | Modify | Low: type-only edits, one test module | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_approval_preflight.py` | Modify | Low: type-only edits, one test module | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_component_init.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_prompt_setup.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `pyproject.toml` | Modify | Medium: widens mypy scope for CI, tox, pre-commit, and the gate orchestrator | 17 | High (96% single author) | not applicable (not rsynced) |
| `.github/workflows/ci.yml` | Modify | Medium: widens the CI mypy step | 5 | High (100% single author) | not applicable (not rsynced) |
| `tox.ini` | Modify | Low: widens the typecheck env command | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: widens the local mypy gate definition | 3 | High (100% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low: scope sentence update only | 10 | High (97% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low: quoted command updates only | 7 | High (94% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low: section 2 backlog and command text only | 25 | High (99% single author) | not applicable (not rsynced) |

## Design
- Classification: Path B (26 target files; CI and gate configuration change), the same shape as tmmcp003: the collapsing last slice of a directory group.
- Architecture: two independent layers. Layer 1, the 19 test files: fix each reported error at its use site with annotations, narrowing, or `cast`. Dominant families: `method-assign` (81; 74 of them in `tests/agent/test_startup_rollback.py` — annotate the receiving startup fakes with a typed protocol or `cast` at each rebinding), `arg-type` (89, call-site shapes into `scripts/agent/` tool/policy APIs), then `attr-defined` 15, `no-any-return` 8, `typeddict-item` 5, 2 malformed `type: ignore` comments fixed-then-removed, singles. Layer 2, the 4 gate places plus the two scope-quoting files plus `rules/toolchain.md`: replace the 51 sibling entries with `tests/agent` in one edit per place, keeping all quoted commands byte-identical (testmypy001 `REQ-002` seven-naming-places parity); the collapse shrinks each quoted command by ~1.4 KB of paths; the pre-commit hook stays untouched (`pass_filenames` false, `.pre-commit-config.yaml:18-24`), checked in Step 2). No `scripts/` production file gains code.
- Dependency graph (Step 5): the 19 files import `scripts/agent/` modules whose typed APIs drive the errors (read-only context); `tests/agent` has no conftest of its own and the parent `tests/conftest.py` is already gated; the gate-config chain (`pyproject.toml` `files` → bare command → hook; `ci.yml`/`tox.ini`/gate-definition parity via `tools/run_validation_gates.py drift`; `rules/toolchain.md:26,32` command quotes; `rules/coding.md:94` and `skills/python-lint-typecheck/workflow.md:38,43,55,173` scope quotes) is identical to the one mapped in the thirteen preceding slice Plans; `rules/tool-gates.md` carries no mypy scope text (grep at plan time), so it needs no edit.
- Order: fix all 19 files to a clean run over the slice first (Phase 1, descending error count; the 80-error file in its own pass per UNK-01), then swap the 51 entries for the directory entry (Phase 2) — widening the gate before the files are clean would red CI; implement the whole Plan after tmagent001 to tmagent004 land (the Issue's instruction), so the entries being removed are actually present.
- Historical analysis (Step 5): the slice measured 203 errors unchanged between Issue filing and plan time; the directory total re-measured 1096 → 1085 across the day (the drift the sibling Issues record). `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` for the target rows. The thirteen earlier Plans in this cycle, and tmmcp003 in particular, are the shape precedents.
- Predictable fallout check (results):
  - Simulated full-slice gate probe (run at plan time): all frozen slices' paths + `tests/agent` → `Found 2336 errors in 282 files (checked 1452 source files)`, no duplicate module names (checked in Step 2); 2336 matches the sum of remaining backlog counts exactly.
  - Directory-scan coverage identity: 1085 = 273 + 211 + 200 + 198 + 203, and the scan checked 203 source files against the 141 files the five slices name — the 62 extra files are clean today (checked in Step 2).
  - `rules/tool-gates.md`: no mypy Run cell to sync (grep at plan time); `tools/run_validation_gates.py drift` currently reports 55 checkers mapped, hooks in parity.
  - Doc sizes: `check_skill_size.py --headroom` at plan time — `rules/toolchain.md` 4814 B, `rules/coding.md` 12704 B, `skills/python-lint-typecheck/workflow.md` 2451 B headroom; this slice's quote edits shrink the commands (51 paths to one), recovering headroom the frozen tmagent002 Plan flagged as tight.
  - Known-failure baseline: the plan changes no assertions, so `tools/known_test_failures_baseline.txt` entries are unaffected; the slice baseline is 1022 passed (measured at plan time).
- Operational dependency inspection: N/A — no dependency additions; type-only edits use existing imports.

## Implementation steps
1. **Phase 1: Type-only fixes in the 19 test files**
   - [ ] Fix each error in `tests/agent/test_startup_rollback.py`, `tests/agent/test_tool_loop_guard.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_tool_policy_comprehensive.py`, `tests/agent/test_tool_policy.py`, `tests/agent/test_tool_approval_request_binding.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_startup_validation.py`, `tests/agent/test_tool_arg_validator.py`, `tests/agent/test_tool_run_recorder.py`, `tests/agent/test_tool_loop_guard_wiring.py`, `tests/agent/test_tool_audit.py`, `tests/agent/test_startup_reporter.py`, `tests/agent/test_turn_path_write_offload.py`, `tests/agent/test_tool_preparation.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_startup_component_init.py`, `tests/agent/test_startup_prompt_setup.py` (descending error count) with annotations, narrowing, or `cast`; fix-then-remove the 2 malformed `type: ignore` comments, and delete any suppression mypy reports as unused (add a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed); re-run mypy on each file after editing it (`REQ-001`, `REQ-002`, `REQ-005`)
2. **Phase 2: Gate entry collapse and rule update**
   - [ ] Replace the six `tests/agent/<sub>` entries (tmagent001) and the 45 named `tests/agent/<file>.py` entries (tmagent002 to tmagent004) with the single `tests/agent` entry in the four gate places: `pyproject.toml` `[tool.mypy] files`, `.github/workflows/ci.yml` mypy step, `tox.ini` typecheck env command, and the `mypy` gate definition paths in `tools/_validation_gate_toolchain.py`, keeping the explicit commands identical; update the quoted scope in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) to match; the pre-commit hook entry stays unchanged (`REQ-003`)
   - [ ] Update `rules/toolchain.md` section 2: drop `tests/agent` from the backlog sentence, record the remaining-slice counts re-measured at implementation time, and show `tests/agent` as a directory in section 2's quoted command lines; then `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and `uv run python tools/run_validation_gates.py drift` (`REQ-004`)
3. **Phase 3: Verification**
   - [ ] Run `uv run mypy --no-namespace-packages tests/agent` (expect clean across the whole directory, per UNK-02 fixing any never-gated file that turns out dirty), `uv run mypy --no-namespace-packages --no-incremental` (expect Success on the widened file set), `uv run pytest tests/agent -q`, `uv run python tools/run_validation_gates.py`, and the full suite; no `scripts/` or deploy file changed, so no deploy step applies — the scripts-touching gate set is verified via `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`, which skips `diff-cover` per `rules/toolchain.md` section 7 when no `scripts/` file changed (`REQ-006`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| slice typing | Static check | `uv run mypy --no-namespace-packages` over the 19 named files | `Success: no issues found` | 203 errors in 19 files, 19 source files (measured 2026-12-25 at plan time) |
| directory typing | Static check | `uv run mypy --no-namespace-packages tests/agent` | `Success: no issues found` once all five tmagent slices are implemented (per UNK-02, fix any never-gated file that turns out dirty with types) | 1085 errors in 102 files, 203 source files — exactly the sum of the five slices (measured 2026-12-25 at plan time) |
| Full-slice gate probe | Static check | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/audit_store tests/tools tests/db tests/integration tests/mcp_servers tests/rag tests/shared tests/agent` (with the mcp marker present) | No `Source file found twice` / `Duplicate module named`; only backlog errors before Phase 1 | probe today: 2336 errors in 282 files, 1452 source files, no clash (probe 2026-12-25 at plan time) |
| Bare gate command | Static check | `uv run mypy --no-namespace-packages --no-incremental` | `Success: no issues found` on the widened file set | `Success: no issues found in 698 source files` (2026-12-25) |
| slice suite | Unit | `uv run pytest` over the 19 named files `-q` | 1022 passed, unchanged counts | 1022 passed in 16.38 s (2026-12-25) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run) |
| Gate parity | Static check | `uv run python tools/run_validation_gates.py drift` | All checkers mapped, hooks in parity | `OK: 55 rules/tool-gates.md checker(s) all mapped; pre-commit hooks in parity` (2026-12-25) |
| Doc sizes of the edited rule/skill files | Static check | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`; `--headroom rules/coding.md`; `--headroom skills/python-lint-typecheck/workflow.md` | No finding after the edits (the collapse shrinks the quotes) | headroom 4814 B / 12704 B / 2451 B (2026-12-25) |

## Risks
- **Risk**: `tests/agent/test_startup_rollback.py` (80 errors, 74 of them `method-assign`) is large enough that a fix pass could take many edits and accidentally touch stub behavior → **Mitigation**: fix it in its own pass with per-edit mypy re-measurement and re-run its module tests after each batch of edits (UNK-01); the slice suite run is the behavior check.
- **Risk**: the directory entry gates 62 files no slice ever measured as a gated unit; one of them could be dirty at implementation time and block `AC-2`'s clean bare run → **Mitigation**: UNK-02's path — Phase 3 runs `uv run mypy --no-namespace-packages tests/agent` before declaring done and fixes any newly visible errors with types under the same Requirement.
- **Risk**: the collapse edits depend on the sibling slices' entries being present in the gate lines; implementing this slice out of order would find nothing to remove and leave duplicated coverage → **Mitigation**: the Issue states this slice implements last of the five; the Plan's `Assumptions` record the order, and Step 2's first action is re-reading the current gate lines (the Issue's one-at-a-time instruction).
- **Risk**: counts drift between plan time and implementation (the `tests/agent` total moved 1096 → 1085 within one day) → **Mitigation**: Phase 1's first action is a fresh re-measurement; the Requirement, not the count table, defines done.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Type-only fixes in the 19 test files | Completed | — | 20261226-182215 | Phase 1 |
| 2 | Gate entry collapse and rule update | Completed | — | 20261226-182215 | Phase 2 |
| 3 | Verification runs | Completed | 20261226-182215 | 20261226-182215 | plan-level gate: all 26 procedure docs closed with per-doc proofs; the 19 named tests/agent top-level files went mypy 198 -> 0; the six sub-package entries and the 45 named-file entries were replaced by the single tests/agent directory entry in pyproject.toml, CI, tox and the gate toolchain; the seven naming places agree (coding.md and toolchain.md name the tests/agent directory in the quoted scope list and command, workflow.md names it in both quoted scope lists); the toolchain backlog is closed (no open test-directory backlog as of 2026-12-26); primary mypy Success (1480 source files); gate-entry injection probe: an injected error in the newly gated tests/agent/test_tool_audit.py is reported by the bare CI mypy command (Found 1 error) and disappears when removed (Success); drift, skill-size, suppression and docs-consistency gates Pass; the REQ-006 scripts-gate set reduces to the pytest gate (no scripts/ file changed, diff-cover skipped per rules/toolchain.md section 7) and the end-of-batch full suite run covers it; full suite green 21164 passed 12 skipped, equal to the standing baseline |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-003317_01_tests_agent_test_startup_rollback.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_02_tests_agent_test_tool_loop_guard.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_03_tests_agent_test_startup_mcp_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_04_tests_agent_test_tool_policy_comprehensive.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_05_tests_agent_test_tool_policy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_06_tests_agent_test_tool_approval_request_binding.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_07_tests_agent_test_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_08_tests_agent_test_tool_round_completion.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_09_tests_agent_test_startup_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_10_tests_agent_test_tool_arg_validator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_11_tests_agent_test_tool_run_recorder.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_12_tests_agent_test_tool_loop_guard_wiring.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_13_tests_agent_test_tool_audit.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_14_tests_agent_test_startup_reporter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_15_tests_agent_test_turn_path_write_offload.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_16_tests_agent_test_tool_preparation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_17_tests_agent_test_tool_approval_preflight.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_18_tests_agent_test_startup_component_init.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_19_tests_agent_test_startup_prompt_setup.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-003317_20_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-003317_21_.github_workflows_ci.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-003317_22_tox.ini.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-003317_23_tools__validation_gate_toolchain.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-003317_24_rules_coding.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-003317_25_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-003317_26_rules_toolchain.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-203647_tmagent005_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 22:48
- **Evidence revision**: 0cd93c43f8038458ee30f1db7f560d5f2c49370f — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `tests/agent/test_startup_rollback.py`, `tests/agent/test_tool_loop_guard.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_tool_policy_comprehensive.py`, `tests/agent/test_tool_policy.py`, `tests/agent/test_tool_approval_request_binding.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_tool_round_completion.py`, `tests/agent/test_startup_validation.py`, `tests/agent/test_tool_arg_validator.py`, `tests/agent/test_tool_run_recorder.py`, `tests/agent/test_tool_loop_guard_wiring.py`, `tests/agent/test_tool_audit.py`, `tests/agent/test_startup_reporter.py`, `tests/agent/test_turn_path_write_offload.py`, `tests/agent/test_tool_preparation.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_startup_component_init.py`, `tests/agent/test_startup_prompt_setup.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `rules/coding.md`, `skills/python-lint-typecheck/workflow.md`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_startup_rollback.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_startup_rollback.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_startup_rollback.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_loop_guard.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_loop_guard.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_loop_guard.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_startup_mcp_lifecycle.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_startup_mcp_lifecycle.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_startup_mcp_lifecycle.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_policy_comprehensive.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_policy_comprehensive.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_policy_comprehensive.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_policy.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_policy.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_policy.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_approval_request_binding.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_approval_request_binding.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_approval_request_binding.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_runner.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_runner.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_runner.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_round_completion.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_round_completion.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_round_completion.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_startup_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_startup_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_startup_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_arg_validator.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_arg_validator.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_arg_validator.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_run_recorder.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_run_recorder.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_run_recorder.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_loop_guard_wiring.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_loop_guard_wiring.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_loop_guard_wiring.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_audit.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_audit.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_audit.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_startup_reporter.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_startup_reporter.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_startup_reporter.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_turn_path_write_offload.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_turn_path_write_offload.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_turn_path_write_offload.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_preparation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_preparation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_preparation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_tool_approval_preflight.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_tool_approval_preflight.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_tool_approval_preflight.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_startup_component_init.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_startup_component_init.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_startup_component_init.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (203 errors while ungated; method-rebinding and call-site debt); Required Changes (fix with types only; malformed ignores removed) | `tests/agent/test_startup_prompt_setup.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/agent/test_startup_prompt_setup.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/test_startup_prompt_setup.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add tests/agent as a whole, replacing the sibling entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `pyproject.toml` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add tests/agent as a whole, replacing the sibling entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `.github/workflows/ci.yml` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add tests/agent as a whole, replacing the sibling entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tox.ini` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add tests/agent as a whole, replacing the sibling entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tools/_validation_gate_toolchain.py` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add tests/agent as a whole, replacing the sibling entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `rules/coding.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add tests/agent as a whole, replacing the sibling entries); Acceptance Criteria (gate places agree); Background correction to seven naming places | `skills/python-lint-typecheck/workflow.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-004 | Required Changes (update rules/toolchain.md backlog and commands); Documentation Impact | `rules/toolchain.md` | 2, 3 | AC-5 | N/A | Explicit in issue |
| REQ-006 | Acceptance Criteria (full suite unchanged); Testing Expectations | N/A: verification only, no file row | 3 | AC-4 | pytest tests/agent; full-suite run; run_validation_gates.py | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-003317 -->
