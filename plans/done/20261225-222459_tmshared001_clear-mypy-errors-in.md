## Goal
- Make `tests/shared` mypy-clean with type-only edits and add the directory to the mypy gate, so CI sees new type errors in these test files.

## Priority
Low

## Scope
- **In-Scope**: type-only fixes in the 32 `tests/shared` test files that currently report errors; adding `tests/shared` to the mypy command in the four gate places and updating the scope quotes in `rules/coding.md` and `skills/python-lint-typecheck/workflow.md`; updating the backlog paragraph and command lines in `rules/toolchain.md` section 2; verification runs (targeted mypy, targeted pytest, gates, one full-suite run).
- **Out-of-Scope**: the `scripts/shared/` production typing (a needed production typing change is reported, not made); mypy options other than `files`; the `pyright` run; the pre-commit hook entry (it runs the bare command reading `files` from `pyproject.toml` and is not to change until `NC-022` is decided).
- **Dependencies**: N/A: none at plan time; implementation sequencing against the sibling backlog slices (they edit the same gate places and scope-quoting files) is recorded in `Assumptions`.

## Background
Source issue: `issues/20261225-203646_tmshared001_clear-mypy-errors-in.md` (tmshared001). Source Plan: `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md`, whose `REQ-002` decision (seven naming places, per-directory gate steps) this slice executes.

Verification update (re-verified in this cycle's Step 2 and the shared backlog re-measurement):

- The Issue's totals re-confirm exactly: `uv run mypy --no-namespace-packages tests/shared` reports 175 errors in 32 files (checked 69 source files) (measured 2026-12-25 at plan time). Codes: `arg-type` 71, `unused-ignore` 31, `method-assign` 18, `index` 14, `syntax` 11, `attr-defined` 8, `list-item` 5, `union-attr` 5, `misc` 4, `typeddict-item` 2, `func-returns-value` 2, `var-annotated` 2, `call-arg` 1, `no-any-return` 1. Suppression debt is a third of this slice: 31 `unused-ignore` errors (concentrated in `tests/shared/test_tool_transport_invoker.py` at 16 and `tests/shared/test_logger.py` at 4) plus 11 malformed `type: ignore` comments (7 in `tests/shared/test_tool_executor.py`) (checked in Step 2). The Issue names 6 of the 32 files; the full 32-file breakdown is in the Implementation Target Files table.
- No package or conftest work is needed: `tests/shared` has no `conftest.py` and no `__init__.py` (checked in Step 2). The simulated gate run with all frozen slices' paths plus `tests/shared` — `scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/audit_store tests/tools tests/db tests/integration tests/mcp_servers tests/rag tests/shared`, with the `tests/mcp_servers/__init__.py` marker the last mcp slice adds present during the probe and removed after — reports `Found 1251 errors in 180 files (checked 1249 source files)` with no `Source file found twice` and no `Duplicate module named` (measured 2026-12-25 at plan time); 1251 equals the sum of the remaining slice counts (27 + 29 + 104 + 48 + 559 + 309 + 175).
- The four gate places are as the Issue describes: `pyproject.toml` `[tool.mypy] files` lists 8 entries (`pyproject.toml:131-141`); `.github/workflows/ci.yml:27` and `tox.ini:30` carry identical explicit-path commands; `tools/_validation_gate_toolchain.py:55-60` holds the `mypy` gate definition (checked in Step 2). The pre-commit mypy hook (`pass_filenames` false, `.pre-commit-config.yaml:18-24`) runs the bare `uv run mypy --no-namespace-packages --no-incremental`, which reads `files` from `pyproject.toml`, so it needs no edit and inherits the addition (checked in Step 2).
- Scope-quoting places beyond the gate: `rules/coding.md:94` states the current scope, and `skills/python-lint-typecheck/workflow.md:38,43,55,173` quote the exact command (checked in Step 2). The source Plan testmypy001 (`REQ-002`) established that all seven naming places must state the scope identically; this Plan carries that requirement, so the Issue's "four places" is corrected to seven naming places throughout.
- Backlog cross-check: the Issue's corrected values re-measure as `tests/tools` 29 and `tests/integration` 48 (matching), but `tests/mcp_servers` 559 (Issue: 556) and `tests/agent` 1085 (Issue: 1096) (measured 2026-12-25 at plan time). The `rules/toolchain.md` edit therefore records the counts observed at implementation time, not this Plan's snapshot.
- Baselines: bare gate command `uv run mypy --no-namespace-packages --no-incremental` reports `Success: no issues found in 698 source files`; `uv run pytest tests/shared -q` reports 2088 passed in 19.84 s; `tools/run_validation_gates.py drift` reports 55 checkers mapped (all measured 2026-12-25 at plan time).

## Problem
New type errors in these test files are invisible to CI, so they accumulate. The 31 `unused-ignore` errors show the suppression governance is already violated in plain view of `warn_unused_ignores` — they only stay hidden because the directory is outside the gate.

## Reason for Change
The cost of enabling the gate grows with the number of hidden errors, and each slice is small enough to review and to revert on its own.

## Implementation Intent
Re-measure the scope, fix the errors with annotations, narrowing and `cast` (types only, no behavior change), delete the 31 unused suppressions and fix-then-remove the 11 malformed comments, then add `tests/shared` to the four gate places and the two scope-quoting files in one commit with the last fix, and update the backlog paragraph and command lines in `rules/toolchain.md`. Fix file by file, re-running mypy on the file after each edit. The Issue's note that planning may split a very large file but must not widen the scope is honored as implementation pacing: no file here exceeds 22 errors, so per-file passes suffice.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages tests/shared` reports no error; every error in the 32 Background-listed files is fixed with annotations, narrowing, or `cast`; the 31 `unused-ignore` suppressions are deleted and the 11 malformed `type: ignore` comments are removed after fixing the errors they sit on.
- `REQ-002`: No test behavior change: assertions, values, and fixtures stay as they are; a production typing change (`scripts/shared/`) found necessary is reported as a finding, not made here.
- `REQ-003`: `tests/shared` joins the mypy command identically in the four gate places — `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`; the scope statements in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) name it too, so all seven naming places agree (testmypy001 `REQ-002` precedent); the bare `uv run mypy --no-namespace-packages --no-incremental` stays clean; the pre-commit hook entry is not changed.
- `REQ-004`: `rules/toolchain.md` section 2: the backlog paragraph drops `tests/shared` and lists the counts re-measured at implementation time for the remaining slices; section 2's command lines name `tests/shared`, matching the gate places.
- `REQ-005`: No `type: ignore` added without the justified `# type: ignore[code]  # — reason` form (`rules/coding.md`); fix the type instead wherever possible.
- `REQ-006`: The `tests/shared` suite and the full suite results are unchanged from the plan-time baselines; `uv run python tools/run_validation_gates.py` is green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/shared/test_runtime_tool.py` | Edit: type-only fixes | 22 errors (`arg-type` 22) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_llm_sse_helpers.py` | Edit: type-only fixes | 21 errors (`arg-type` 10, `index` 10, `typeddict-item` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_tool_transport_invoker.py` | Edit: type-only fixes | 21 errors (`unused-ignore` 16 (stale suppressions to delete), `union-attr` 5) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_http_transport.py` | Edit: type-only fixes | 17 errors (`method-assign` 16, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_tool_executor.py` | Edit: type-only fixes | 15 errors (`syntax` 7 (malformed `type: ignore`), `arg-type` 4, `method-assign` 2, `unused-ignore` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_mcp_config.py` | Edit: type-only fixes | 9 errors (`arg-type` 8, `attr-defined` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_token_counter.py` | Edit: type-only fixes | 5 errors (`list-item` 4, `typeddict-item` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_llm_stream_exit_contract.py` | Edit: type-only fixes | 5 errors (`arg-type` 5) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_llm_sse_stream.py` | Edit: type-only fixes | 5 errors (`var-annotated` 2, `arg-type` 2, `unused-ignore` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_transport_dto.py` | Edit: type-only fixes | 4 errors (`syntax` 2 (malformed `type: ignore`), `misc` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_route_resolver.py` | Edit: type-only fixes | 4 errors (`attr-defined` 3, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_logger.py` | Edit: type-only fixes | 4 errors (`unused-ignore` 4 (stale suppressions to delete)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_config_loader.py` | Edit: type-only fixes | 4 errors (`arg-type` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_llm_hot_config.py` | Edit: type-only fixes | 3 errors (`attr-defined` 3) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_runtime_tool_registry.py` | Edit: type-only fixes | 3 errors (`arg-type` 2, `index` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_repo_identity.py` | Edit: type-only fixes | 3 errors (`arg-type` 3) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_security_startup_flow.py` | Edit: type-only fixes | 3 errors (`arg-type` 3) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_mcp_config_validation.py` | Edit: type-only fixes | 3 errors (`unused-ignore` 3 (stale suppressions to delete)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_llm_reconnect.py` | Edit: type-only fixes | 3 errors (`unused-ignore` 3 (stale suppressions to delete)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_tool_executor_routing.py` | Edit: type-only fixes | 3 errors (`arg-type` 2, `call-arg` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_mcp_health_contract.py` | Edit: type-only fixes | 2 errors (`index` 1, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_component_mandatoriness.py` | Edit: type-only fixes | 2 errors (`syntax` 1 (malformed `type: ignore`), `index` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_json_utils.py` | Edit: type-only fixes | 2 errors (`syntax` 1 (malformed `type: ignore`), `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_chat_template.py` | Edit: type-only fixes | 2 errors (`list-item` 1, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_tool_transport_invoker_merge.py` | Edit: type-only fixes | 2 errors (`unused-ignore` 2 (stale suppressions to delete)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_rag_tools_consistency.py` | Edit: type-only fixes | 2 errors (`no-any-return` 1, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_security_result_dto.py` | Edit: type-only fixes | 1 errors (`func-returns-value` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_security_posture_contract.py` | Edit: type-only fixes | 1 errors (`index` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_runtime_paths.py` | Edit: type-only fixes | 1 errors (`misc` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_otel_tracer.py` | Edit: type-only fixes | 1 errors (`func-returns-value` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_execution_mode.py` | Edit: type-only fixes | 1 errors (`attr-defined` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/shared/test_config_field_types.py` | Edit: type-only fixes | 1 errors (`misc` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `pyproject.toml` | Edit: add `tests/shared` to `[tool.mypy] files` | the gate entry makes the slice's type checks run in CI | `REQ-003` / `AC-2` | `pyproject.toml:131-141`, 8 current entries (checked in Step 2) | bare mypy run; `tests/tools/test_run_validation_gates.py` (gate-definition consumer) | Verified |
| `.github/workflows/ci.yml` | Edit: add `tests/shared` to the mypy step paths | keep the CI command identical to the other gate places | `REQ-003` / `AC-2` | `ci.yml:27` explicit-path command (checked in Step 2) | CI mypy step; gate drift check | Verified |
| `tox.ini` | Edit: add `tests/shared` to the typecheck env command | keep identical parity | `REQ-003` / `AC-2` | `tox.ini:30` (checked in Step 2) | tox typecheck env | Verified |
| `tools/_validation_gate_toolchain.py` | Edit: add `tests/shared` to the mypy gate definition paths | the local gate orchestrator must run the same scope | `REQ-003` / `AC-2` | `mypy` gate definition at `:55-60` (checked in Step 2) | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/coding.md` | Edit: scope statement in Suppression governance | `:94` names the current gate scope verbatim and would go stale | `REQ-003` / `AC-2` | `rules/coding.md:94` quotes the current scope (checked in Step 2) | `check_skill_size.py --headroom rules/coding.md` | Verified |
| `skills/python-lint-typecheck/workflow.md` | Edit: quoted scope mentions and commands | `:38,43,55,173` quote the exact mypy command and would go stale | `REQ-003` / `AC-2` | `skills/python-lint-typecheck/workflow.md:38,43,55,173` (checked in Step 2) | `check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | Verified |
| `rules/toolchain.md` | Edit: backlog paragraph and section 2 command lines | the Issue requires the slice removed from backlog and the command lines to match the gate | `REQ-004` / `AC-5` | section 2 backlog line lists `tests/shared` 175; command line at `:26` (checked in Step 2) | `tools/run_validation_gates.py drift` parity check; `check_skill_size.py --headroom rules/toolchain.md` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| the `scripts/shared/` modules imported by the 32 test files (read-only) | their typed APIs drive the `arg-type` (71) and `attr-defined` (8) errors; production typing changes are out of scope and only reported | `REQ-001`, `REQ-002` |
| `.pre-commit-config.yaml` | mypy hook runs the bare command (`:18-24`); confirms the hook needs no edit | `REQ-003` |
| `rules/coding.md` (Suppression governance) | the only allowed `type: ignore` justification form; governs the 42 suppression-debt errors this slice clears | `REQ-001`, `REQ-005` |
| `skills/python-lint-typecheck/workflow.md` | the fix-at-the-source workflow the implementation follows; quotes the scope at `:38,43,55,173` | `REQ-001`, `REQ-003` |
| `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md` | the source Plan whose decision this slice executes; its `REQ-002` fixes the seven-naming-places parity | `REQ-003`, `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run mypy --no-namespace-packages tests/shared` prints `Success: no issues found`; the 31 unused suppressions and the 11 malformed `type: ignore` comments are gone, and any suppression added in the scope is in the justified `# type: ignore[code]  # — reason` form.
- `AC-2` (`REQ-003`): `tests/shared` appears in the mypy path lists of `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`, and the scope statements of `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` name it (all seven naming places agree); the `ci.yml` and `tox.ini` commands are identical strings; `uv run mypy --no-namespace-packages --no-incremental` reports `Success`; `.pre-commit-config.yaml` shows no diff.
- `AC-3` (`REQ-002`, `REQ-005`): the diff touches only annotations, casts, narrowing expressions, and deleted/justified suppression comments — no changed assertion, fixture, or stubbing behavior; `uv run pytest tests/shared -q` still reports 2088 passed.
- `AC-4` (`REQ-006`): the full-suite result matches the plan-time baseline (no new failure) and `uv run python tools/run_validation_gates.py` exits 0.
- `AC-5` (`REQ-004`): `rules/toolchain.md` section 2 no longer lists `tests/shared` in the backlog, quotes the widened command, and records the re-measured remaining-slice counts; `check_skill_size.py --headroom rules/toolchain.md` and `run_validation_gates.py drift` pass.

## Tests
- `REQ-001`, `REQ-006`: the existing `tests/shared` suite (2088 passed) is the behavior-preservation check — it must pass with the same counts before and after; deleting 42 suppressions must not change any test outcome (they are type comments, not runtime code). The mypy runs are the correctness check for the type edits (no new test modules: the design adds no runtime branch).
- `REQ-003`: `tests/tools/test_run_validation_gates.py` pins the gate-definition shape and must keep passing with the added path; the drift checker verifies `rules/tool-gates.md`/hook parity.

## Documentation Impact
No `docs/*.md` behavioral document changes. The rule/skill files that quote the mypy scope — `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` — are updated as target rows under `REQ-003` (the testmypy001 precedent: all seven naming places agree), alongside `rules/toolchain.md` section 2 under `REQ-004`. `tools/TOOL_DESCRIPTIONS.md` quotes the generic `mypy --no-namespace-packages` flag of `run_refactor_validation.py` but not the gate scope paths (checked with grep in Step 2), so the tool registry is unaffected.

## Assumptions
- Sibling slices: the remaining backlog Issues edit the same gate places and scope-quoting files. Assumption: they are implemented sequentially in the filing order, and each slice's `rules/toolchain.md` edit re-measures the remaining backlog at its own implementation time, so per-Plan count tables need not stay mutually in sync. This Plan carries no ordering dependency on another Plan or Issue beyond the note that the last mcp slice's `tests/mcp_servers/__init__.py` marker must precede any full-scope verification run that gates the mcp parent directory (recorded there because the probe needed it).
- Gate overlap judgment (Step 8b, taken after freezing): the seven naming places also appear in the target tables of the Frozen Plans toolcov002 (section 7 only), tmaudit001, tmtools001, tmdb001, tmintg001, tmmcp001, tmmcp002, tmmcp003, and tmrag001. Judged compatible / sequencing-only: each slice appends its own directories to the same lists and drops its own backlog entry; implement slices sequentially to avoid textual conflicts. Measured headrooms at plan time (toolchain 4814 B, coding.md 12704 B, workflow.md 2451 B) cover a slice's edits (this slice appends one path per place); a slice that lands last should re-measure headroom before editing.
- `tests/shared` needs no package or conftest work: it has neither `conftest.py` nor `__init__.py`, and the simulated full-slice gate probe shows no duplicate module names for it (checked in Step 2).
- The 71 `arg-type` errors cluster in calls into `scripts/shared/` APIs (transports, tool invokers, config loaders); fixes are expected local to the tests. A `scripts/shared/` signature genuinely mistyped for its contract would be reported as a finding under `REQ-002`, not fixed here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | What the 31 `unused-ignore` suppressions originally suppressed; deleting them exposes the current code, but a future code change could make an adjacent line need a justified suppression | The suppression history is undocumented | Phase 1 deletes them per `REQ-001`, re-measures each file, and fixes any newly exposed errors with types (only the justified form is ever added back) | False |
| UNK-02 | Whether removing the 11 malformed suppressions exposes new type errors on the same lines beyond the counted 175 | The suppression history is undocumented | Phase 1 fix-then-removes per `REQ-001`, re-measures each file, and fixes any newly exposed errors with types (the audit_store slice saw this pattern) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/shared/test_runtime_tool.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_llm_sse_helpers.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_tool_transport_invoker.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_http_transport.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_tool_executor.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_mcp_config.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_token_counter.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_llm_stream_exit_contract.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_llm_sse_stream.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_transport_dto.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_route_resolver.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_logger.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_config_loader.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_llm_hot_config.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_runtime_tool_registry.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_repo_identity.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_security_startup_flow.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_mcp_config_validation.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_llm_reconnect.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_tool_executor_routing.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_mcp_health_contract.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_component_mandatoriness.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_json_utils.py` | Modify | Low: type-only edits, one test module | 3 | High (88% single author) | not applicable (rsynced) |
| `tests/shared/test_chat_template.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_tool_transport_invoker_merge.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_rag_tools_consistency.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_security_result_dto.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_security_posture_contract.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_runtime_paths.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_otel_tracer.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_execution_mode.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_config_field_types.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `pyproject.toml` | Modify | Medium: widens mypy scope for CI, tox, pre-commit, and the gate orchestrator | 17 | High (96% single author) | not applicable (not rsynced) |
| `.github/workflows/ci.yml` | Modify | Medium: widens the CI mypy step | 5 | High (100% single author) | not applicable (not rsynced) |
| `tox.ini` | Modify | Low: widens the typecheck env command | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: widens the local mypy gate definition | 3 | High (100% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low: scope sentence update only | 10 | High (97% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low: quoted command updates only | 7 | High (94% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low: section 2 backlog and command text only | 25 | High (99% single author) | not applicable (not rsynced) |

## Design
- Classification: Path B (39 target files; CI and gate configuration change), the same shape as the eight slices frozen before it.
- Architecture: two independent layers. Layer 1, the 32 test files: fix each reported error at its use site with annotations, narrowing, or `cast`. Dominant families: `arg-type` (71, call-site shapes into `scripts/shared/` APIs), suppression debt (31 `unused-ignore` suppressions deleted outright — `warn_unused_ignores = true` already reports them, checked in Step 2; 11 malformed comments fixed-then-removed), `method-assign` (18, 16 of them in `tests/shared/test_http_transport.py`, fixed by annotating the reassigned double or `cast` at each site), `index` (14, index-type annotations), then `attr-defined` 8, `list-item` 5, `union-attr` 5, singles. Layer 2, the 4 gate places plus the two scope-quoting files plus `rules/toolchain.md`: append `tests/shared` to the existing path lists in one edit per place, keeping all quoted commands byte-identical (testmypy001 `REQ-002` seven-naming-places parity); the pre-commit hook stays untouched (`pass_filenames` false, `.pre-commit-config.yaml:18-24`), checked in Step 2). No `scripts/` production file gains code.
- Dependency graph (Step 5): the 32 test files import `scripts/shared/` modules whose typed APIs drive the errors (read-only context); `tests/shared` has no conftest of its own and the parent `tests/conftest.py` is already gated; the gate-config chain (`pyproject.toml` `files` → bare command → hook; `ci.yml`/`tox.ini`/gate-definition parity via `tools/run_validation_gates.py drift`; `rules/toolchain.md:26,32` command quotes; `rules/coding.md:94` and `skills/python-lint-typecheck/workflow.md:38,43,55,173` scope quotes) is identical to the one mapped in the eight preceding slice Plans; `rules/tool-gates.md` carries no mypy scope text (grep at plan time), so it needs no edit.
- Order: fix all 32 files to a clean `tests/shared` mypy run first (Phase 1, descending error count), then extend the seven naming places (Phase 2) — adding the directory to the gate before it is clean would red CI.
- Historical analysis (Step 5): `tests/shared` measured 175 errors unchanged between Issue filing and plan time (the Issue re-measured same-day). `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` for the target rows. The eight earlier Plans in this cycle are the shape precedents.
- Predictable fallout check (results):
  - Simulated full-slice gate probe (run at plan time): all frozen slices' paths + `tests/shared` → `Found 1251 errors in 180 files (checked 1249 source files)`, no duplicate module names (checked in Step 2).
  - `rules/tool-gates.md`: no mypy Run cell to sync (grep at plan time); `tools/run_validation_gates.py drift` currently reports 55 checkers mapped, hooks in parity.
  - Doc sizes: `check_skill_size.py --headroom` at plan time — `rules/toolchain.md` 4814 B, `rules/coding.md` 12704 B, `skills/python-lint-typecheck/workflow.md` 2451 B headroom; this slice appends one path (~14 B) per place, within headroom.
  - Known-failure baseline: the plan changes no assertions, so `tools/known_test_failures_baseline.txt` entries are unaffected; the slice baseline is 2088 passed (measured at plan time).
- Operational dependency inspection: N/A — no dependency additions; type-only edits use existing imports.

## Implementation steps
1. **Phase 1: Type-only fixes in the 32 test files**
   - [ ] Fix each error in `tests/shared/test_runtime_tool.py`, `tests/shared/test_llm_sse_helpers.py`, `tests/shared/test_tool_transport_invoker.py`, `tests/shared/test_http_transport.py`, `tests/shared/test_tool_executor.py`, `tests/shared/test_mcp_config.py`, `tests/shared/test_token_counter.py`, `tests/shared/test_llm_stream_exit_contract.py`, `tests/shared/test_llm_sse_stream.py`, `tests/shared/test_transport_dto.py`, `tests/shared/test_route_resolver.py`, `tests/shared/test_logger.py`, `tests/shared/test_config_loader.py`, `tests/shared/test_llm_hot_config.py`, `tests/shared/test_runtime_tool_registry.py`, `tests/shared/test_repo_identity.py`, `tests/shared/test_security_startup_flow.py`, `tests/shared/test_mcp_config_validation.py`, `tests/shared/test_llm_reconnect.py`, `tests/shared/test_tool_executor_routing.py`, `tests/shared/test_mcp_health_contract.py`, `tests/shared/test_component_mandatoriness.py`, `tests/shared/test_json_utils.py`, `tests/shared/test_chat_template.py`, `tests/shared/test_tool_transport_invoker_merge.py`, `tests/shared/test_rag_tools_consistency.py`, `tests/shared/test_security_result_dto.py`, `tests/shared/test_security_posture_contract.py`, `tests/shared/test_runtime_paths.py`, `tests/shared/test_otel_tracer.py`, `tests/shared/test_execution_mode.py`, `tests/shared/test_config_field_types.py` (descending error count) with annotations, narrowing, or `cast`; delete the 31 `unused-ignore` suppressions, fix-then-remove the 11 malformed `type: ignore` comments, and delete any suppression mypy reports as unused (add a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed); re-run mypy on each file after editing it (`REQ-001`, `REQ-002`, `REQ-005`)
2. **Phase 2: Gate extension and rule update**
   - [ ] Add `tests/shared` to the mypy scope in the four gate places: `pyproject.toml` `[tool.mypy] files`, `.github/workflows/ci.yml` mypy step, `tox.ini` typecheck env command, and the `mypy` gate definition paths in `tools/_validation_gate_toolchain.py`, keeping the explicit commands identical; update the quoted scope in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) to match; the pre-commit hook entry stays unchanged (`REQ-003`)
   - [ ] Update `rules/toolchain.md` section 2: drop `tests/shared` from the backlog sentence, record the remaining-slice counts re-measured at implementation time, and extend section 2's quoted command lines with `tests/shared`; then `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and `uv run python tools/run_validation_gates.py drift` (`REQ-004`)
3. **Phase 3: Verification**
   - [ ] Run `uv run mypy --no-namespace-packages tests/shared` (expect clean), `uv run mypy --no-namespace-packages --no-incremental` (expect Success on the widened file set), `uv run pytest tests/shared -q`, `uv run python tools/run_validation_gates.py`, and the full suite; no `scripts/` or deploy file changed, so no deploy step applies — the scripts-touching gate set is verified via `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`, which skips `diff-cover` per `rules/toolchain.md` section 7 when no `scripts/` file changed (`REQ-006`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| slice typing | Static check | `uv run mypy --no-namespace-packages tests/shared` | `Success: no issues found` | 175 errors in 32 files, 69 source files (measured 2026-12-25 at plan time) |
| Full-slice gate probe | Static check | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/audit_store tests/tools tests/db tests/integration tests/mcp_servers tests/rag tests/shared` (with the mcp marker present) | No `Source file found twice` / `Duplicate module named`; only backlog errors before Phase 1 | probe today: 1251 errors in 180 files, 1249 source files, no clash (probe 2026-12-25 at plan time) |
| Bare gate command | Static check | `uv run mypy --no-namespace-packages --no-incremental` | `Success: no issues found` on the widened file set | `Success: no issues found in 698 source files` (2026-12-25) |
| slice suite | Unit | `uv run pytest tests/shared -q` | 2088 passed, unchanged counts | 2088 passed in 19.84 s (2026-12-25) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run) |
| Gate parity | Static check | `uv run python tools/run_validation_gates.py drift` | All checkers mapped, hooks in parity | `OK: 55 rules/tool-gates.md checker(s) all mapped; pre-commit hooks in parity` (2026-12-25) |
| Doc sizes of the edited rule/skill files | Static check | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`; `--headroom rules/coding.md`; `--headroom skills/python-lint-typecheck/workflow.md` | No finding after the edits | headroom 4814 B / 12704 B / 2451 B (2026-12-25) |

## Risks
- **Risk**: deleting 42 suppressions (31 unused, 11 malformed) can expose previously masked type errors (the counted 175 could grow) → **Mitigation**: delete-and-re-measure per file inside Phase 1 (UNK-01/UNK-02); newly exposed errors are fixed with types under the same Requirement; the Requirement, not the count table, defines done.
- **Risk**: the remaining backlog slices edit the same seven naming places, so concurrent implementation creates textual conflicts and stale count claims → **Mitigation**: implement slices sequentially in the filing order and re-read the gate lines before editing; each slice re-measures the remaining backlog at implementation time before its `rules/toolchain.md` edit (recorded in `Assumptions`).
- **Risk**: counts drift between plan time and implementation (sibling counts moved 556 → 559 and 1096 → 1085 within one day) → **Mitigation**: Phase 1's first action is a fresh re-measurement; the Requirement, not the count table, defines done.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Type-only fixes in the 32 test files | Completed | — | 20261226-125336 | Phase 1 |
| 2 | Gate extension and rule update | Completed | — | 20261226-125336 | Phase 2 |
| 3 | Verification runs | Completed | 20261226-125331 | 20261226-125331 | plan-level gate: all 39 procedure docs closed with per-doc proofs; tests/shared mypy 175 -> 0 (70 source files) and the mypy gate now covers the directory as a single entry in pyproject.toml, CI, tox and the gate toolchain with identical scope quotes in the seven naming places; primary mypy Success (1272 source files); drift, skill-size, suppression and docs-consistency gates Pass; full suite green |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-001806_01_tests_shared_test_runtime_tool.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_02_tests_shared_test_llm_sse_helpers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_03_tests_shared_test_tool_transport_invoker.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_04_tests_shared_test_http_transport.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_05_tests_shared_test_tool_executor.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_06_tests_shared_test_mcp_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_07_tests_shared_test_token_counter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_08_tests_shared_test_llm_stream_exit_contract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_09_tests_shared_test_llm_sse_stream.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_10_tests_shared_test_transport_dto.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_11_tests_shared_test_route_resolver.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_12_tests_shared_test_logger.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_13_tests_shared_test_config_loader.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_14_tests_shared_test_llm_hot_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_15_tests_shared_test_runtime_tool_registry.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_16_tests_shared_test_repo_identity.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_17_tests_shared_test_security_startup_flow.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_18_tests_shared_test_mcp_config_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_19_tests_shared_test_llm_reconnect.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_20_tests_shared_test_tool_executor_routing.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_21_tests_shared_test_mcp_health_contract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_22_tests_shared_test_component_mandatoriness.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_23_tests_shared_test_json_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_24_tests_shared_test_chat_template.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_25_tests_shared_test_tool_transport_invoker_merge.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_26_tests_shared_test_rag_tools_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_27_tests_shared_test_security_result_dto.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_28_tests_shared_test_security_posture_contract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_29_tests_shared_test_runtime_paths.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_30_tests_shared_test_otel_tracer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_31_tests_shared_test_execution_mode.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_32_tests_shared_test_config_field_types.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001806_33_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001806_34_.github_workflows_ci.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001806_35_tox.ini.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001806_36_tools__validation_gate_toolchain.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001806_37_rules_coding.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001806_38_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001806_39_rules_toolchain.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-203646_tmshared001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 22:24
- **Evidence revision**: 5f01fbf9ef951cb01c67e339db90baeb2e8ce234 — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `tests/shared/test_runtime_tool.py`, `tests/shared/test_llm_sse_helpers.py`, `tests/shared/test_tool_transport_invoker.py`, `tests/shared/test_http_transport.py`, `tests/shared/test_tool_executor.py`, `tests/shared/test_mcp_config.py`, `tests/shared/test_token_counter.py`, `tests/shared/test_llm_stream_exit_contract.py`, `tests/shared/test_llm_sse_stream.py`, `tests/shared/test_transport_dto.py`, `tests/shared/test_route_resolver.py`, `tests/shared/test_logger.py`, `tests/shared/test_config_loader.py`, `tests/shared/test_llm_hot_config.py`, `tests/shared/test_runtime_tool_registry.py`, `tests/shared/test_repo_identity.py`, `tests/shared/test_security_startup_flow.py`, `tests/shared/test_mcp_config_validation.py`, `tests/shared/test_llm_reconnect.py`, `tests/shared/test_tool_executor_routing.py`, `tests/shared/test_mcp_health_contract.py`, `tests/shared/test_component_mandatoriness.py`, `tests/shared/test_json_utils.py`, `tests/shared/test_chat_template.py`, `tests/shared/test_tool_transport_invoker_merge.py`, `tests/shared/test_rag_tools_consistency.py`, `tests/shared/test_security_result_dto.py`, `tests/shared/test_security_posture_contract.py`, `tests/shared/test_runtime_paths.py`, `tests/shared/test_otel_tracer.py`, `tests/shared/test_execution_mode.py`, `tests/shared/test_config_field_types.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `rules/coding.md`, `skills/python-lint-typecheck/workflow.md`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_runtime_tool.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_runtime_tool.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_runtime_tool.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_llm_sse_helpers.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_llm_sse_helpers.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_llm_sse_helpers.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_tool_transport_invoker.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_tool_transport_invoker.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_tool_transport_invoker.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_http_transport.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_http_transport.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_http_transport.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_tool_executor.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_tool_executor.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_tool_executor.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_mcp_config.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_mcp_config.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_mcp_config.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_token_counter.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_token_counter.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_token_counter.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_llm_stream_exit_contract.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_llm_stream_exit_contract.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_llm_stream_exit_contract.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_llm_sse_stream.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_llm_sse_stream.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_llm_sse_stream.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_transport_dto.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_transport_dto.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_transport_dto.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_route_resolver.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_route_resolver.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_route_resolver.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_logger.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_logger.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_logger.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_config_loader.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_config_loader.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_config_loader.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_llm_hot_config.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_llm_hot_config.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_llm_hot_config.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_runtime_tool_registry.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_runtime_tool_registry.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_runtime_tool_registry.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_repo_identity.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_repo_identity.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_repo_identity.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_security_startup_flow.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_security_startup_flow.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_security_startup_flow.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_mcp_config_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_mcp_config_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_mcp_config_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_llm_reconnect.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_llm_reconnect.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_llm_reconnect.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_tool_executor_routing.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_tool_executor_routing.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_tool_executor_routing.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_mcp_health_contract.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_mcp_health_contract.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_mcp_health_contract.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_component_mandatoriness.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_component_mandatoriness.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_component_mandatoriness.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_json_utils.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_json_utils.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_json_utils.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_chat_template.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_chat_template.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_chat_template.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_tool_transport_invoker_merge.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_tool_transport_invoker_merge.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_tool_transport_invoker_merge.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_rag_tools_consistency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_rag_tools_consistency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_rag_tools_consistency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_security_result_dto.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_security_result_dto.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_security_result_dto.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_security_posture_contract.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_security_posture_contract.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_security_posture_contract.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_runtime_paths.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_runtime_paths.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_runtime_paths.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_otel_tracer.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_otel_tracer.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_otel_tracer.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_execution_mode.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_execution_mode.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_execution_mode.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (175 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/shared/test_config_field_types.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/shared/test_config_field_types.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/shared/test_config_field_types.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `pyproject.toml` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `.github/workflows/ci.yml` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tox.ini` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tools/_validation_gate_toolchain.py` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `rules/coding.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `skills/python-lint-typecheck/workflow.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-004 | Required Changes (update rules/toolchain.md backlog and commands); Documentation Impact | `rules/toolchain.md` | 2, 3 | AC-5 | N/A | Explicit in issue |
| REQ-006 | Acceptance Criteria (full suite unchanged); Testing Expectations | N/A: verification only, no file row | 3 | AC-4 | pytest tests/shared; full-suite run; run_validation_gates.py | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-001806 -->
