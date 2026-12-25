## Goal
- Make `tests/audit_store` mypy-clean with type-only edits and move it from the measured backlog into the mypy gate, so CI sees new type errors in these test files.

## Priority
Low

## Scope
- **In-Scope**: type-only fixes in the 5 `tests/audit_store` test files that currently report errors; adding `tests/audit_store` to the mypy command in the four gate places and updating the scope quotes in `rules/coding.md` and `skills/python-lint-typecheck/workflow.md`; updating the backlog paragraph and command lines in `rules/toolchain.md` section 2; verification runs (targeted mypy, targeted pytest, gates, one full-suite run).
- **Out-of-Scope**: other test directories and files; `scripts/`/production typing (a needed production typing change is reported, not made); mypy options other than `files`; the `pyright` run; the pre-commit hook entry (it runs the bare command and is not to change until `NC-022` is decided).
- **Dependencies**: N/A: none at plan time; implementation sequencing against the sibling backlog slices (they edit the same gate places and scope-quoting files) is recorded in `Assumptions`.

## Background
`rules/toolchain.md` section 2 records the decision to extend the mypy gate to test code in steps (the Plan testmypy001, implemented 2026-12-25) and the measured per-directory backlog. The gate now covers `scripts/`, `tools/`, `tests/eventbus`, `tests/deploy`, `tests/docs` and three named test files. Each remaining directory is cleared and added on its own, because one run over all of `tests/` stops on duplicate `conftest` modules. This Issue is one slice of that backlog.

Verification update (re-verified in this cycle's Step 2 and the same-cycle backlog re-measurement; corrected numbers supersede the Issue's Problem):

- The Issue's count is stale: `uv run mypy --no-namespace-packages tests/audit_store` now reports 27 errors in 5 files (Issue: 24). Codes now: `arg-type` 17, `syntax` 6, `method-assign` 2, `union-attr` 1, `assignment` 1. Per file: `test_writer_server.py` 9 (Issue said 6), `test_store.py` 9, `test_events.py` 5, `test_maintenance_cli.py` 3, `test_capacity.py` 1 (measured 2026-12-25 at plan time). The file list is unchanged; the growth traces to five `refactor(audit-store)` commits after the Issue's measurement, latest `41f3278e9` (checked in Step 2).
- The four gate places are as the Issue describes: `pyproject.toml` `[tool.mypy] files` lists 8 entries (`pyproject.toml:131-141`); `.github/workflows/ci.yml:27` and `tox.ini:30` carry identical explicit-path commands; `tools/_validation_gate_toolchain.py:55-60` holds the `mypy` gate definition (checked in Step 2). The pre-commit mypy hook (`.pre-commit-config.yaml:18-24`) runs the bare `uv run mypy --no-namespace-packages --no-incremental` with `pass_filenames` false, which reads `files` from `pyproject.toml`, so it needs no edit and inherits the addition (checked in Step 2).
- Scope-quoting places beyond the gate: the Issue lists `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` as targets "only if they quote the scope", and they do: `rules/coding.md:94` states the current scope, and `skills/python-lint-typecheck/workflow.md:38,43,55,173` quote the exact command (checked in Step 2). The source Plan testmypy001 (`REQ-002`) established that all seven naming places (the four gate places plus `rules/toolchain.md` and these two) must state the scope identically; this Plan carries that requirement, so the Issue's "four gate places" is corrected to seven naming places throughout.
- Bare-command baseline: `uv run mypy --no-namespace-packages --no-incremental` currently reports `Success: no issues found in 698 source files`; `tools/run_validation_gates.py drift` reports 55 checkers mapped, hooks in parity (measured 2026-12-25 at plan time).
- Backlog cross-check for the `rules/toolchain.md` edit: re-measurement of the other backlog directories gives `tests/tools` 29, `tests/integration` 48 (matching the Issue's corrected values), but `tests/mcp_servers` 559 and `tests/agent` 1085 — the Issue's "current values 556 / 1096" are already stale in both directions (checked in Step 2, measured 2026-12-25 at plan time). The Plan's `rules/toolchain.md` edit therefore records the re-measured figures it observed, not the Issue's numbers.

## Problem
New type errors in these test files are invisible to CI, so they accumulate: the scope already moved from 24 to 27 errors between the backlog measurement and this Plan, with no gate failure anywhere.

## Reason for Change
The cost of enabling the gate grows with the number of hidden errors, and each slice is small enough to review and to revert on its own.

## Implementation Intent
Re-measure the scope, fix the errors with annotations, narrowing and `cast` (types only, no behavior change), then add `tests/audit_store` to the four gate places and the two scope-quoting files in one commit with the last fix, and update the backlog paragraph and command lines in `rules/toolchain.md`. Fix file by file, re-running mypy on the file after each edit.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages tests/audit_store` reports no error; every error in the 5 Background-listed files is fixed with annotations, narrowing, or `cast`; an existing `type: ignore` that mypy reports as unused is deleted, not kept.
- `REQ-002`: No test behavior change: assertions, values, and fixtures stay as they are; a production typing change (`scripts/`) found necessary is reported as a finding, not made here.
- `REQ-003`: `tests/audit_store` joins the mypy command identically in the four gate places: `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`; the scope statements in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) name it too, so all seven naming places agree (testmypy001 `REQ-002` precedent); the bare `uv run mypy --no-namespace-packages --no-incremental` stays clean; the pre-commit hook entry is not changed.
- `REQ-004`: `rules/toolchain.md` section 2: the backlog paragraph drops the `tests/audit_store` slice and lists the corrected re-measured counts for the remaining slices; section 2's command lines name `tests/audit_store`, matching the four gate places.
- `REQ-005`: No `type: ignore` added without the justified `# type: ignore[code]  # — reason` form (`rules/coding.md`); fix the type instead wherever possible.
- `REQ-006`: The `tests/audit_store` suite and the full suite results are unchanged from the plan-time baselines; `uv run python tools/run_validation_gates.py` is green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/audit_store/test_writer_server.py` | Edit: type-only fixes | 9 mypy errors (arg-type 6, syntax 2, union-attr 1) — most of the scope growth | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/audit_store/test_store.py` | Edit: type-only fixes | 9 mypy errors (arg-type 4, syntax 3, method-assign 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/audit_store/test_events.py` | Edit: type-only fixes | 5 mypy errors (arg-type 4, syntax 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/audit_store/test_maintenance_cli.py` | Edit: type-only fixes | 3 mypy errors (arg-type 2, assignment 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/audit_store/test_capacity.py` | Edit: type-only fixes | 1 mypy error (arg-type) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `pyproject.toml` | Edit: extend `[tool.mypy] files` | add `tests/audit_store` entry | `REQ-003` / `AC-2` | `pyproject.toml:131-141`, 8 current entries (checked in Step 2) | bare mypy run; `tests/tools/test_run_validation_gates.py` (gate-definition consumer) | Verified |
| `.github/workflows/ci.yml` | Edit: extend mypy step paths | keep the CI command identical to the other gate places | `REQ-003` / `AC-2` | `ci.yml:27` explicit-path command (checked in Step 2) | CI mypy step; gate drift check | Verified |
| `tox.ini` | Edit: extend typecheck env command | keep identical parity | `REQ-003` / `AC-2` | `tox.ini:30` (checked in Step 2) | tox typecheck env | Verified |
| `tools/_validation_gate_toolchain.py` | Edit: extend mypy gate definition paths | the local gate orchestrator must run the same scope | `REQ-003` / `AC-2` | `mypy` gate definition at `:55-60` (checked in Step 2) | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/coding.md` | Edit: scope statement in Suppression governance | `:94` names the current gate scope verbatim and would go stale | `REQ-003` / `AC-2` | `rules/coding.md:94` quotes the current scope (checked in Step 2) | `check_skill_size.py --headroom rules/coding.md` | Verified |
| `skills/python-lint-typecheck/workflow.md` | Edit: quoted scope mentions and commands | `:38,43,55,173` quote the exact mypy command and would go stale | `REQ-003` / `AC-2` | `skills/python-lint-typecheck/workflow.md:38,43,55,173` (checked in Step 2) | `check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | Verified |
| `rules/toolchain.md` | Edit: backlog paragraph and section 2 command lines | the Issue requires the slice removed from backlog and the command lines to match the gate | `REQ-004` / `AC-5` | section 2 backlog line lists `tests/audit_store` 24; command line at `:26` (checked in Step 2) | `tools/run_validation_gates.py drift` parity check; `check_skill_size.py --headroom rules/toolchain.md` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/` modules imported by the 5 test files | the typed APIs the tests call; source of the arg-type/union-attr errors (read-only; production changes out of scope) | `REQ-001`, `REQ-002` |
| `.pre-commit-config.yaml` | mypy hook runs the bare command (`:18-24`); confirms the hook needs no edit | `REQ-003` |
| `tests/conftest.py` | shared fixture layer of these tests; its `:411` fix explains the corrected sibling-slice counts | `REQ-001`, `REQ-004` |
| `rules/coding.md` (Suppression governance) | the only allowed `type: ignore` justification form | `REQ-005` |
| `skills/python-lint-typecheck/workflow.md` | the fix-at-the-source workflow the implementation follows; checked for a quoted scope | `REQ-001`, `REQ-004` |
| `rules/tool-gates.md` (mypy Run cell) | gate-table row the drift check compares with hooks and the toolchain definition | `REQ-003`, `REQ-004` |
| `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md` | the source Plan whose decision this slice executes | `REQ-003`, `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run mypy --no-namespace-packages tests/audit_store` prints `Success: no issues found`; the only suppression added anywhere in the scope is in the justified `# type: ignore[code]  # — reason` form, and the 6 malformed `type: ignore` comments are gone.
- `AC-2` (`REQ-003`): `tests/audit_store` appears in the mypy path lists of `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`, and the scope statements of `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` name it (all seven naming places agree); the `ci.yml` and `tox.ini` commands are identical strings; `uv run mypy --no-namespace-packages --no-incremental` reports `Success`; `.pre-commit-config.yaml` shows no diff.
- `AC-3` (`REQ-002`, `REQ-005`): the diff touches only annotations, casts, narrowing expressions, and deleted/justified suppression comments — no changed assertion, fixture, or stubbing behavior; `uv run pytest tests/audit_store -q` still reports 606 passed.
- `AC-4` (`REQ-006`): the full-suite result matches the plan-time baseline (no new failure) and `uv run python tools/run_validation_gates.py` exits 0.
- `AC-5` (`REQ-004`): `rules/toolchain.md` section 2 no longer lists `tests/audit_store` in the backlog, quotes the widened command, and records the re-measured remaining-slice counts; `check_skill_size.py --headroom rules/toolchain.md` and `run_validation_gates.py drift` pass.

## Tests
- `REQ-001`, `REQ-006`: the existing `tests/audit_store` suite (606 tests) is the behavior-preservation check — it must pass unchanged before and after; the mypy runs are the correctness check for the type edits themselves (no new test modules: the design adds no runtime branch).
- `REQ-003`: `tests/tools/test_run_validation_gates.py` pins the gate-definition shape and must keep passing with the widened path list; the drift checker verifies `rules/tool-gates.md`/hook parity.

## Documentation Impact
No `docs/*.md` behavioral document changes. The rule/skill files that quote the mypy scope — `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` — are updated as target rows under `REQ-003` (the testmypy001 precedent: all seven naming places agree), alongside `rules/toolchain.md` section 2 under `REQ-004`. `tools/TOOL_DESCRIPTIONS.md` quotes the generic `mypy --no-namespace-packages` flag of `run_refactor_validation.py` but not the gate scope paths (checked with grep in Step 2), so the tool registry is unaffected.

## Assumptions
- Sibling slices: the 14 remaining backlog Issues edit the same four gate places and the same `rules/toolchain.md` backlog sentence. Assumption: they are implemented sequentially in the filing order, and each slice's `rules/toolchain.md` edit re-measures the remaining backlog at its own implementation time, so per-Plan count tables need not stay mutually in sync. This Plan carries no ordering dependency on another Plan or Issue.
- Gate overlap judgment (Step 8b, taken after freezing): `rules/toolchain.md` also appears in the target table of the Frozen Plan toolcov002 (coverage-scope decision record). Judged compatible: that Plan edits section 7 (coverage commands) and this Plan edits section 2 (mypy scope); no shared lines, and the measured 4814 B headroom covers both edits.
- Adding `tests/audit_store` to the gate introduces no `conftest` clash because `tests/audit_store/__init__.py` namespaces its modules (probed at plan time, 723 source files, no `Source file found twice`). By contrast `tests/mcp_servers` has a `conftest.py` without a package `__init__.py`; its slices must probe this before gate addition (recorded as a Design note, not this Plan's scope).
- Type fixes are expected to be local to the call sites; a `scripts/audit_store` API genuinely mistyped for the tests' usage would be reported as a finding under `REQ-002`, not fixed here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | What types the 6 malformed `type: ignore` comments were suppressing; deleting them may reveal more than the 27 currently reported errors | The original suppression intent in the 5 files' history is undocumented | Phase 1 fixes each site's underlying type and re-runs mypy per file; the re-measured count is authoritative at implementation time | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/audit_store/test_writer_server.py` | Modify | Low: type-only edits, one test module | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_store.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_events.py` | Modify | Low: type-only edits, one test module | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_cli.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/audit_store/test_capacity.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `pyproject.toml` | Modify | Medium: widens mypy scope for CI, tox, pre-commit, and the gate orchestrator | 17 | High (96% single author) | not applicable (not rsynced) |
| `.github/workflows/ci.yml` | Modify | Medium: widens the CI mypy step | 5 | High (100% single author) | not applicable (not rsynced) |
| `tox.ini` | Modify | Low: widens the typecheck env command | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: widens the local mypy gate definition | 3 | High (100% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low: section 2 backlog and command text only | 25 | High (99% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low: scope sentence update only | 10 | High (97% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low: quoted command updates only | 7 | High (94% single author) | not applicable (not rsynced) |

## Design
- Classification: Path B (10 target files; CI and gate configuration change), consistent with the source Plan testmypy001 ("ten files, CI and the pre-commit gate change").
- Architecture: two independent layers. Layer 1, the 5 test files: fix each reported error at its use site with annotations, narrowing, `cast`, or — for the 6 `Invalid "type: ignore" comment` syntax errors — fixing the underlying type and deleting the malformed comment rather than restyling it, per `rules/coding.md` Suppression governance (fix the type instead wherever possible). Layer 2, the 4 gate places plus the two scope-quoting files plus `rules/toolchain.md`: append `tests/audit_store` to the existing path lists in one edit per place, keeping the explicit-path commands byte-identical to each other and the scope statements of `rules/coding.md:94` and `skills/python-lint-typecheck/workflow.md:38,43,55,173` in step — testmypy001 `REQ-002` made seven naming places the parity set; the pre-commit hook stays untouched because it runs the bare command with `pass_filenames` false, reading `files` from `pyproject.toml` (`.pre-commit-config.yaml:18-24`, checked in Step 2). No `scripts/` file changes, so production typing APIs are read-only context.
- Dependency graph (Step 5): the 5 test files import `scripts/audit_store` modules (their typed APIs are the source of the `arg-type`/`union-attr` errors); `tools/_validation_gate_toolchain.py`'s mypy gate definition, `ci.yml`, `tox.ini`, and the `pyproject.toml` `files` list must stay mutually identical — the drift checker and `tests/tools/test_run_validation_gates.py` consume the toolchain definition; `rules/tool-gates.md` carries no mypy scope text (grep found no mypy row, checked in Step 5), so it needs no edit; `rules/toolchain.md` section 2 quotes the command and the backlog and must match the gate places after the change; `rules/coding.md:94` and `skills/python-lint-typecheck/workflow.md:38,43,55,173` quote the scope text and command respectively and must name `tests/audit_store` too (checked in Step 2).
- Order: fix all 5 test files to a clean per-directory mypy run first (Phase 1), then extend the gate (Phase 2) — adding the directory to the gate before it is clean would red CI. Within Phase 1, fix files in descending error count (the Background list order) and re-run mypy on the file after each edit so each fix is confirmed in isolation.
- Historical analysis (Step 5): `git log -- tests/audit_store` shows five `refactor(audit-store)` commits between the Issue's measurement and this Plan (latest `41f3278e9`), which raised the scope 24 → 27 errors — the backlog grows while ungated, the Plan's core rationale. `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` for the target rows.
- Predictable fallout check (results):
  - Gate-add probe (run at plan time): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/rag/ingestion/test_chunk_splitter.py tests/rag/test_rag_stages.py tests/audit_store` reports `Found 27 errors in 5 files (checked 723 source files)` — all errors inside `tests/audit_store`, no `Source file found twice`: `tests/audit_store/__init__.py` exists so its `conftest`-free modules are namespaced (checked in Step 2/5). Sibling-slice warning recorded in `Assumptions`: `tests/mcp_servers` has a `conftest.py` but no package `__init__.py`, so its slices must re-probe before gate addition.
  - `rules/tool-gates.md`: no mypy Run cell to sync (grep at plan time); `tools/run_validation_gates.py drift` currently reports 55 checkers mapped, hooks in parity.
  - `rules/toolchain.md` size: `check_skill_size.py --headroom` reports 15666 B against a 20480 B ceiling (headroom 4814 B) at plan time; the backlog-paragraph and command-line edits are a few hundred bytes.
  - Known-failure baseline: the plan changes no assertions, so `tools/known_test_failures_baseline.txt` entries are unaffected; the `tests/audit_store` suite baseline is 606 passed (measured at plan time).
- Operational dependency inspection: N/A — no dependency additions; type-only edits use existing imports.

## Implementation steps
1. **Phase 1: Type-only fixes in the 5 test files**
   - [ ] Fix each error in `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_store.py`, `tests/audit_store/test_events.py`, `tests/audit_store/test_maintenance_cli.py`, `tests/audit_store/test_capacity.py` with annotations, narrowing, or `cast`, after reconciling a fresh `uv run mypy --no-namespace-packages tests/audit_store` run against the Background counts; delete the 6 malformed `type: ignore` comments after fixing their underlying types (add a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed); re-run mypy on each file after editing it (`REQ-001`, `REQ-002`, `REQ-005`)
2. **Phase 2: Gate extension and rule update**
   - [ ] Add `tests/audit_store` to the mypy scope in the four gate places: `pyproject.toml` `[tool.mypy] files`, `.github/workflows/ci.yml` mypy step, `tox.ini` typecheck env command, and the `mypy` gate definition paths in `tools/_validation_gate_toolchain.py`, keeping the explicit commands identical; update the quoted scope in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) to match; the pre-commit hook entry stays unchanged (`REQ-003`)
   - [ ] Update `rules/toolchain.md` section 2: drop `tests/audit_store 24` from the backlog sentence, record the re-measured counts for the remaining slices, and extend section 2's quoted command lines with `tests/audit_store`; then `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and `uv run python tools/run_validation_gates.py drift` (`REQ-004`)
3. **Phase 3: Verification**
   - [ ] Run `uv run mypy --no-namespace-packages tests/audit_store` (expect clean), `uv run mypy --no-namespace-packages --no-incremental` (expect Success on the widened file set), `uv run pytest tests/audit_store -q`, `uv run python tools/run_validation_gates.py`, and the full suite; no `scripts/` or deploy file changed, so no deploy step applies — the scripts-touching gate set is verified via `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`, which skips `diff-cover` per `rules/toolchain.md` section 7 when no `scripts/` file changed (`REQ-006`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/audit_store` typing | Static check | `uv run mypy --no-namespace-packages tests/audit_store` | `Success: no issues found` | 27 errors in 5 files (measured 2026-12-25 at plan time) |
| Gate-add conftest probe | Static check | `uv run mypy --no-namespace-packages <current gate paths> tests/audit_store` | No `Source file found twice`; only audit_store errors before Phase 1 | `checked 723 source files`, all 27 errors inside `tests/audit_store` (probe 2026-12-25 at plan time) |
| Bare gate command | Static check | `uv run mypy --no-namespace-packages --no-incremental` | `Success: no issues found` on the widened file set | `Success: no issues found in 698 source files` (2026-12-25) |
| `tests/audit_store` suite | Unit | `uv run pytest tests/audit_store -q` | 606 passed, unchanged counts | 606 passed in 17.55 s (2026-12-25) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run) |
| Gate parity | Static check | `uv run python tools/run_validation_gates.py drift` | All checkers mapped, hooks in parity | `OK: 55 rules/tool-gates.md checker(s) all mapped; pre-commit hooks in parity` (2026-12-25) |
| `rules/toolchain.md` size | Static check | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | No finding after the section 2 edit | 15666 B, ceiling 20480 B, headroom 4814 B (2026-12-25) |
| Quote-file sizes | Static check | `uv run python tools/check_skill_size.py --headroom rules/coding.md`; `uv run python tools/check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | No finding after the quote edits | `rules/coding.md`: 7776 B, headroom 12704 B; `skills/python-lint-typecheck/workflow.md`: 18029 B, headroom 2451 B (2026-12-25) |

## Risks
- **Risk**: the 6 `Invalid "type: ignore" comment` syntax errors currently mask the real types underneath, so deleting them can surface additional errors → **Mitigation**: fix each underlying type first (annotations/narrowing/`cast`), then delete the comment and re-run mypy per file; a justified `# type: ignore[code]  # — reason` form is the fallback only where the type cannot be fixed (`rules/coding.md`).
- **Risk**: the `method-assign` errors in `tests/audit_store/test_store.py` come from tests assigning stubs to instance methods, and a type-only fix could tempt a behavior change → **Mitigation**: keep the assignment runtime-identical (annotate the target or `cast`), never rewrite the stubbing mechanism; record a follow-up Issue if no behavior-preserving typing fix exists.
- **Risk**: the 14 sibling backlog slices edit the same four gate places and the same `rules/toolchain.md` backlog sentence, so concurrent implementation creates textual conflicts and stale count claims → **Mitigation**: implement slices sequentially in the filing order; each slice re-measures the remaining backlog at implementation time before its `rules/toolchain.md` edit (recorded in `Assumptions`).
- **Risk**: error counts drift between plan time and implementation (this scope already grew 24 → 27) → **Mitigation**: Phase 1's first action is a fresh re-measurement; the Requirement, not the count table, defines done.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Type-only fixes in the 5 test files | Completed | — | 20261226-072007 | Phase 1 |
| 2 | Gate extension and rule update | Completed | — | 20261226-071715 | Phase 2 |
| 3 | Verification runs | Completed | 20261226-071714 | 20261226-071714 | 2026-12-26 end-of-batch: tests/audit_store mypy 27->0; pytest 606=606 vs HEAD; primary mypy Success (725 files); drift/skill-size/gates Pass; full suite 21164 passed, 12 skipped, 0 failed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-235245_01_tests_audit_store_test_writer_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235245_02_tests_audit_store_test_store.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235245_03_tests_audit_store_test_events.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235245_04_tests_audit_store_test_maintenance_cli.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235245_05_tests_audit_store_test_capacity.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-235245_06_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235245_07_.github_workflows_ci.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235245_08_tox.ini.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235245_09_tools__validation_gate_toolchain.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235245_10_rules_coding.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235245_11_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-235245_12_rules_toolchain.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-203645_tmaudit001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 21:03
- **Evidence revision**: d71ac4c52825e992c8dd699cc03ffe9a3a87603c
- **Related target files**: `tests/audit_store/test_writer_server.py`, `tests/audit_store/test_store.py`, `tests/audit_store/test_events.py`, `tests/audit_store/test_maintenance_cli.py`, `tests/audit_store/test_capacity.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `rules/toolchain.md`, `rules/coding.md`, `skills/python-lint-typecheck/workflow.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Problem (counts grew while ungated); Required Changes (fix with types only) | `tests/audit_store/test_writer_server.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-002 | Required Changes (types only, no behavior change); Out-of-Scope (production typing reported, not fixed) | `tests/audit_store/test_writer_server.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-005 | Required Changes (no type: ignore added only to pass, per the testmypy001 decision quoted in Background) | `tests/audit_store/test_writer_server.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-001 | Summary; Problem (counts grew while ungated); Required Changes (fix with types only) | `tests/audit_store/test_store.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_store.py` | Explicit in issue |
| REQ-002 | Required Changes (types only, no behavior change); Out-of-Scope (production typing reported, not fixed) | `tests/audit_store/test_store.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_store.py` | Explicit in issue |
| REQ-005 | Required Changes (no type: ignore added only to pass, per the testmypy001 decision quoted in Background) | `tests/audit_store/test_store.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_store.py` | Explicit in issue |
| REQ-001 | Summary; Problem (counts grew while ungated); Required Changes (fix with types only) | `tests/audit_store/test_events.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_events.py` | Explicit in issue |
| REQ-002 | Required Changes (types only, no behavior change); Out-of-Scope (production typing reported, not fixed) | `tests/audit_store/test_events.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_events.py` | Explicit in issue |
| REQ-005 | Required Changes (no type: ignore added only to pass, per the testmypy001 decision quoted in Background) | `tests/audit_store/test_events.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_events.py` | Explicit in issue |
| REQ-001 | Summary; Problem (counts grew while ungated); Required Changes (fix with types only) | `tests/audit_store/test_maintenance_cli.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_maintenance_cli.py` | Explicit in issue |
| REQ-002 | Required Changes (types only, no behavior change); Out-of-Scope (production typing reported, not fixed) | `tests/audit_store/test_maintenance_cli.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_maintenance_cli.py` | Explicit in issue |
| REQ-005 | Required Changes (no type: ignore added only to pass, per the testmypy001 decision quoted in Background) | `tests/audit_store/test_maintenance_cli.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_maintenance_cli.py` | Explicit in issue |
| REQ-001 | Summary; Problem (counts grew while ungated); Required Changes (fix with types only) | `tests/audit_store/test_capacity.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_capacity.py` | Explicit in issue |
| REQ-002 | Required Changes (types only, no behavior change); Out-of-Scope (production typing reported, not fixed) | `tests/audit_store/test_capacity.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_capacity.py` | Explicit in issue |
| REQ-005 | Required Changes (no type: ignore added only to pass, per the testmypy001 decision quoted in Background) | `tests/audit_store/test_capacity.py` | 1 | AC-1, AC-3 | `tests/audit_store/test_capacity.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate); Acceptance Criteria (gate parity) | `pyproject.toml` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate); Acceptance Criteria (gate parity) | `.github/workflows/ci.yml` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate); Acceptance Criteria (gate parity) | `tox.ini` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate); Acceptance Criteria (gate parity) | `tools/_validation_gate_toolchain.py` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate); Acceptance Criteria (gate parity) | `rules/coding.md` | 2 | AC-2 | `check_skill_size.py --headroom rules/coding.md` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate); Acceptance Criteria (gate parity) | `skills/python-lint-typecheck/workflow.md` | 2 | AC-2 | `check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate); Acceptance Criteria (gate parity) | `tools/_validation_gate_toolchain.py` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-004 | Required Changes (update rules/toolchain.md backlog and commands) | `rules/toolchain.md` | 2, 3 | AC-5 | N/A | Explicit in issue |
| REQ-006 | Testing Expectations (suite unchanged; gates green) | N/A: verification only, no file row | 3 | AC-4 | pytest tests/audit_store; full-suite run; run_validation_gates.py | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-235245 -->
