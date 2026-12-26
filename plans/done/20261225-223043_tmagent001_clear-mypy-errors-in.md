## Goal
- Make the six sub-packages of `tests/agent` (`tests/agent/commands`, `tests/agent/services`, `tests/agent/workflow`, `tests/agent/memory`, `tests/agent/shared`, and `tests/agent/repository_context`) mypy-clean with type-only edits and add them to the mypy gate, so CI sees new type errors in these test files.

## Priority
Low

## Scope
- **In-Scope**: type-only fixes in the 38 files of the six sub-packages that currently report errors (including the shared helper `tests/agent/commands/_mcp_stubs.py`); adding `tests/agent/commands`, `tests/agent/services`, `tests/agent/workflow`, `tests/agent/memory`, `tests/agent/shared`, and `tests/agent/repository_context` to the mypy command in the four gate places and updating the scope quotes in `rules/coding.md` and `skills/python-lint-typecheck/workflow.md`; updating the backlog paragraph and command lines in `rules/toolchain.md` section 2; verification runs (targeted mypy, targeted pytest, gates, one full-suite run).
- **Out-of-Scope**: the `tests/agent` top-level files and the `runtime`, `context`, `db`, `chat` sub-packages of later tmagent slices; `scripts/` production typing (a needed production typing change is reported, not made); mypy options other than `files`; the `pyright` run; the pre-commit hook entry (it runs the bare command reading `files` from `pyproject.toml` and is not to change until `NC-022` is decided).
- **Dependencies**: N/A: none at plan time; implementation sequencing against the sibling backlog slices (they edit the same gate lines, and this Issue instructs one-at-a-time implementation) is recorded in `Assumptions`.

## Background
Source issue: `issues/20261225-203647_tmagent001_clear-mypy-errors-in.md` (tmagent001). Source Plan: `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md`, whose `REQ-002` decision (seven naming places, per-directory gate steps) this slice executes.

Verification update (re-verified in this cycle's Step 2 and the shared backlog re-measurement):

- The slice drifted down by five: `uv run mypy --no-namespace-packages tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context` now reports 273 errors in 38 files (checked 77 source files); the Issue said 278 in 39 (measured 2026-12-25 at plan time). Codes: `arg-type` 86, `attr-defined` 70, `union-attr` 29, `no-any-return` 14, `index` 14, `unused-ignore` 12, `method-assign` 11, `call-arg` 8, `syntax` 8, `assignment` 6, `dict-item` 4, `operator` 3, `func-returns-value` 2, `misc` 2, `no-redef` 2, `list-item` 1, `valid-type` 1. Suppression debt: 12 `unused-ignore` (6 of them in `tests/agent/commands/test_agent_cmd_session.py`) plus 8 malformed `type: ignore` comments (checked in Step 2). The Issue names 6 of the 38 files; the full 38-file breakdown is in the Implementation Target Files table. One file is not a test module: `tests/agent/commands/_mcp_stubs.py` is a shared stub helper inside the gated directory and its 4 errors must be fixed too (checked in Step 2).
- No package or conftest work is needed for this slice: no file under `tests/agent` is an `__init__.py` or `conftest.py` — `tests/agent` has no conftest of its own (checked in Step 2). The simulated gate run with all frozen slices' paths plus these six sub-packages (with the `tests/mcp_servers/__init__.py` marker the last mcp slice adds present during the probe and removed after) reports `Found 1524 errors in 218 files (checked 1326 source files)` with no `Source file found twice` and no `Duplicate module named` (measured 2026-12-25 at plan time); 1524 equals the sum of the remaining slice counts (27 + 29 + 104 + 48 + 559 + 309 + 175 + 273).
- The four gate places are as the Issue describes: `pyproject.toml` `[tool.mypy] files` lists 8 entries (`pyproject.toml:131-141`); `.github/workflows/ci.yml:27` and `tox.ini:30` carry identical explicit-path commands; `tools/_validation_gate_toolchain.py:55-60` holds the `mypy` gate definition (checked in Step 2). The pre-commit mypy hook (`pass_filenames` false, `.pre-commit-config.yaml:18-24`) runs the bare `uv run mypy --no-namespace-packages --no-incremental`, which reads `files` from `pyproject.toml`, so it needs no edit and inherits the addition (checked in Step 2).
- Scope-quoting places beyond the gate: `rules/coding.md:94` states the current scope, and `skills/python-lint-typecheck/workflow.md:38,43,55,173` quote the exact command (checked in Step 2). The source Plan testmypy001 (`REQ-002`) established that all seven naming places must state the scope identically; this Plan carries that requirement, so the Issue's "four places" is corrected to seven naming places throughout.
- Backlog cross-check: the Issue's corrected values re-measure as `tests/tools` 29 and `tests/integration` 48 (matching), but `tests/mcp_servers` 559 (Issue: 556) and `tests/agent` 1085 (Issue: 1096) (measured 2026-12-25 at plan time). The `rules/toolchain.md` edit therefore records the counts observed at implementation time, not this Plan's snapshot.
- Baselines: bare gate command `uv run mypy --no-namespace-packages --no-incremental` reports `Success: no issues found in 698 source files`; `uv run pytest tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context -q` reports 2117 passed in 65.54 s; `tools/run_validation_gates.py drift` reports 55 checkers mapped (all measured 2026-12-25 at plan time).

## Problem
New type errors in these test files are invisible to CI, so they accumulate: the biggest concentration (`tests/agent/commands/test_agent_cmd_session.py`, 75 errors) is stub-driven `attr-defined`/`union-attr` debt around hand-built fake objects.

## Reason for Change
The cost of enabling the gate grows with the number of hidden errors, and each slice is small enough to review and to revert on its own.

## Implementation Intent
Re-measure the scope, fix the errors with annotations, narrowing and `cast` (types only, no behavior change), delete the 12 unused suppressions and fix-then-remove the 8 malformed comments, then add the six sub-package directories to the four gate places and the two scope-quoting files in one commit with the last fix, and update the backlog paragraph and command lines in `rules/toolchain.md`. Fix file by file, re-running mypy on the file after each edit. The Issue's note that planning may split a very large file but must not widen the scope is honored as implementation pacing: the 75-error file gets its own fix pass.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context` reports no error; every error in the 38 Background-listed files is fixed with annotations, narrowing, or `cast`; the 12 `unused-ignore` suppressions are deleted and the 8 malformed `type: ignore` comments are removed after fixing the errors they sit on.
- `REQ-002`: No test behavior change: assertions, values, and fixtures stay as they are; `tests/agent/commands/_mcp_stubs.py` keeps its runtime behavior (type annotations only); a production typing change (`scripts/`) found necessary is reported as a finding, not made here.
- `REQ-003`: The six sub-package directories join the mypy command identically in the four gate places — `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`; the scope statements in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) name them too, so all seven naming places agree (testmypy001 `REQ-002` precedent); the bare `uv run mypy --no-namespace-packages --no-incremental` stays clean; the pre-commit hook entry is not changed.
- `REQ-004`: `rules/toolchain.md` section 2: the backlog paragraph drops this slice and lists the counts re-measured at implementation time for the remaining slices; section 2's command lines name the six sub-packages, matching the gate places.
- `REQ-005`: No `type: ignore` added without the justified `# type: ignore[code]  # — reason` form (`rules/coding.md`); fix the type instead wherever possible.
- `REQ-006`: The six sub-package suites and the full suite results are unchanged from the plan-time baselines; `uv run python tools/run_validation_gates.py` is green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/commands/test_agent_cmd_session.py` | Edit: type-only fixes | 75 errors (`attr-defined` 32, `union-attr` 25, `unused-ignore` 6, `method-assign` 4, `arg-type` 3, `no-redef` 2, `assignment` 2, `index` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_mcp_tool_discovery.py` | Edit: type-only fixes | 20 errors (`attr-defined` 11, `arg-type` 6, `no-any-return` 1, `list-item` 1, `call-arg` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_config_reload.py` | Edit: type-only fixes | 17 errors (`attr-defined` 9, `dict-item` 4, `no-any-return` 2, `unused-ignore` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/memory/test_memory_layer.py` | Edit: type-only fixes | 14 errors (`arg-type` 13, `syntax` 1 (malformed `type: ignore`)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/workflow/test_persistence_failure_terminal.py` | Edit: type-only fixes | 14 errors (`attr-defined` 8, `method-assign` 3, `no-any-return` 2, `valid-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/workflow/test_workflow_loader.py` | Edit: type-only fixes | 12 errors (`index` 7, `attr-defined` 4, `assignment` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Edit: type-only fixes | 10 errors (`arg-type` 8, `no-any-return` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/commands/test_command_def_sync.py` | Edit: type-only fixes | 10 errors (`syntax` 4 (malformed `type: ignore`), `method-assign` 4, `attr-defined` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/shared/test_mcp_health_interpretation.py` | Edit: type-only fixes | 9 errors (`arg-type` 9) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_agent_mcp_status.py` | Edit: type-only fixes | 9 errors (`arg-type` 9) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/workflow/test_adapter_guards.py` | Edit: type-only fixes | 8 errors (`operator` 3, `arg-type` 2, `attr-defined` 2, `call-arg` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_session_title.py` | Edit: type-only fixes | 7 errors (`index` 6, `no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_rag_index_integrity.py` | Edit: type-only fixes | 6 errors (`arg-type` 6) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_export.py` | Edit: type-only fixes | 6 errors (`arg-type` 6) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_session_transition.py` | Edit: type-only fixes | 6 errors (`arg-type` 4, `misc` 1, `syntax` 1 (malformed `type: ignore`)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/commands/test_command_blocking_offload.py` | Edit: type-only fixes | 6 errors (`unused-ignore` 3 (stale suppressions to delete), `union-attr` 2, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_typed_validators.py` | Edit: type-only fixes | 5 errors (`arg-type` 5) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/workflow/test_workflow_models.py` | Edit: type-only fixes | 4 errors (`call-arg` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/commands/_mcp_stubs.py` | Edit: type-only fixes | 4 errors (`syntax` 2 (malformed `type: ignore`), `assignment` 2 — a shared stub helper module, gated by its directory) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/repository_context/test_loader.py` | Edit: type-only fixes | 3 errors (`arg-type` 3) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_config_pending_state.py` | Edit: type-only fixes | 3 errors (`no-any-return` 2, `union-attr` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/commands/test_cmd_mcp.py` | Edit: type-only fixes | 3 errors (`arg-type` 3) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_posture_validator.py` | Edit: type-only fixes | 2 errors (`arg-type` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/memory/test_injection.py` | Edit: type-only fixes | 2 errors (`func-returns-value` 1, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Edit: type-only fixes | 2 errors (`misc` 1, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/workflow/test_workflow_engine.py` | Edit: type-only fixes | 2 errors (`arg-type` 1, `call-arg` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_config_reload_classification.py` | Edit: type-only fixes | 2 errors (`no-any-return` 1, `union-attr` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/commands/test_cmd_context_refactor.py` | Edit: type-only fixes | 2 errors (`unused-ignore` 1 (stale suppression to delete), `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/memory/test_fts_text.py` | Edit: type-only fixes | 1 errors (`no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/memory/test_memory_vec_session.py` | Edit: type-only fixes | 1 errors (`arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/memory/test_memory_lifecycle.py` | Edit: type-only fixes | 1 errors (`arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/workflow/test_workflow_status_vocabulary.py` | Edit: type-only fixes | 1 errors (`func-returns-value` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/workflow/test_workflow_state_store.py` | Edit: type-only fixes | 1 errors (`no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/workflow/test_stale_recovery_lease.py` | Edit: type-only fixes | 1 errors (`attr-defined` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/commands/test_cmd_config_char.py` | Edit: type-only fixes | 1 errors (`no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` | Edit: type-only fixes | 1 errors (`call-arg` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/commands/test_agent_cmd_tooling.py` | Edit: type-only fixes | 1 errors (`assignment` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/agent/commands/test_command_registry_consistency.py` | Edit: type-only fixes | 1 errors (`attr-defined` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `pyproject.toml` | Edit: add `tests/agent/commands`, `tests/agent/services`, `tests/agent/workflow`, `tests/agent/memory`, `tests/agent/shared`, and `tests/agent/repository_context` to `[tool.mypy] files` | the gate entries make the slice's type checks run in CI | `REQ-003` / `AC-2` | `pyproject.toml:131-141`, 8 current entries (checked in Step 2) | bare mypy run; `tests/tools/test_run_validation_gates.py` (gate-definition consumer) | Verified |
| `.github/workflows/ci.yml` | Edit: add `tests/agent/commands`, `tests/agent/services`, `tests/agent/workflow`, `tests/agent/memory`, `tests/agent/shared`, and `tests/agent/repository_context` to the mypy step paths | keep the CI command identical to the other gate places | `REQ-003` / `AC-2` | `ci.yml:27` explicit-path command (checked in Step 2) | CI mypy step; gate drift check | Verified |
| `tox.ini` | Edit: add `tests/agent/commands`, `tests/agent/services`, `tests/agent/workflow`, `tests/agent/memory`, `tests/agent/shared`, and `tests/agent/repository_context` to the typecheck env command | keep identical parity | `REQ-003` / `AC-2` | `tox.ini:30` (checked in Step 2) | tox typecheck env | Verified |
| `tools/_validation_gate_toolchain.py` | Edit: add `tests/agent/commands`, `tests/agent/services`, `tests/agent/workflow`, `tests/agent/memory`, `tests/agent/shared`, and `tests/agent/repository_context` to the mypy gate definition paths | the local gate orchestrator must run the same scope | `REQ-003` / `AC-2` | `mypy` gate definition at `:55-60` (checked in Step 2) | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/coding.md` | Edit: scope statement in Suppression governance | `:94` names the current gate scope verbatim and would go stale | `REQ-003` / `AC-2` | `rules/coding.md:94` quotes the current scope (checked in Step 2) | `check_skill_size.py --headroom rules/coding.md` | Verified |
| `skills/python-lint-typecheck/workflow.md` | Edit: quoted scope mentions and commands | `:38,43,55,173` quote the exact mypy command and would go stale | `REQ-003` / `AC-2` | `skills/python-lint-typecheck/workflow.md:38,43,55,173` (checked in Step 2) | `check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | Verified |
| `rules/toolchain.md` | Edit: backlog paragraph and section 2 command lines | the Issue requires the slice removed from backlog and the command lines to match the gate | `REQ-004` / `AC-5` | section 2 backlog line lists `tests/agent` 1096; command line at `:26` (checked in Step 2) | `tools/run_validation_gates.py drift` parity check; `check_skill_size.py --headroom rules/toolchain.md` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| the `scripts/agent/` modules imported by the 38 files (read-only) | their typed APIs drive the `arg-type` and `attr-defined` errors; production typing changes are out of scope and only reported | `REQ-001`, `REQ-002` |
| `tests/agent/commands/_mcp_stubs.py` consumers (read-only) | the shared stub helper's shapes drive many `attr-defined`/`union-attr` errors in `test_agent_cmd_session.py`; its annotations must satisfy every consumer | `REQ-001`, `REQ-002` |
| `.pre-commit-config.yaml` | mypy hook runs the bare command (`:18-24`); confirms the hook needs no edit | `REQ-003` |
| `rules/coding.md` (Suppression governance) | the only allowed `type: ignore` justification form; governs the 20 suppression-debt errors this slice clears | `REQ-001`, `REQ-005` |
| `skills/python-lint-typecheck/workflow.md` | the fix-at-the-source workflow the implementation follows; quotes the scope at `:38,43,55,173` | `REQ-001`, `REQ-003` |
| `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md` | the source Plan whose decision this slice executes; its `REQ-002` fixes the seven-naming-places parity | `REQ-003`, `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run mypy --no-namespace-packages tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context` prints `Success: no issues found`; the 12 unused suppressions and the 8 malformed `type: ignore` comments are gone, and any suppression added in the scope is in the justified `# type: ignore[code]  # — reason` form.
- `AC-2` (`REQ-003`): the six sub-packages appear in the mypy path lists of `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`, and the scope statements of `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` name them (all seven naming places agree); the `ci.yml` and `tox.ini` commands are identical strings; `uv run mypy --no-namespace-packages --no-incremental` reports `Success`; `.pre-commit-config.yaml` shows no diff.
- `AC-3` (`REQ-002`, `REQ-005`): the diff touches only annotations, casts, narrowing expressions, and deleted/justified suppression comments — no changed assertion, fixture, stub class behavior, or stubbing behavior; `uv run pytest tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context -q` still reports 2117 passed.
- `AC-4` (`REQ-006`): the full-suite result matches the plan-time baseline (no new failure) and `uv run python tools/run_validation_gates.py` exits 0.
- `AC-5` (`REQ-004`): `rules/toolchain.md` section 2 no longer lists this slice in the backlog, quotes the widened command, and records the re-measured remaining-slice counts; `check_skill_size.py --headroom rules/toolchain.md` and `run_validation_gates.py drift` pass.

## Tests
- `REQ-001`, `REQ-006`: the existing suites of the six sub-packages (2117 passed) are the behavior-preservation check — they must pass with the same counts before and after; deleting 20 suppressions must not change any test outcome (they are type comments, not runtime code). The mypy runs are the correctness check for the type edits (no new test modules: the design adds no runtime branch).
- `REQ-003`: `tests/tools/test_run_validation_gates.py` pins the gate-definition shape and must keep passing with the added paths; the drift checker verifies `rules/tool-gates.md`/hook parity.

## Documentation Impact
No `docs/*.md` behavioral document changes. The rule/skill files that quote the mypy scope — `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` — are updated as target rows under `REQ-003` (the testmypy001 precedent: all seven naming places agree), alongside `rules/toolchain.md` section 2 under `REQ-004`. `tools/TOOL_DESCRIPTIONS.md` quotes the generic `mypy --no-namespace-packages` flag of `run_refactor_validation.py` but not the gate scope paths (checked with grep in Step 2), so the tool registry is unaffected.

## Assumptions
- Sibling slices: the remaining tmagent Issues (tmagent002 to tmagent005) edit the same gate lines, and the Issue itself instructs implementing one slice at a time and re-reading the lines first. Assumption: they are implemented sequentially in the filing order, and each slice's `rules/toolchain.md` edit re-measures the remaining backlog at its own implementation time, so per-Plan count tables need not stay mutually in sync. This Plan carries no ordering dependency on another Plan or Issue beyond the note that the last mcp slice's `tests/mcp_servers/__init__.py` marker must precede any full-scope verification run that gates the mcp parent directory (recorded there because the probe needed it).
- Gate overlap judgment (Step 8b, taken after freezing): the seven naming places also appear in the target tables of the Frozen Plans toolcov002 (section 7 only), tmaudit001, tmtools001, tmdb001, tmintg001, tmmcp001, tmmcp002, tmmcp003, tmrag001, and tmshared001. Judged compatible / sequencing-only: each slice appends its own directories to the same lists and drops its own backlog entry; implement slices sequentially to avoid textual conflicts. Measured headrooms at plan time (toolchain 4814 B, coding.md 12704 B, workflow.md 2451 B) cover a slice's edits (this slice appends six paths (~110 B) per place), within headroom; a slice that lands last should re-measure headroom before editing.
- The six sub-packages need no package or conftest work: no `__init__.py` or `conftest.py` exists under `tests/agent` (checked in Step 2), and the simulated full-slice gate probe shows no duplicate module names for them.
- The 70 `attr-defined` and 29 `union-attr` errors cluster around hand-built fake objects and the shared `tests/agent/commands/_mcp_stubs.py` helper; fixing the helper's annotations is expected to clear many consumer errors at once. A `scripts/agent/` signature genuinely mistyped for its contract would be reported as a finding under `REQ-002`, not fixed here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether annotating `tests/agent/commands/_mcp_stubs.py` clears a large share of the 57 `attr-defined`/`union-attr` errors in `tests/agent/commands/test_agent_cmd_session.py`, or whether the test file needs its own local typed helpers | The stub helper's shapes were only counted at plan time | Phase 1 fixes the helper first, re-measures the consumers, and then completes each test file locally; the total is bounded by the gate running over the six directories (no scope outside the listed files can block acceptance) | False |
| UNK-02 | Whether removing the 20 suppressions exposes new type errors on the same lines beyond the counted 273 | The suppression history is undocumented | Phase 1 fix-then-removes per `REQ-001`, re-measures each file, and fixes any newly exposed errors with types (the audit_store slice saw this pattern) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low: type-only edits, one test module | 21 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_mcp_tool_discovery.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload.py` | Modify | Low: type-only edits, one test module | 14 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low: type-only edits, one test module | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_persistence_failure_terminal.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_loader.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low: type-only edits, one test module | 19 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_command_def_sync.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/shared/test_mcp_health_interpretation.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_agent_mcp_status.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_adapter_guards.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_session_title.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_rag_index_integrity.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_export.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_session_transition.py` | Modify | Low: type-only edits, one test module | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_command_blocking_offload.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_typed_validators.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_models.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/_mcp_stubs.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/repository_context/test_loader.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_pending_state.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Low: type-only edits, one test module | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_posture_validator.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_injection.py` | Modify | Low: type-only edits, one test module | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low: type-only edits, one test module | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_engine.py` | Modify | Low: type-only edits, one test module | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_classification.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_context_refactor.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_fts_text.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_vec_session.py` | Modify | Low: type-only edits, one test module | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_lifecycle.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_status_vocabulary.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify | Low: type-only edits, one test module | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_stale_recovery_lease.py` | Modify | Low: type-only edits, one test module | 1 | High (88% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_config_char.py` | Modify | Low: type-only edits, one test module | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_tooling.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_command_registry_consistency.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `pyproject.toml` | Modify | Medium: widens mypy scope for CI, tox, pre-commit, and the gate orchestrator | 17 | High (96% single author) | not applicable (not rsynced) |
| `.github/workflows/ci.yml` | Modify | Medium: widens the CI mypy step | 5 | High (100% single author) | not applicable (not rsynced) |
| `tox.ini` | Modify | Low: widens the typecheck env command | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: widens the local mypy gate definition | 3 | High (100% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low: scope sentence update only | 10 | High (97% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low: quoted command updates only | 7 | High (94% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low: section 2 backlog and command text only | 25 | High (99% single author) | not applicable (not rsynced) |

## Design
- Classification: Path B (44 target files; CI and gate configuration change), the same shape as the nine slices frozen before it.
- Architecture: two independent layers. Layer 1, the 38 files: fix each reported error at its use site with annotations, narrowing, or `cast`. Dominant families: `arg-type` (86), `attr-defined` (70) and `union-attr` (29) — stub-driven attribute debt, anchored by the shared helper `tests/agent/commands/_mcp_stubs.py` (annotated first so its consumers see the typed shapes), `no-any-return` 14 (tighten return annotations), `index` 14, suppression debt (12 `unused-ignore` suppressions deleted outright — `warn_unused_ignores = true` already reports them, checked in Step 2; 8 malformed comments fixed-then-removed), then `method-assign` 11, `call-arg` 8, `assignment` 6, singles. Layer 2, the 4 gate places plus the two scope-quoting files plus `rules/toolchain.md`: append the six sub-package paths to the existing path lists in one edit per place, keeping all quoted commands byte-identical (testmypy001 `REQ-002` seven-naming-places parity); the pre-commit hook stays untouched (`pass_filenames` false, `.pre-commit-config.yaml:18-24`), checked in Step 2). No `scripts/` production file gains code.
- Dependency graph (Step 5): the 38 files import `scripts/agent/` modules and the shared stub helper `tests/agent/commands/_mcp_stubs.py` (a target itself, annotated before its consumers); `tests/agent` has no conftest of its own and the parent `tests/conftest.py` is already gated; the gate-config chain (`pyproject.toml` `files` → bare command → hook; `ci.yml`/`tox.ini`/gate-definition parity via `tools/run_validation_gates.py drift`; `rules/toolchain.md:26,32` command quotes; `rules/coding.md:94` and `skills/python-lint-typecheck/workflow.md:38,43,55,173` scope quotes) is identical to the one mapped in the nine preceding slice Plans; `rules/tool-gates.md` carries no mypy scope text (grep at plan time), so it needs no edit.
- Order: fix all 38 files to a clean run over the six sub-packages first (Phase 1: the shared helper `tests/agent/commands/_mcp_stubs.py` first, then descending error count, the 75-error file in its own pass per UNK-01), then extend the seven naming places (Phase 2) — adding the directories to the gate before they are clean would red CI.
- Historical analysis (Step 5): the slice measured 278 errors at Issue filing and 273 at plan time (five drifted down within the same day, mirroring the drift the sibling Issues record). `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` for the target rows. The nine earlier Plans in this cycle are the shape precedents.
- Predictable fallout check (results):
  - Simulated full-slice gate probe (run at plan time): all frozen slices' paths + the six sub-packages → `Found 1524 errors in 218 files (checked 1326 source files)`, no duplicate module names (checked in Step 2).
  - `rules/tool-gates.md`: no mypy Run cell to sync (grep at plan time); `tools/run_validation_gates.py drift` currently reports 55 checkers mapped, hooks in parity.
  - Doc sizes: `check_skill_size.py --headroom` at plan time — `rules/toolchain.md` 4814 B, `rules/coding.md` 12704 B, `skills/python-lint-typecheck/workflow.md` 2451 B headroom; this slice appends six paths (~110 B) per place, within headroom.
  - Known-failure baseline: the plan changes no assertions, so `tools/known_test_failures_baseline.txt` entries are unaffected; the slice baseline is 2117 passed (measured at plan time).
- Operational dependency inspection: N/A — no dependency additions; type-only edits use existing imports.

## Implementation steps
1. **Phase 1: Type-only fixes in the 38 files**
   - [ ] Fix `tests/agent/commands/_mcp_stubs.py` first, then fix each error in `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/services/test_mcp_tool_discovery.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/workflow/test_persistence_failure_terminal.py`, `tests/agent/workflow/test_workflow_loader.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/commands/test_command_def_sync.py`, `tests/agent/shared/test_mcp_health_interpretation.py`, `tests/agent/services/test_agent_mcp_status.py`, `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/services/test_session_title.py`, `tests/agent/services/test_rag_index_integrity.py`, `tests/agent/services/test_export.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/commands/test_command_blocking_offload.py`, `tests/agent/services/test_typed_validators.py`, `tests/agent/workflow/test_workflow_models.py`, `tests/agent/commands/_mcp_stubs.py`, `tests/agent/repository_context/test_loader.py`, `tests/agent/services/test_config_pending_state.py`, `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_posture_validator.py`, `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/services/test_config_reload_classification.py`, `tests/agent/commands/test_cmd_context_refactor.py`, `tests/agent/memory/test_fts_text.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_lifecycle.py`, `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/commands/test_cmd_config_char.py`, `tests/agent/services/test_mcp_tool_discovery_posture_gate.py`, `tests/agent/commands/test_agent_cmd_tooling.py`, `tests/agent/commands/test_command_registry_consistency.py` (descending error count) with annotations, narrowing, or `cast`; delete the 12 `unused-ignore` suppressions, fix-then-remove the 8 malformed `type: ignore` comments, and delete any suppression mypy reports as unused (add a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed); re-run mypy on each file after editing it (`REQ-001`, `REQ-002`, `REQ-005`)
2. **Phase 2: Gate extension and rule update**
   - [ ] Add the six sub-package directories to the mypy scope in the four gate places: `pyproject.toml` `[tool.mypy] files`, `.github/workflows/ci.yml` mypy step, `tox.ini` typecheck env command, and the `mypy` gate definition paths in `tools/_validation_gate_toolchain.py`, keeping the explicit commands identical; update the quoted scope in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) to match; the pre-commit hook entry stays unchanged (`REQ-003`)
   - [ ] Update `rules/toolchain.md` section 2: drop this slice from the backlog sentence, record the remaining-slice counts re-measured at implementation time, and extend section 2's quoted command lines with the six sub-packages; then `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and `uv run python tools/run_validation_gates.py drift` (`REQ-004`)
3. **Phase 3: Verification**
   - [ ] Run `uv run mypy --no-namespace-packages tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context` (expect clean), `uv run mypy --no-namespace-packages --no-incremental` (expect Success on the widened file set), `uv run pytest tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context -q`, `uv run python tools/run_validation_gates.py`, and the full suite; no `scripts/` or deploy file changed, so no deploy step applies — the scripts-touching gate set is verified via `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`, which skips `diff-cover` per `rules/toolchain.md` section 7 when no `scripts/` file changed (`REQ-006`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| slice typing | Static check | `uv run mypy --no-namespace-packages tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context` | `Success: no issues found` | 273 errors in 38 files, 77 source files (measured 2026-12-25 at plan time) |
| Full-slice gate probe | Static check | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/audit_store tests/tools tests/db tests/integration tests/mcp_servers tests/rag tests/shared tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context` (with the mcp marker present) | No `Source file found twice` / `Duplicate module named`; only backlog errors before Phase 1 | probe today: 1524 errors in 218 files, 1326 source files, no clash (probe 2026-12-25 at plan time) |
| Bare gate command | Static check | `uv run mypy --no-namespace-packages --no-incremental` | `Success: no issues found` on the widened file set | `Success: no issues found in 698 source files` (2026-12-25) |
| slice suites | Unit | `uv run pytest tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context -q` | 2117 passed, unchanged counts | 2117 passed in 65.54 s (2026-12-25) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run) |
| Gate parity | Static check | `uv run python tools/run_validation_gates.py drift` | All checkers mapped, hooks in parity | `OK: 55 rules/tool-gates.md checker(s) all mapped; pre-commit hooks in parity` (2026-12-25) |
| Doc sizes of the edited rule/skill files | Static check | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`; `--headroom rules/coding.md`; `--headroom skills/python-lint-typecheck/workflow.md` | No finding after the edits | headroom 4814 B / 12704 B / 2451 B (2026-12-25) |

## Risks
- **Risk**: `tests/agent/commands/test_agent_cmd_session.py` (75 errors) and the shared helper `tests/agent/commands/_mcp_stubs.py` are coupled — annotating the helper can shift errors between files mid-pass → **Mitigation**: fix the helper first and re-measure its consumers after each helper edit; UNK-01's resolution path bounds the work (no listed file can block acceptance).
- **Risk**: deleting 20 suppressions (12 unused, 8 malformed) can expose previously masked type errors (the counted 273 could grow) → **Mitigation**: delete-and-re-measure per file inside Phase 1 (UNK-02); newly exposed errors are fixed with types under the same Requirement; the Requirement, not the count table, defines done.
- **Risk**: the remaining tmagent slices edit the same seven naming places, so concurrent implementation creates textual conflicts and stale count claims → **Mitigation**: implement slices sequentially in the filing order (the Issue itself instructs one-at-a-time) and re-read the gate lines before editing; each slice re-measures the remaining backlog at implementation time before its `rules/toolchain.md` edit (recorded in `Assumptions`).
- **Risk**: counts drift between plan time and implementation (this slice itself drifted 278 → 273 within one day) → **Mitigation**: Phase 1's first action is a fresh re-measurement; the Requirement, not the count table, defines done.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Type-only fixes in the 38 files | Completed | — | 20261226-135704 | Phase 1 |
| 2 | Gate extension and rule update | Completed | — | 20261226-135704 | Phase 2 |
| 3 | Verification runs | Completed | 20261226-135656 | 20261226-135656 | plan-level gate: all 45 procedure docs closed with per-doc proofs; tests/agent six sub-packages mypy 273 -> 0 (81 source files) and the mypy gate now covers the six sub-packages as entries in pyproject.toml, CI, tox and the gate toolchain with identical scope quotes in the seven naming places; backlog re-measured 807 remaining; primary mypy Success (1353 source files); drift, skill-size, suppression and docs-consistency gates Pass; full suite green |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-002020_01_tests_agent_commands_test_agent_cmd_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_02_tests_agent_services_test_mcp_tool_discovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_03_tests_agent_services_test_config_reload.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_04_tests_agent_memory_test_memory_layer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_05_tests_agent_workflow_test_persistence_failure_terminal.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_06_tests_agent_workflow_test_workflow_loader.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_07_tests_agent_memory_test_memory_retriever.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_08_tests_agent_commands_test_command_def_sync.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_09_tests_agent_shared_test_mcp_health_interpretation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_10_tests_agent_services_test_agent_mcp_status.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_11_tests_agent_workflow_test_adapter_guards.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_12_tests_agent_services_test_session_title.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_13_tests_agent_services_test_rag_index_integrity.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_14_tests_agent_services_test_export.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_15_tests_agent_services_test_session_transition.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_16_tests_agent_commands_test_command_blocking_offload.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_17_tests_agent_services_test_typed_validators.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_18_tests_agent_workflow_test_workflow_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_19_tests_agent_commands__mcp_stubs.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_20_tests_agent_repository_context_test_loader.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_21_tests_agent_services_test_config_pending_state.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_22_tests_agent_commands_test_cmd_mcp.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_23_tests_agent_services_test_posture_validator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_24_tests_agent_memory_test_injection.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_25_tests_agent_memory_test_memory_injection_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_26_tests_agent_workflow_test_workflow_engine.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_27_tests_agent_services_test_config_reload_classification.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_28_tests_agent_commands_test_cmd_context_refactor.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_29_tests_agent_memory_test_fts_text.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_30_tests_agent_memory_test_memory_vec_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_31_tests_agent_memory_test_memory_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_32_tests_agent_workflow_test_workflow_status_vocabulary.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_33_tests_agent_workflow_test_workflow_state_store.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_34_tests_agent_workflow_test_stale_recovery_lease.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_35_tests_agent_commands_test_cmd_config_char.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_36_tests_agent_services_test_mcp_tool_discovery_posture_gate.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_37_tests_agent_commands_test_agent_cmd_tooling.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_38_tests_agent_commands_test_command_registry_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-002020_39_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002020_40_.github_workflows_ci.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002020_41_tox.ini.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002020_42_tools__validation_gate_toolchain.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002020_43_rules_coding.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002020_44_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-002020_45_rules_toolchain.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-203647_tmagent001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 22:30
- **Evidence revision**: 870d15978b517454e166c70172e9c6474bbb4fd3 — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/services/test_mcp_tool_discovery.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/workflow/test_persistence_failure_terminal.py`, `tests/agent/workflow/test_workflow_loader.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/commands/test_command_def_sync.py`, `tests/agent/shared/test_mcp_health_interpretation.py`, `tests/agent/services/test_agent_mcp_status.py`, `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/services/test_session_title.py`, `tests/agent/services/test_rag_index_integrity.py`, `tests/agent/services/test_export.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/commands/test_command_blocking_offload.py`, `tests/agent/services/test_typed_validators.py`, `tests/agent/workflow/test_workflow_models.py`, `tests/agent/commands/_mcp_stubs.py`, `tests/agent/repository_context/test_loader.py`, `tests/agent/services/test_config_pending_state.py`, `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_posture_validator.py`, `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/services/test_config_reload_classification.py`, `tests/agent/commands/test_cmd_context_refactor.py`, `tests/agent/memory/test_fts_text.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_lifecycle.py`, `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py`, `tests/agent/commands/test_cmd_config_char.py`, `tests/agent/services/test_mcp_tool_discovery_posture_gate.py`, `tests/agent/commands/test_agent_cmd_tooling.py`, `tests/agent/commands/test_command_registry_consistency.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `rules/coding.md`, `skills/python-lint-typecheck/workflow.md`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/commands/test_agent_cmd_session.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/commands/test_agent_cmd_session.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/commands/test_agent_cmd_session.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_mcp_tool_discovery.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_mcp_tool_discovery.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_mcp_tool_discovery.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_config_reload.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_config_reload.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_config_reload.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/memory/test_memory_layer.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/memory/test_memory_layer.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/memory/test_memory_layer.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/workflow/test_persistence_failure_terminal.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/workflow/test_persistence_failure_terminal.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/workflow/test_persistence_failure_terminal.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/workflow/test_workflow_loader.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/workflow/test_workflow_loader.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/workflow/test_workflow_loader.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/memory/test_memory_retriever.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/memory/test_memory_retriever.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/memory/test_memory_retriever.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/commands/test_command_def_sync.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/commands/test_command_def_sync.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/commands/test_command_def_sync.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/shared/test_mcp_health_interpretation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/shared/test_mcp_health_interpretation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/shared/test_mcp_health_interpretation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_agent_mcp_status.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_agent_mcp_status.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_agent_mcp_status.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/workflow/test_adapter_guards.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/workflow/test_adapter_guards.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/workflow/test_adapter_guards.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_session_title.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_session_title.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_session_title.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_rag_index_integrity.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_rag_index_integrity.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_rag_index_integrity.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_export.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_export.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_export.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_session_transition.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_session_transition.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_session_transition.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/commands/test_command_blocking_offload.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/commands/test_command_blocking_offload.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/commands/test_command_blocking_offload.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_typed_validators.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_typed_validators.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_typed_validators.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/workflow/test_workflow_models.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/workflow/test_workflow_models.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/workflow/test_workflow_models.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/commands/_mcp_stubs.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/commands/_mcp_stubs.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/commands/_mcp_stubs.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/repository_context/test_loader.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/repository_context/test_loader.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/repository_context/test_loader.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_config_pending_state.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_config_pending_state.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_config_pending_state.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/commands/test_cmd_mcp.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/commands/test_cmd_mcp.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/commands/test_cmd_mcp.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_posture_validator.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_posture_validator.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_posture_validator.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/memory/test_injection.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/memory/test_injection.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/memory/test_injection.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/memory/test_memory_injection_security.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/memory/test_memory_injection_security.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/memory/test_memory_injection_security.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/workflow/test_workflow_engine.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/workflow/test_workflow_engine.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/workflow/test_workflow_engine.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_config_reload_classification.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_config_reload_classification.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_config_reload_classification.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/commands/test_cmd_context_refactor.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/commands/test_cmd_context_refactor.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/commands/test_cmd_context_refactor.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/memory/test_fts_text.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/memory/test_fts_text.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/memory/test_fts_text.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/memory/test_memory_vec_session.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/memory/test_memory_vec_session.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/memory/test_memory_vec_session.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/memory/test_memory_lifecycle.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/memory/test_memory_lifecycle.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/memory/test_memory_lifecycle.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/workflow/test_workflow_status_vocabulary.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/workflow/test_workflow_status_vocabulary.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/workflow/test_workflow_status_vocabulary.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/workflow/test_workflow_state_store.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/workflow/test_workflow_state_store.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/workflow/test_workflow_state_store.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/workflow/test_stale_recovery_lease.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/workflow/test_stale_recovery_lease.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/workflow/test_stale_recovery_lease.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/commands/test_cmd_config_char.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/commands/test_cmd_config_char.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/commands/test_cmd_config_char.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/services/test_mcp_tool_discovery_posture_gate.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/commands/test_agent_cmd_tooling.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/commands/test_agent_cmd_tooling.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/commands/test_agent_cmd_tooling.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (273 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/agent/commands/test_command_registry_consistency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; stub helper behavior preserved; production typing reported, not made) | `tests/agent/commands/test_command_registry_consistency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/agent/commands/test_command_registry_consistency.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the six sub-packages to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `pyproject.toml` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the six sub-packages to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `.github/workflows/ci.yml` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the six sub-packages to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tox.ini` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the six sub-packages to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tools/_validation_gate_toolchain.py` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the six sub-packages to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `rules/coding.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add the six sub-packages to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `skills/python-lint-typecheck/workflow.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-004 | Required Changes (update rules/toolchain.md backlog and commands); Documentation Impact | `rules/toolchain.md` | 2, 3 | AC-5 | N/A | Explicit in issue |
| REQ-006 | Acceptance Criteria (full suite unchanged); Testing Expectations | N/A: verification only, no file row | 3 | AC-4 | pytest over the six sub-packages; full-suite run; run_validation_gates.py | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-002020 -->
