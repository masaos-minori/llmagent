## Goal
- Make `tests/integration` mypy-clean with type-only edits and move it from the measured backlog into the mypy gate, so CI sees new type errors in these 12 test files.

## Priority
Low

## Scope
- **In-Scope**: type-only fixes in the 12 `tests/integration` test files that currently report errors; adding `tests/integration` to the mypy command in the four gate places and updating the scope quotes in `rules/coding.md` and `skills/python-lint-typecheck/workflow.md`; updating the backlog paragraph and command lines in `rules/toolchain.md` section 2; verification runs (targeted mypy, targeted pytest, gates, one full-suite run).
- **Out-of-Scope**: other test directories and files; `scripts/` production typing (a needed production typing change is reported, not made); mypy options other than `files`; the `pyright` run; the pre-commit hook entry (it runs the bare command reading `files` from `pyproject.toml` and is not to change until `NC-022` is decided).
- **Dependencies**: N/A: none at plan time; implementation sequencing against the sibling backlog slices (they edit the same gate places and scope-quoting files) is recorded in `Assumptions`.

## Background
`rules/toolchain.md` section 2 records the decision to extend the mypy gate to test code in steps (the Plan testmypy001, implemented 2026-12-25) and the measured per-directory backlog. The gate now covers `scripts/`, `tools/`, `tests/eventbus`, `tests/deploy`, `tests/docs` and three named test files. Each remaining directory is cleared and added on its own, because one run over all of `tests/` stops on duplicate `conftest` modules. This Issue is one slice of that backlog.

Verification update (re-verified in this cycle's Step 2 and the shared backlog re-measurement):

- The Issue's totals re-confirm exactly: `uv run mypy --no-namespace-packages tests/integration` reports 48 errors in 12 files (checked 26 source files) (measured 2026-12-25 at plan time). The Issue lists only the five most frequent codes; the full code set is `arg-type` 25, `method-assign` 5, `assignment` 4, `list-item` 4, `operator` 3, `typeddict-item` 2, `attr-defined` 2, `unused-ignore` 1, `union-attr` 1, `no-any-return` 1 — the `method-assign` cluster (5) means tests assign attributes over methods of the classes under test, the same shape the audit_store slice fixed (checked in Step 2). The Issue names 6 of the 12 files; the full 12-file breakdown is in the Implementation Target Files table.
- Gate-add probe for duplicate-module clashes: `uv run mypy --no-namespace-packages <current gate paths> tests/audit_store tests/tools tests/db tests/integration` reports `Found 208 errors in 37 files (checked 908 source files)` with no `Source file found twice` (measured 2026-12-25 at plan time). `tests/integration` has both a `conftest.py` and a package `__init__.py`, so its modules are package-scoped — the directory that motivated the original `--no-namespace-packages` constraint adds cleanly today (checked in Step 2).
- The four gate places are as the Issue describes: `pyproject.toml` `[tool.mypy] files` lists 8 entries (`pyproject.toml:131-141`); `.github/workflows/ci.yml:27` and `tox.ini:30` carry identical explicit-path commands; `tools/_validation_gate_toolchain.py:55-60` holds the `mypy` gate definition (checked in Step 2). The pre-commit mypy hook (`pass_filenames` false, `.pre-commit-config.yaml:18-24`) runs the bare `uv run mypy --no-namespace-packages --no-incremental`, which reads `files` from `pyproject.toml`, so it needs no edit and inherits the addition (checked in Step 2).
- Scope-quoting places beyond the gate: the Issue lists `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` as targets "only if they quote the scope", and they do: `rules/coding.md:94` states the current scope, and `skills/python-lint-typecheck/workflow.md:38,43,55,173` quote the exact command (checked in Step 2). The source Plan testmypy001 (`REQ-002`) established that all seven naming places (the four gate places plus `rules/toolchain.md` and these two) must state the scope identically; this Plan carries that requirement, so the Issue's "four gate places" is corrected to seven naming places throughout.
- Backlog cross-check: the Issue's corrected values re-measure as `tests/tools` 29 and `tests/integration` 48 (matching), but `tests/mcp_servers` 559 (Issue: 556) and `tests/agent` 1085 (Issue: 1096) — already drifted again in both directions (measured 2026-12-25 at plan time). The `rules/toolchain.md` edit therefore records the counts observed at implementation time, not this Plan's snapshot.
- Baselines: bare gate command `uv run mypy --no-namespace-packages --no-incremental` reports `Success: no issues found in 698 source files`; `uv run pytest tests/integration -q` reports 200 passed, 6 skipped in 52.19 s (both measured 2026-12-25 at plan time).

## Problem
New type errors in these test files are invisible to CI, so they accumulate: this backlog slice has held 48-49 errors across two measurement days with no gate failure anywhere, and it is the slice whose `conftest.py` originally forced the `--no-namespace-packages` workaround — adding it back is the structural cleanup the backlog exists for.

## Reason for Change
The cost of enabling the gate grows with the number of hidden errors, and each slice is small enough to review and to revert on its own.

## Implementation Intent
Re-measure the scope, fix the errors with annotations, narrowing and `cast` (types only, no behavior change), then add `tests/integration` to the four gate places and the two scope-quoting files in one commit with the last fix, and update the backlog paragraph and command lines in `rules/toolchain.md`. Fix file by file, re-running mypy on the file after each edit.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages tests/integration` reports no error; every error in the 12 Background-listed files is fixed with annotations, narrowing, or `cast`; the 1 `unused-ignore` suppression is deleted, and `method-assign` errors are fixed by typing the test doubles or their assignment targets rather than suppressing.
- `REQ-002`: No test behavior change: assertions, values, and fixtures stay as they are; a production typing change (`scripts/`) found necessary is reported as a finding, not made here.
- `REQ-003`: `tests/integration` joins the mypy command identically in the four gate places: `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`; the scope statements in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) name it too, so all seven naming places agree (testmypy001 `REQ-002` precedent); the bare `uv run mypy --no-namespace-packages --no-incremental` stays clean; the pre-commit hook entry is not changed.
- `REQ-004`: `rules/toolchain.md` section 2: the backlog paragraph drops the `tests/integration` slice and lists the counts re-measured at implementation time for the remaining slices; section 2's command lines name `tests/integration`, matching the gate places.
- `REQ-005`: No `type: ignore` added without the justified `# type: ignore[code]  # — reason` form (`rules/coding.md`); fix the type instead wherever possible.
- `REQ-006`: The `tests/integration` suite and the full suite results are unchanged from the plan-time baselines; `uv run python tools/run_validation_gates.py` is green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/integration/test_orchestrator_integration.py` | Edit: type-only fixes | 10 errors (`arg-type` 5, `attr-defined` 2, `typeddict-item` 1, `method-assign` 2) — densest file | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_rag_turn_integration.py` | Edit: type-only fixes | 9 errors (`list-item` 4, `arg-type` 2, `method-assign` 1, `assignment` 1, `typeddict-item` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_audit_emission_migration.py` | Edit: type-only fixes | 8 `arg-type` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_agent_mcp_integration.py` | Edit: type-only fixes | 3 errors (`arg-type` 1, `method-assign` 1, `assignment` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_session_recovery.py` | Edit: type-only fixes | 3 `operator` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_replay_directive_across_restart.py` | Edit: type-only fixes | 3 `arg-type` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_production_security_regression.py` | Edit: type-only fixes | 3 errors (`arg-type` 2, `no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_agent_integration.py` | Edit: type-only fixes | 2 `arg-type` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_mcp_transport_crash.py` | Edit: type-only fixes | 2 errors (`method-assign` 1, `assignment` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_audit_recovery_drill.py` | Edit: type-only fixes | 2 errors (`union-attr` 1, `assignment` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_capacity_policy_invariant.py` | Edit: type-only fixes | 2 `arg-type` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/integration/test_rag_llm_integration.py` | Edit: type-only fixes + delete 1 unused suppression | 1 `unused-ignore` error | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `pyproject.toml` | Edit: extend `[tool.mypy] files` | add `tests/integration` entry | `REQ-003` / `AC-2` | `pyproject.toml:131-141`, 8 current entries (checked in Step 2) | bare mypy run; `tests/tools/test_run_validation_gates.py` (gate-definition consumer) | Verified |
| `.github/workflows/ci.yml` | Edit: extend mypy step paths | keep the CI command identical to the other gate places | `REQ-003` / `AC-2` | `ci.yml:27` explicit-path command (checked in Step 2) | CI mypy step; gate drift check | Verified |
| `tox.ini` | Edit: extend typecheck env command | keep identical parity | `REQ-003` / `AC-2` | `tox.ini:30` (checked in Step 2) | tox typecheck env | Verified |
| `tools/_validation_gate_toolchain.py` | Edit: extend mypy gate definition paths | the local gate orchestrator must run the same scope | `REQ-003` / `AC-2` | `mypy` gate definition at `:55-60` (checked in Step 2) | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/coding.md` | Edit: scope statement in Suppression governance | `:94` names the current gate scope verbatim and would go stale | `REQ-003` / `AC-2` | `rules/coding.md:94` quotes the current scope (checked in Step 2) | `check_skill_size.py --headroom rules/coding.md` | Verified |
| `skills/python-lint-typecheck/workflow.md` | Edit: quoted scope mentions and commands | `:38,43,55,173` quote the exact mypy command and would go stale | `REQ-003` / `AC-2` | `skills/python-lint-typecheck/workflow.md:38,43,55,173` (checked in Step 2) | `check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | Verified |
| `rules/toolchain.md` | Edit: backlog paragraph and section 2 command lines | the Issue requires the slice removed from backlog and the command lines to match the gate | `REQ-004` / `AC-5` | section 2 backlog line lists `tests/integration` 49; command line at `:26` (checked in Step 2) | `tools/run_validation_gates.py drift` parity check; `check_skill_size.py --headroom rules/toolchain.md` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| the `scripts/` modules imported by the 12 test files (read-only) | their typed APIs drive the `arg-type`, `method-assign`, and `typeddict-item` errors; production typing changes are out of scope and only reported | `REQ-001`, `REQ-002` |
| `tests/conftest.py` | shared fixture layer imported by these tests; its `:411` fix explains the corrected backlog counts | `REQ-001`, `REQ-004` |
| `tests/integration/conftest.py` | the packaged conftest whose module-name clash motivated `--no-namespace-packages`; confirms no new clash at gate time | `REQ-003` |
| `.pre-commit-config.yaml` | mypy hook runs the bare command (`:18-24`); confirms the hook needs no edit | `REQ-003` |
| `rules/coding.md` (Suppression governance) | the only allowed `type: ignore` justification form | `REQ-005` |
| `skills/python-lint-typecheck/workflow.md` | the fix-at-the-source workflow the implementation follows; quotes the scope at `:38,43,55,173` | `REQ-001`, `REQ-003` |
| `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md` | the source Plan whose decision this slice executes; its `REQ-002` fixes the seven-naming-places parity | `REQ-003`, `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run mypy --no-namespace-packages tests/integration` prints `Success: no issues found`; the 1 unused `type: ignore` suppression is deleted, and any suppression added in the scope is in the justified `# type: ignore[code]  # — reason` form.
- `AC-2` (`REQ-003`): `tests/integration` appears in the mypy path lists of `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`, and the scope statements of `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` name it (all seven naming places agree); the `ci.yml` and `tox.ini` commands are identical strings; `uv run mypy --no-namespace-packages --no-incremental` reports `Success`; `.pre-commit-config.yaml` shows no diff.
- `AC-3` (`REQ-002`, `REQ-005`): the diff touches only annotations, casts, narrowing expressions, and deleted suppression comments — no changed assertion, fixture, or stubbing behavior; `uv run pytest tests/integration -q` still reports 200 passed, 6 skipped.
- `AC-4` (`REQ-006`): the full-suite result matches the plan-time baseline (no new failure) and `uv run python tools/run_validation_gates.py` exits 0.
- `AC-5` (`REQ-004`): `rules/toolchain.md` section 2 no longer lists `tests/integration` in the backlog, quotes the widened command, and records the re-measured remaining-slice counts; `check_skill_size.py --headroom rules/toolchain.md` and `run_validation_gates.py drift` pass.

## Tests
- `REQ-001`, `REQ-006`: the existing `tests/integration` suite (200 passed, 6 skipped) is the behavior-preservation check — it must pass with the same counts before and after; the mypy runs are the correctness check for the type edits (no new test modules: the design adds no runtime branch).
- `REQ-003`: `tests/tools/test_run_validation_gates.py` pins the gate-definition shape and must keep passing with the widened path list; the drift checker verifies `rules/tool-gates.md`/hook parity.

## Documentation Impact
No `docs/*.md` behavioral document changes. The rule/skill files that quote the mypy scope — `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` — are updated as target rows under `REQ-003` (the testmypy001 precedent: all seven naming places agree), alongside `rules/toolchain.md` section 2 under `REQ-004`. `tools/TOOL_DESCRIPTIONS.md` quotes the generic `mypy --no-namespace-packages` flag of `run_refactor_validation.py` but not the gate scope paths (checked with grep in Step 2), so the tool registry is unaffected.

## Assumptions
- Sibling slices: the remaining backlog Issues edit the same gate places and scope-quoting files. Assumption: they are implemented sequentially in the filing order, and each slice's `rules/toolchain.md` edit re-measures the remaining backlog at its own implementation time, so per-Plan count tables need not stay mutually in sync. This Plan carries no ordering dependency on another Plan or Issue.
- Gate overlap judgment (Step 8b, taken after freezing): the seven naming places also appear in the target tables of the Frozen Plans toolcov002 (section 7 only), tmaudit001, tmtools001, and tmdb001. Judged compatible / sequencing-only: each slice appends its own directory to the same lists and drops its own backlog entry; implement slices sequentially to avoid textual conflicts. Measured headrooms at plan time (toolchain 4814 B, coding.md 12704 B, workflow.md 2451 B) cover one slice's few-hundred-byte edits; a slice that lands last should re-measure headroom before editing.
- `tests/integration` needs no package or conftest work: it already has both `__init__.py` and `conftest.py`, and the four-directory gate-add probe shows no duplicate module names (checked in Step 2).
- The `method-assign` (5) and `typeddict-item` (2) errors point at test doubles assigning over typed attributes of `scripts/` classes; fixes are expected local (annotating the double, or `cast` at the assignment). A `scripts/` signature genuinely mistyped for its contract would be reported as a finding under `REQ-002`, not fixed here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether some `method-assign` sites can only be fixed by widening a `scripts/` attribute type, which is out of scope | The error sites' exact shapes were not individually classified at plan time (only codes were counted) | Phase 1 fixes file by file with re-measurement; any site needing a production change is reported under `REQ-002` and the remaining scope still completes | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/integration/test_orchestrator_integration.py` | Modify | Low: type-only edits, one test module | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_rag_turn_integration.py` | Modify | Low: type-only edits, one test module | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_audit_emission_migration.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_agent_mcp_integration.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_session_recovery.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_replay_directive_across_restart.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_production_security_regression.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_agent_integration.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_mcp_transport_crash.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_audit_recovery_drill.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_capacity_policy_invariant.py` | Modify | Low: type-only edits, one test module | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_rag_llm_integration.py` | Modify | Low: type-only edits plus stale-suppression cleanup | 5 | High (100% single author) | not applicable (rsynced) |
| `pyproject.toml` | Modify | Medium: widens mypy scope for CI, tox, pre-commit, and the gate orchestrator | 17 | High (96% single author) | not applicable (not rsynced) |
| `.github/workflows/ci.yml` | Modify | Medium: widens the CI mypy step | 5 | High (100% single author) | not applicable (not rsynced) |
| `tox.ini` | Modify | Low: widens the typecheck env command | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: widens the local mypy gate definition | 3 | High (100% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low: scope sentence update only | 10 | High (97% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low: quoted command updates only | 7 | High (94% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low: section 2 backlog and command text only | 25 | High (99% single author) | not applicable (not rsynced) |

## Design
- Classification: Path B (19 target files; CI and gate configuration change), the same shape as the three slices frozen before it.
- Architecture: two independent layers. Layer 1, the 12 test files: fix each reported error at its use site with annotations, narrowing, or `cast`; delete the 1 `unused-ignore` suppression (mypy already reports it as an error — it masks nothing). The code mix: 25 `arg-type` (call-site shapes into `scripts/` APIs), 5 `method-assign` (annotate or cast the test double's assignment target), 4 `assignment` and 4 `list-item` (container element types), 3 `operator` (operand annotations), 2 `typeddict-item` (complete the TypedDict literal or annotate the source), 2 `attr-defined` and 1 `union-attr` (narrow before access), 1 `no-any-return` (annotate the helper return). Layer 2, the 4 gate places plus the two scope-quoting files plus `rules/toolchain.md`: append `tests/integration` to the existing path lists in one edit per place, keeping all quoted commands byte-identical (testmypy001 `REQ-002` seven-naming-places parity); the pre-commit hook stays untouched (`pass_filenames` false, `.pre-commit-config.yaml:18-24`, checked in Step 2). No `scripts/` production file gains code.
- Dependency graph (Step 5): the 12 test files import `scripts/` modules whose typed APIs drive the errors (read-only context); the gate-config chain (`pyproject.toml` `files` → bare command → hook; `ci.yml`/`tox.ini`/gate-definition parity via `tools/run_validation_gates.py drift`; `rules/toolchain.md:26,32` command quotes; `rules/coding.md:94` and `skills/python-lint-typecheck/workflow.md:38,43,55,173` scope quotes) is identical to the one mapped in the three preceding slice Plans; `rules/tool-gates.md` carries no mypy scope text (grep at plan time), so it needs no edit.
- Order: fix all 12 files to a clean per-directory mypy run first (Phase 1, descending error count), then extend the seven naming places (Phase 2) — adding the directory to the gate before it is clean would red CI.
- Historical analysis (Step 5): `tests/integration` measured 48 (unchanged from the corrected Issue value) on 2026-12-25; it is the only backlog directory already packaged, which is why its gate addition is the probe that validates the packaged-directory path. `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` for the target rows. The tmaudit001, tmtools001, and tmdb001 Plans, frozen earlier in this cycle, are the shape precedents.
- Predictable fallout check (results):
  - Gate-add probe (run at plan time): current gate paths + the four backlog directories → `Found 208 errors in 37 files (checked 908 source files)`, no `Source file found twice` (checked in Step 2).
  - `rules/tool-gates.md`: no mypy Run cell to sync (grep at plan time); `tools/run_validation_gates.py drift` currently reports 55 checkers mapped, hooks in parity.
  - Doc sizes: `check_skill_size.py --headroom` at plan time — `rules/toolchain.md` 4814 B, `rules/coding.md` 12704 B, `skills/python-lint-typecheck/workflow.md` 2451 B headroom; a slice's quote edits are a few hundred bytes.
  - Known-failure baseline: the plan changes no assertions, so `tools/known_test_failures_baseline.txt` entries are unaffected; the `tests/integration` suite baseline is 200 passed, 6 skipped (measured at plan time), including its existing skip markers.
- Operational dependency inspection: N/A — no dependency additions; type-only edits use existing imports.

## Implementation steps
1. **Phase 1: Type-only fixes in the 12 test files**
   - [ ] Fix each error in `tests/integration/test_orchestrator_integration.py`, `tests/integration/test_rag_turn_integration.py`, `tests/integration/test_audit_emission_migration.py`, `tests/integration/test_agent_mcp_integration.py`, `tests/integration/test_session_recovery.py`, `tests/integration/test_replay_directive_across_restart.py`, `tests/integration/test_production_security_regression.py`, `tests/integration/test_agent_integration.py`, `tests/integration/test_mcp_transport_crash.py`, `tests/integration/test_audit_recovery_drill.py`, `tests/integration/test_capacity_policy_invariant.py`, `tests/integration/test_rag_llm_integration.py` with annotations, after reconciling a fresh `uv run mypy --no-namespace-packages tests/integration` run against the Background counts, narrowing, or `cast`; delete the 1 unused `type: ignore` suppression (add a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed); re-run mypy on each file after editing it (`REQ-001`, `REQ-002`, `REQ-005`)
2. **Phase 2: Gate extension and rule update**
   - [ ] Add `tests/integration` to the mypy scope in the four gate places: `pyproject.toml` `[tool.mypy] files`, `.github/workflows/ci.yml` mypy step, `tox.ini` typecheck env command, and the `mypy` gate definition paths in `tools/_validation_gate_toolchain.py`, keeping the explicit commands identical; update the quoted scope in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) to match; the pre-commit hook entry stays unchanged (`REQ-003`)
   - [ ] Update `rules/toolchain.md` section 2: drop `tests/integration` from the backlog sentence, record the remaining-slice counts re-measured at implementation time, and extend section 2's quoted command lines with `tests/integration`; then `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and `uv run python tools/run_validation_gates.py drift` (`REQ-004`)
3. **Phase 3: Verification**
   - [ ] Run `uv run mypy --no-namespace-packages tests/integration` (expect clean), `uv run mypy --no-namespace-packages --no-incremental` (expect Success on the widened file set), `uv run pytest tests/integration -q`, `uv run python tools/run_validation_gates.py`, and the full suite; no `scripts/` or deploy file changed, so no deploy step applies — the scripts-touching gate set is verified via `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`, which skips `diff-cover` per `rules/toolchain.md` section 7 when no `scripts/` file changed (`REQ-006`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/integration` typing | Static check | `uv run mypy --no-namespace-packages tests/integration` | `Success: no issues found` | 48 errors in 12 files, 26 source files (measured 2026-12-25 at plan time) |
| Gate-add conftest/stem probe | Static check | `uv run mypy --no-namespace-packages <current gate paths> tests/integration` | No `Source file found twice`; only backlog errors before Phase 1 | four-directory probe today: 208 errors in 37 files, 908 source files, no clash (probe 2026-12-25 at plan time) |
| Bare gate command | Static check | `uv run mypy --no-namespace-packages --no-incremental` | `Success: no issues found` on the widened file set | `Success: no issues found in 698 source files` (2026-12-25) |
| `tests/integration` suite | Unit | `uv run pytest tests/integration -q` | 200 passed, 6 skipped, unchanged counts | 200 passed, 6 skipped in 52.19 s (2026-12-25) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run) |
| Gate parity | Static check | `uv run python tools/run_validation_gates.py drift` | All checkers mapped, hooks in parity | `OK: 55 rules/tool-gates.md checker(s) all mapped; pre-commit hooks in parity` (2026-12-25) |
| Doc sizes of the edited rule/skill files | Static check | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`; `--headroom rules/coding.md`; `--headroom skills/python-lint-typecheck/workflow.md` | No finding after the edits | headroom 4814 B / 12704 B / 2451 B (2026-12-25) |

## Risks
- **Risk**: `method-assign` sites (5) may trace to genuinely narrow `scripts/` attribute types that a test double legitimately overrides, whose clean fix is a production annotation change out of scope → **Mitigation**: annotate or `cast` at the test-double definition; a site that truly needs a production change is reported under `REQ-002` as a follow-up Issue (UNK-01), not bent.
- **Risk**: the remaining backlog slices edit the same seven naming places, so concurrent implementation creates textual conflicts and stale count claims → **Mitigation**: implement slices sequentially in the filing order; each slice re-measures the remaining backlog at implementation time before its `rules/toolchain.md` edit (recorded in `Assumptions`).
- **Risk**: error counts drift between plan time and implementation (the sibling backlog moved 556 → 559 and 1096 → 1085 within one day) → **Mitigation**: Phase 1's first action is a fresh re-measurement; the Requirement, not the count table, defines done.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Type-only fixes in the 12 test files | Completed | — | 20261226-082237 | Phase 1 |
| 2 | Gate extension and rule update | Completed | — | 20261226-082237 | Phase 2 |
| 3 | Verification runs | Completed | 20261226-082237 | 20261226-082237 | 2026-12-26 end-of-batch: tests/integration mypy 48->0; pytest 200 passed 6 skipped; primary mypy Success (923 files); drift/skill-size/gates Pass; full suite 21164 passed, 12 skipped, 0 failed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-235901_01_tests_integration_test_orchestrator_integration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_02_tests_integration_test_rag_turn_integration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_03_tests_integration_test_audit_emission_migration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_04_tests_integration_test_agent_mcp_integration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_05_tests_integration_test_session_recovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_06_tests_integration_test_replay_directive_across_restart.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_07_tests_integration_test_production_security_regression.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_08_tests_integration_test_agent_integration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_09_tests_integration_test_mcp_transport_crash.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_10_tests_integration_test_audit_recovery_drill.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_11_tests_integration_test_capacity_policy_invariant.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_12_tests_integration_test_rag_llm_integration.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235901_13_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235901_14_.github_workflows_ci.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235901_15_tox.ini.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235901_16_tools__validation_gate_toolchain.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235901_17_rules_coding.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235901_18_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235901_19_rules_toolchain.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-203646_tmintg001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 21:32
- **Evidence revision**: 0e0a2032a95190b147d2f07bf942bbe3d1e8030f
- **Related target files**: `tests/integration/test_orchestrator_integration.py`, `tests/integration/test_rag_turn_integration.py`, `tests/integration/test_audit_emission_migration.py`, `tests/integration/test_agent_mcp_integration.py`, `tests/integration/test_session_recovery.py`, `tests/integration/test_replay_directive_across_restart.py`, `tests/integration/test_production_security_regression.py`, `tests/integration/test_agent_integration.py`, `tests/integration/test_mcp_transport_crash.py`, `tests/integration/test_audit_recovery_drill.py`, `tests/integration/test_capacity_policy_invariant.py`, `tests/integration/test_rag_llm_integration.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `rules/coding.md`, `skills/python-lint-typecheck/workflow.md`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_orchestrator_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_orchestrator_integration.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_orchestrator_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_orchestrator_integration.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_orchestrator_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_orchestrator_integration.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_rag_turn_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_rag_turn_integration.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_rag_turn_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_rag_turn_integration.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_rag_turn_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_rag_turn_integration.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_audit_emission_migration.py` | 1 | AC-1, AC-3 | `tests/integration/test_audit_emission_migration.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_audit_emission_migration.py` | 1 | AC-1, AC-3 | `tests/integration/test_audit_emission_migration.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_audit_emission_migration.py` | 1 | AC-1, AC-3 | `tests/integration/test_audit_emission_migration.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_agent_mcp_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_agent_mcp_integration.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_agent_mcp_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_agent_mcp_integration.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_agent_mcp_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_agent_mcp_integration.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_session_recovery.py` | 1 | AC-1, AC-3 | `tests/integration/test_session_recovery.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_session_recovery.py` | 1 | AC-1, AC-3 | `tests/integration/test_session_recovery.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_session_recovery.py` | 1 | AC-1, AC-3 | `tests/integration/test_session_recovery.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_replay_directive_across_restart.py` | 1 | AC-1, AC-3 | `tests/integration/test_replay_directive_across_restart.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_replay_directive_across_restart.py` | 1 | AC-1, AC-3 | `tests/integration/test_replay_directive_across_restart.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_replay_directive_across_restart.py` | 1 | AC-1, AC-3 | `tests/integration/test_replay_directive_across_restart.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_production_security_regression.py` | 1 | AC-1, AC-3 | `tests/integration/test_production_security_regression.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_production_security_regression.py` | 1 | AC-1, AC-3 | `tests/integration/test_production_security_regression.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_production_security_regression.py` | 1 | AC-1, AC-3 | `tests/integration/test_production_security_regression.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_agent_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_agent_integration.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_agent_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_agent_integration.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_agent_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_agent_integration.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_mcp_transport_crash.py` | 1 | AC-1, AC-3 | `tests/integration/test_mcp_transport_crash.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_mcp_transport_crash.py` | 1 | AC-1, AC-3 | `tests/integration/test_mcp_transport_crash.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_mcp_transport_crash.py` | 1 | AC-1, AC-3 | `tests/integration/test_mcp_transport_crash.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_audit_recovery_drill.py` | 1 | AC-1, AC-3 | `tests/integration/test_audit_recovery_drill.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_audit_recovery_drill.py` | 1 | AC-1, AC-3 | `tests/integration/test_audit_recovery_drill.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_audit_recovery_drill.py` | 1 | AC-1, AC-3 | `tests/integration/test_audit_recovery_drill.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_capacity_policy_invariant.py` | 1 | AC-1, AC-3 | `tests/integration/test_capacity_policy_invariant.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_capacity_policy_invariant.py` | 1 | AC-1, AC-3 | `tests/integration/test_capacity_policy_invariant.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_capacity_policy_invariant.py` | 1 | AC-1, AC-3 | `tests/integration/test_capacity_policy_invariant.py` | Explicit in issue |
| REQ-001 | Summary; Problem (48 errors while ungated); Required Changes (fix with types only; unused ignore deleted) | `tests/integration/test_rag_llm_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_rag_llm_integration.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/integration/test_rag_llm_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_rag_llm_integration.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/integration/test_rag_llm_integration.py` | 1 | AC-1, AC-3 | `tests/integration/test_rag_llm_integration.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `pyproject.toml` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `.github/workflows/ci.yml` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tox.ini` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tools/_validation_gate_toolchain.py` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `rules/coding.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `skills/python-lint-typecheck/workflow.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-004 | Required Changes (update rules/toolchain.md backlog and commands); Documentation Impact | `rules/toolchain.md` | 2, 3 | AC-5 | N/A | Explicit in issue |
| REQ-006 | Acceptance Criteria (full suite unchanged); Testing Expectations | N/A: verification only, no file row | 3 | AC-4 | pytest tests/integration; full-suite run; run_validation_gates.py | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-235901 -->
