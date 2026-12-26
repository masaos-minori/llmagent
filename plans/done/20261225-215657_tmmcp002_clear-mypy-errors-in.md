## Goal
- Make `tests/mcp_servers/github` and `tests/mcp_servers/cicd` mypy-clean with type-only edits and move them from the measured backlog into the mypy gate, so CI sees new type errors in these test files.

## Priority
Low

## Scope
- **In-Scope**: type-only fixes in the 14 `tests/mcp_servers/github` and `tests/mcp_servers/cicd` test files that currently report errors; adding the two sub-directories to the mypy command in the four gate places and updating the scope quotes in `rules/coding.md` and `skills/python-lint-typecheck/workflow.md`; updating the backlog paragraph and command lines in `rules/toolchain.md` section 2; verification runs (targeted mypy, targeted pytest, gates, one full-suite run).
- **Out-of-Scope**: the `tests/mcp_servers` root files and the `file`, `git` sub-directories (a sibling slice); the four sub-directories of the slice frozen before this one; `scripts/` production typing (a needed production typing change is reported, not made); mypy options other than `files`; the `pyright` run; the pre-commit hook entry (it runs the bare command reading `files` from `pyproject.toml` and is not to change until `NC-022` is decided).
- **Dependencies**: N/A: none at plan time; implementation sequencing against the sibling backlog slices (they edit the same gate places and scope-quoting files) is recorded in `Assumptions`.

## Background
`rules/toolchain.md` section 2 records the decision to extend the mypy gate to test code in steps (the Plan testmypy001, implemented 2026-12-25) and the measured per-directory backlog. The gate now covers `scripts/`, `tools/`, `tests/eventbus`, `tests/deploy`, `tests/docs` and three named test files. Each remaining directory is cleared and added on its own, because one run over all of `tests/` stops on duplicate `conftest` modules. This Issue is one slice of that backlog. Sibling issues (tmmcp001 and tmmcp003) edit the same gate lines: implement one at a time and re-read the lines first.

Verification update (re-verified in this cycle's Step 2 and the shared backlog re-measurement):

- The Issue's totals re-confirm exactly: `uv run mypy --no-namespace-packages tests/mcp_servers/github tests/mcp_servers/cicd` reports 146 errors in 14 files (checked 35 source files) (measured 2026-12-25 at plan time). Full code set matches the Issue: `method-assign` 48, `syntax` 47, `arg-type` 33, `index` 13, `call-arg` 1, `attr-defined` 1, `return-value` 1, `misc` 1, `no-any-return` 1. The `syntax`/`method-assign` pair is one file's pattern: `tests/mcp_servers/github/test_service_dispatch.py` carries 47 malformed `type: ignore` comments sitting on 47 `method-assign` errors (94 of its 95 errors), so fixing the comment form and the assignment targets resolves both code families at once (checked in Step 2). The Issue names 6 of the 14 files; the full 14-file breakdown is in the Implementation Target Files table.
- Gate-add probe for duplicate-module clashes: `uv run mypy --no-namespace-packages <gate paths including the four sub-directories of the preceding slice> tests/mcp_servers/github tests/mcp_servers/cicd` reports `Found 353 errors in 53 files (checked 831 source files)` with no `Source file found twice` (measured 2026-12-25 at plan time). Neither directory has an `__init__.py` or its own `conftest.py`; the earlier full stem scan of `tests/mcp_servers` found no duplicate test-file stems, including these directories (checked in Step 2). The parent-directory `conftest`-stem clash remains deferred to the sibling slice that adds the parent directory.
- The four gate places are as the Issue describes: `pyproject.toml` `[tool.mypy] files` lists 8 entries (`pyproject.toml:131-141`); `.github/workflows/ci.yml:27` and `tox.ini:30` carry identical explicit-path commands; `tools/_validation_gate_toolchain.py:55-60` holds the `mypy` gate definition (checked in Step 2). The pre-commit mypy hook (`pass_filenames` false, `.pre-commit-config.yaml:18-24`) runs the bare `uv run mypy --no-namespace-packages --no-incremental`, which reads `files` from `pyproject.toml`, so it needs no edit and inherits the addition (checked in Step 2).
- Scope-quoting places beyond the gate: the Issue lists `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` as targets "only if they quote the scope", and they do: `rules/coding.md:94` states the current scope, and `skills/python-lint-typecheck/workflow.md:38,43,55,173` quote the exact command (checked in Step 2). The source Plan testmypy001 (`REQ-002`) established that all seven naming places (the four gate places plus `rules/toolchain.md` and these two) must state the scope identically; this Plan carries that requirement, so the Issue's "four gate places" is corrected to seven naming places throughout.
- Backlog cross-check: the Issue's corrected values re-measure as `tests/tools` 29 and `tests/integration` 48 (matching), but `tests/mcp_servers` 559 (Issue: 556) and `tests/agent` 1085 (Issue: 1096) — already drifted again in both directions (measured 2026-12-25 at plan time). The `rules/toolchain.md` edit therefore records the counts observed at implementation time, not this Plan's snapshot.
- Baselines: bare gate command `uv run mypy --no-namespace-packages --no-incremental` reports `Success: no issues found in 698 source files`; `uv run pytest tests/mcp_servers/github tests/mcp_servers/cicd -q` reports 1025 passed in 11.57 s (both measured 2026-12-25 at plan time).

## Problem
New type errors in these test files are invisible to CI, so they accumulate: this slice is the suppression-heavy corner of the backlog — 47 of its 146 errors are malformed `type: ignore` comments in a single file, the largest known violation of the suppression governance the gate would enforce.

## Reason for Change
The cost of enabling the gate grows with the number of hidden errors, and each slice is small enough to review and to revert on its own.

## Implementation Intent
Re-measure the scope, fix the errors with annotations, narrowing and `cast` (types only, no behavior change), then add the two sub-directories to the four gate places and the two scope-quoting files in one commit with the last fix, and update the backlog paragraph and command lines in `rules/toolchain.md`. Fix file by file, re-running mypy on the file after each edit. The Issue's note that planning may split a very large file but must not widen the scope is honored as implementation pacing: the 95-error file gets its own fix pass.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages tests/mcp_servers/github tests/mcp_servers/cicd` reports no error; every error in the 14 Background-listed files is fixed with annotations, narrowing, or `cast`; the 47 malformed `type: ignore` comments in `tests/mcp_servers/github/test_service_dispatch.py` are removed after fixing the 47 `method-assign` errors they suppress, and any suppression mypy reports as unused is deleted, not kept.
- `REQ-002`: No test behavior change: assertions, values, and fixtures stay as they are; a production typing change (`scripts/`) found necessary is reported as a finding, not made here.
- `REQ-003`: the two sub-directories join the mypy command identically in the four gate places: `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`; the scope statements in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) name them too, so all seven naming places agree (testmypy001 `REQ-002` precedent); the bare `uv run mypy --no-namespace-packages --no-incremental` stays clean; the pre-commit hook entry is not changed.
- `REQ-004`: `rules/toolchain.md` section 2: the backlog paragraph drops this slice and lists the counts re-measured at implementation time for the remaining slices; section 2's command lines name the two sub-directories, matching the gate places.
- `REQ-005`: No `type: ignore` added without the justified `# type: ignore[code]  # — reason` form (`rules/coding.md`); fix the type instead wherever possible.
- `REQ-006`: The `tests/mcp_servers/github` and `tests/mcp_servers/cicd` suites and the full suite results are unchanged from the plan-time baselines; `uv run python tools/run_validation_gates.py` is green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/github/test_service_dispatch.py` | Edit: type-only fixes + remove 47 malformed suppressions | 95 errors (`method-assign` 47, malformed `type: ignore` 47, `index` 1) — 47 malformed suppressions paired with the 47 method-assign errors they sit on | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Edit: type-only fixes | 16 `arg-type` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Edit: type-only fixes | 9 `arg-type` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Edit: type-only fixes | 7 errors (`arg-type` 6, `return-value` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/github/test_service_security.py` | Edit: type-only fixes | 3 `index` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/github/test_service_file.py` | Edit: type-only fixes | 3 `index` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/github/test_github_mcp_service.py` | Edit: type-only fixes | 3 `index` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/github/test_github_write_outcomes.py` | Edit: type-only fixes | 3 `index` errors | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py` | Edit: type-only fixes | 2 errors (`misc` 1, `no-any-return` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/cicd/test_cicd_models.py` | Edit: type-only fixes | 1 `call-arg` error | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/github/test_github_request_validation.py` | Edit: type-only fixes | 1 `attr-defined` error | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/cicd/test_mcp_cicd_edge_cases.py` | Edit: type-only fixes | 1 `method-assign` error | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/cicd/test_cicd_credential.py` | Edit: type-only fixes | 1 `arg-type` error | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/mcp_servers/github/test_github_server_endpoints.py` | Edit: type-only fixes | 1 `arg-type` error | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `pyproject.toml` | Edit: extend `[tool.mypy] files` | add the two sub-directory entries | `REQ-003` / `AC-2` | `pyproject.toml:131-141`, 8 current entries (checked in Step 2) | bare mypy run; `tests/tools/test_run_validation_gates.py` (gate-definition consumer) | Verified |
| `.github/workflows/ci.yml` | Edit: extend mypy step paths | keep the CI command identical to the other gate places | `REQ-003` / `AC-2` | `ci.yml:27` explicit-path command (checked in Step 2) | CI mypy step; gate drift check | Verified |
| `tox.ini` | Edit: extend typecheck env command | keep identical parity | `REQ-003` / `AC-2` | `tox.ini:30` (checked in Step 2) | tox typecheck env | Verified |
| `tools/_validation_gate_toolchain.py` | Edit: extend mypy gate definition paths | the local gate orchestrator must run the same scope | `REQ-003` / `AC-2` | `mypy` gate definition at `:55-60` (checked in Step 2) | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/coding.md` | Edit: scope statement in Suppression governance | `:94` names the current gate scope verbatim and would go stale | `REQ-003` / `AC-2` | `rules/coding.md:94` quotes the current scope (checked in Step 2) | `check_skill_size.py --headroom rules/coding.md` | Verified |
| `skills/python-lint-typecheck/workflow.md` | Edit: quoted scope mentions and commands | `:38,43,55,173` quote the exact mypy command and would go stale | `REQ-003` / `AC-2` | `skills/python-lint-typecheck/workflow.md:38,43,55,173` (checked in Step 2) | `check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | Verified |
| `rules/toolchain.md` | Edit: backlog paragraph and section 2 command lines | the Issue requires the slice removed from backlog and the command lines to match the gate | `REQ-004` / `AC-5` | section 2 backlog line lists `tests/mcp_servers` 557; command line at `:26` (checked in Step 2) | `tools/run_validation_gates.py drift` parity check; `check_skill_size.py --headroom rules/toolchain.md` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| the `scripts/mcp_servers/github/` and `scripts/mcp_servers/cicd/` modules imported by the 14 test files (read-only) | their typed APIs drive the `arg-type`, `index`, and `method-assign` errors; production typing changes are out of scope and only reported | `REQ-001`, `REQ-002` |
| `tests/mcp_servers/conftest.py` | shared fixture layer used by these sub-directory tests at runtime; confirms the parent conftest is not gate-pulled by this slice | `REQ-001`, `REQ-003` |
| `.pre-commit-config.yaml` | mypy hook runs the bare command (`:18-24`); confirms the hook needs no edit | `REQ-003` |
| `rules/coding.md` (Suppression governance) | the only allowed `type: ignore` justification form; governs the 47 malformed comments this slice removes | `REQ-001`, `REQ-005` |
| `skills/python-lint-typecheck/workflow.md` | the fix-at-the-source workflow the implementation follows; quotes the scope at `:38,43,55,173` | `REQ-001`, `REQ-003` |
| `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md` | the source Plan whose decision this slice executes; its `REQ-002` fixes the seven-naming-places parity | `REQ-003`, `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run mypy --no-namespace-packages tests/mcp_servers/github tests/mcp_servers/cicd` prints `Success: no issues found`; the 47 malformed `type: ignore` comments are gone, and any suppression added in the scope is in the justified `# type: ignore[code]  # — reason` form.
- `AC-2` (`REQ-003`): both sub-directories appear in the mypy path lists of `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`, and the scope statements of `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` name them (all seven naming places agree); the `ci.yml` and `tox.ini` commands are identical strings; `uv run mypy --no-namespace-packages --no-incremental` reports `Success`; `.pre-commit-config.yaml` shows no diff.
- `AC-3` (`REQ-002`, `REQ-005`): the diff touches only annotations, casts, narrowing expressions, and deleted/justified suppression comments — no changed assertion, fixture, or stubbing behavior; `uv run pytest tests/mcp_servers/github tests/mcp_servers/cicd -q` still reports 1025 passed.
- `AC-4` (`REQ-006`): the full-suite result matches the plan-time baseline (no new failure) and `uv run python tools/run_validation_gates.py` exits 0.
- `AC-5` (`REQ-004`): `rules/toolchain.md` section 2 no longer lists this slice in the backlog, quotes the widened command, and records the re-measured remaining-slice counts; `check_skill_size.py --headroom rules/toolchain.md` and `run_validation_gates.py drift` pass.

## Tests
- `REQ-001`, `REQ-006`: the existing `tests/mcp_servers/github` and `tests/mcp_servers/cicd` suites (1025 passed) are the behavior-preservation check — they must pass with the same counts before and after; removing 47 suppressions must not change any test outcome (mypy already reports their comment form as errors). The mypy runs are the correctness check for the type edits (no new test modules: the design adds no runtime branch).
- `REQ-003`: `tests/tools/test_run_validation_gates.py` pins the gate-definition shape and must keep passing with the widened path list; the drift checker verifies `rules/tool-gates.md`/hook parity.

## Documentation Impact
No `docs/*.md` behavioral document changes. The rule/skill files that quote the mypy scope — `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` — are updated as target rows under `REQ-003` (the testmypy001 precedent: all seven naming places agree), alongside `rules/toolchain.md` section 2 under `REQ-004`. `tools/TOOL_DESCRIPTIONS.md` quotes the generic `mypy --no-namespace-packages` flag of `run_refactor_validation.py` but not the gate scope paths (checked with grep in Step 2), so the tool registry is unaffected.

## Assumptions
- Sibling slices: the remaining backlog Issues edit the same gate places and scope-quoting files, and the two sibling `tests/mcp_servers` Issues edit the same gate lines (the Issue instructs: implement one at a time and re-read the lines first). Assumption: they are implemented sequentially in the filing order, and each slice's `rules/toolchain.md` edit re-measures the remaining backlog at its own implementation time, so per-Plan count tables need not stay mutually in sync. This Plan carries no ordering dependency on another Plan or Issue.
- Gate overlap judgment (Step 8b, taken after freezing): the seven naming places also appear in the target tables of the Frozen Plans toolcov002 (section 7 only), tmaudit001, tmtools001, tmdb001, tmintg001, and tmmcp001. Judged compatible / sequencing-only: each slice appends its own directories to the same lists and drops its own backlog entry; implement slices sequentially to avoid textual conflicts. Measured headrooms at plan time (toolchain 4814 B, coding.md 12704 B, workflow.md 2451 B) cover a slice's quote edits; a slice that lands last should re-measure headroom before editing.
- The two sub-directories need no package or conftest work: neither has `__init__.py` or its own `conftest.py`; the parent `tests/mcp_servers/conftest.py` is not pulled in when only sub-directories are gate paths, and the probe plus the `tests/mcp_servers`-wide stem scan show no duplicate module names (checked in Step 2). The parent-directory addition (the last `tests/mcp_servers` slice) carries the `conftest`-stem clash risk in its own Plan.
- The 47 `method-assign` errors in `tests/mcp_servers/github/test_service_dispatch.py` sit on monkeypatch-style assignments over methods of the classes under test; fixes are expected local (annotating the double or `cast` at each assignment). A `scripts/` signature genuinely mistyped for its contract would be reported as a finding under `REQ-002`, not fixed here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether all 47 `method-assign` sites in `tests/mcp_servers/github/test_service_dispatch.py` accept a local annotation or `cast`, or some require a `scripts/` attribute-type widening | The error sites' exact shapes were not individually classified at plan time (only codes were counted) | Phase 1 fixes the file in one pass with per-edit re-measurement; any site needing a production change is reported under `REQ-002` and the remaining scope still completes | False |
| UNK-02 | Whether removing the 47 malformed suppressions exposes new type errors on the same lines beyond the counted 95 in that file (mypy currently reports comment-form errors and the underlying assignments separately) | The suppression history is undocumented | Phase 1 fix-then-removes per `REQ-001`, re-measures the file, and fixes any newly exposed errors with types (the audit_store slice saw this pattern with its 6 malformed comments) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/github/test_service_dispatch.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_service_security.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_service_file.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_github_mcp_service.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_github_write_outcomes.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/cicd/test_cicd_models.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_github_request_validation.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/cicd/test_mcp_cicd_edge_cases.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/cicd/test_cicd_credential.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_github_server_endpoints.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `pyproject.toml` | Modify | Medium: widens mypy scope for CI, tox, pre-commit, and the gate orchestrator | 17 | High (96% single author) | not applicable (not rsynced) |
| `.github/workflows/ci.yml` | Modify | Medium: widens the CI mypy step | 5 | High (100% single author) | not applicable (not rsynced) |
| `tox.ini` | Modify | Low: widens the typecheck env command | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: widens the local mypy gate definition | 3 | High (100% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low: scope sentence update only | 10 | High (97% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low: quoted command updates only | 7 | High (94% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low: section 2 backlog and command text only | 25 | High (99% single author) | not applicable (not rsynced) |

## Design
- Classification: Path B (21 target files; CI and gate configuration change), the same shape as the five slices frozen before it.
- Architecture: two independent layers. Layer 1, the 14 test files: fix each reported error at its use site with annotations, narrowing, or `cast`. The dominant pattern is one file: `tests/mcp_servers/github/test_service_dispatch.py` pairs 47 malformed `type: ignore` comments with the 47 `method-assign` errors they suppress — the fix converts each assignment to a typed form (annotated double or `cast`) and deletes the malformed comment (`rules/coding.md` Suppression governance). The rest is the familiar mix: 33 `arg-type` (call-site shapes into `scripts/mcp_servers/` APIs), 13 `index` (index-type annotations), and one each of `call-arg`, `attr-defined`, `return-value`, `misc`, `no-any-return`. Layer 2, the 4 gate places plus the two scope-quoting files plus `rules/toolchain.md`: append the two sub-directory paths to the existing path lists in one edit per place, keeping all quoted commands byte-identical (testmypy001 `REQ-002` seven-naming-places parity); the pre-commit hook stays untouched (`pass_filenames` false, `.pre-commit-config.yaml:18-24`, checked in Step 2). No `scripts/` production file gains code.
- Dependency graph (Step 5): the 14 test files import `scripts/mcp_servers/github/` and `scripts/mcp_servers/cicd/` modules whose typed APIs drive the errors (read-only context) and use the parent `tests/mcp_servers/conftest.py` at pytest runtime (not gate-pulled by this slice's paths); the gate-config chain (`pyproject.toml` `files` → bare command → hook; `ci.yml`/`tox.ini`/gate-definition parity via `tools/run_validation_gates.py drift`; `rules/toolchain.md:26,32` command quotes; `rules/coding.md:94` and `skills/python-lint-typecheck/workflow.md:38,43,55,173` scope quotes) is identical to the one mapped in the five preceding slice Plans; `rules/tool-gates.md` carries no mypy scope text (grep at plan time), so it needs no edit.
- Order: fix all 14 files to a clean per-directory-group mypy run first (Phase 1, descending error count: the 95-error file first, in its own pass per UNK-01/UNK-02), then extend the seven naming places (Phase 2) — adding the directories to the gate before they are clean would red CI.
- Historical analysis (Step 5): `tests/mcp_servers/github` and `tests/mcp_servers/cicd` measured 146 errors unchanged between Issue filing and plan time on 2026-12-25 (the directories are static but invisible to CI, and their 47 malformed suppressions predate the governance enforcement). `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` for the target rows. The five earlier Plans in this cycle are the shape precedents.
- Predictable fallout check (results):
  - Gate-add probe (run at plan time): gate paths including the preceding slice's four sub-directories + these two → `Found 353 errors in 53 files (checked 831 source files)`, no `Source file found twice` (checked in Step 2).
  - `rules/tool-gates.md`: no mypy Run cell to sync (grep at plan time); `tools/run_validation_gates.py drift` currently reports 55 checkers mapped, hooks in parity.
  - Doc sizes: `check_skill_size.py --headroom` at plan time — `rules/toolchain.md` 4814 B, `rules/coding.md` 12704 B, `skills/python-lint-typecheck/workflow.md` 2451 B headroom; this slice appends two sub-directory paths (~60 B) per place, within headroom.
  - Known-failure baseline: the plan changes no assertions, so `tools/known_test_failures_baseline.txt` entries are unaffected; the slice baseline is 1025 passed (measured at plan time).
- Operational dependency inspection: N/A — no dependency additions; type-only edits use existing imports.

## Implementation steps
1. **Phase 1: Type-only fixes in the 14 test files**
   - [ ] Fix each error in `tests/mcp_servers/github/test_service_dispatch.py`, `tests/mcp_servers/cicd/test_cicd_lifecycle.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `tests/mcp_servers/cicd/test_cicd_security_validation.py`, `tests/mcp_servers/github/test_service_security.py`, `tests/mcp_servers/github/test_service_file.py`, `tests/mcp_servers/github/test_github_mcp_service.py`, `tests/mcp_servers/github/test_github_write_outcomes.py`, `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py`, `tests/mcp_servers/cicd/test_cicd_models.py`, `tests/mcp_servers/github/test_github_request_validation.py`, `tests/mcp_servers/cicd/test_mcp_cicd_edge_cases.py`, `tests/mcp_servers/cicd/test_cicd_credential.py`, `tests/mcp_servers/github/test_github_server_endpoints.py` with annotations, after reconciling a fresh `uv run mypy --no-namespace-packages tests/mcp_servers/github tests/mcp_servers/cicd` run against the Background counts, narrowing, or `cast`; fix-then-remove the 47 malformed `type: ignore` comments in `tests/mcp_servers/github/test_service_dispatch.py` and delete any suppression mypy reports as unused (add a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed); re-run mypy on each file after editing it (`REQ-001`, `REQ-002`, `REQ-005`)
2. **Phase 2: Gate extension and rule update**
   - [ ] Add `tests/mcp_servers/github` and `tests/mcp_servers/cicd` to the mypy scope in the four gate places: `pyproject.toml` `[tool.mypy] files`, `.github/workflows/ci.yml` mypy step, `tox.ini` typecheck env command, and the `mypy` gate definition paths in `tools/_validation_gate_toolchain.py`, keeping the explicit commands identical; update the quoted scope in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) to match; the pre-commit hook entry stays unchanged (`REQ-003`)
   - [ ] Update `rules/toolchain.md` section 2: drop this slice from the backlog sentence, record the remaining-slice counts re-measured at implementation time, and extend section 2's quoted command lines with the two sub-directories; then `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and `uv run python tools/run_validation_gates.py drift` (`REQ-004`)
3. **Phase 3: Verification**
   - [ ] Run `uv run mypy --no-namespace-packages tests/mcp_servers/github tests/mcp_servers/cicd` (expect clean), `uv run mypy --no-namespace-packages --no-incremental` (expect Success on the widened file set), `uv run pytest tests/mcp_servers/github tests/mcp_servers/cicd -q`, `uv run python tools/run_validation_gates.py`, and the full suite; no `scripts/` or deploy file changed, so no deploy step applies — the scripts-touching gate set is verified via `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`, which skips `diff-cover` per `rules/toolchain.md` section 7 when no `scripts/` file changed (`REQ-006`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| slice typing | Static check | `uv run mypy --no-namespace-packages tests/mcp_servers/github tests/mcp_servers/cicd` | `Success: no issues found` | 146 errors in 14 files, 35 source files (measured 2026-12-25 at plan time) |
| Gate-add conftest/stem probe | Static check | `uv run mypy --no-namespace-packages <gate paths with the preceding slice> tests/mcp_servers/github tests/mcp_servers/cicd` | No `Source file found twice`; only backlog errors before Phase 1 | probe today: 353 errors in 53 files, 831 source files, no clash (probe 2026-12-25 at plan time) |
| Bare gate command | Static check | `uv run mypy --no-namespace-packages --no-incremental` | `Success: no issues found` on the widened file set | `Success: no issues found in 698 source files` (2026-12-25) |
| slice suites | Unit | `uv run pytest tests/mcp_servers/github tests/mcp_servers/cicd -q` | 1025 passed, unchanged counts | 1025 passed in 11.57 s (2026-12-25) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run) |
| Gate parity | Static check | `uv run python tools/run_validation_gates.py drift` | All checkers mapped, hooks in parity | `OK: 55 rules/tool-gates.md checker(s) all mapped; pre-commit hooks in parity` (2026-12-25) |
| Doc sizes of the edited rule/skill files | Static check | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`; `--headroom rules/coding.md`; `--headroom skills/python-lint-typecheck/workflow.md` | No finding after the edits | headroom 4814 B / 12704 B / 2451 B (2026-12-25) |

## Risks
- **Risk**: the 47-pair suppression/method-assign cluster in `tests/mcp_servers/github/test_service_dispatch.py` could hide, behind each malformed comment, an error mypy does not currently report once the comment is deleted (the counted 95 could grow) → **Mitigation**: fix-then-remove per pair with per-edit mypy re-measurement (UNK-02); newly exposed errors are fixed with types under `REQ-001`; the Requirement, not the count table, defines done.
- **Risk**: the sibling `tests/mcp_servers` slice and the remaining backlog slices edit the same seven naming places, so concurrent implementation creates textual conflicts and stale count claims → **Mitigation**: implement slices sequentially in the filing order and re-read the gate lines before editing (the Issue states the same); each slice re-measures the remaining backlog at implementation time before its `rules/toolchain.md` edit (recorded in `Assumptions`).
- **Risk**: counts drift between plan time and implementation (sibling counts moved 556 → 559 and 1096 → 1085 within one day) → **Mitigation**: Phase 1's first action is a fresh re-measurement; the Requirement, not the count table, defines done.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Type-only fixes in the 14 test files | Completed | — | 20261226-095021 | Phase 1 |
| 2 | Gate extension and rule update | Completed | — | 20261226-095021 | Phase 2 |
| 3 | Verification runs | Completed | 20261226-094944 | 20261226-094944 | 2026-12-26 end-of-batch: tests/mcp_servers github and cicd mypy 146->0 across 14 files; pytest 1085 passed equal to the HEAD worktree baseline; primary mypy Success (1060 files); drift/skill-size/gates Pass; full suite 21164 passed, 12 skipped, 0 failed |
### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-000632_01_tests_mcp_servers_github_test_service_dispatch.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_02_tests_mcp_servers_cicd_test_cicd_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_03_tests_mcp_servers_cicd_test_tool_server_layer_consistency.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_04_tests_mcp_servers_cicd_test_cicd_security_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_05_tests_mcp_servers_github_test_service_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_06_tests_mcp_servers_github_test_service_file.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_07_tests_mcp_servers_github_test_github_mcp_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_08_tests_mcp_servers_github_test_github_write_outcomes.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_09_tests_mcp_servers_cicd_test_service_github_actions_error_edges.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_10_tests_mcp_servers_cicd_test_cicd_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_11_tests_mcp_servers_github_test_github_request_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_12_tests_mcp_servers_cicd_test_mcp_cicd_edge_cases.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_13_tests_mcp_servers_cicd_test_cicd_credential.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_14_tests_mcp_servers_github_test_github_server_endpoints.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-000632_15_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-000632_16_.github_workflows_ci.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-000632_17_tox.ini.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-000632_18_tools__validation_gate_toolchain.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-000632_19_rules_coding.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-000632_20_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-000632_21_rules_toolchain.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-203646_tmmcp002_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 21:56
- **Evidence revision**: 50b33986f8390a91d526259d299ffbe0ef76222f — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `tests/mcp_servers/github/test_service_dispatch.py`, `tests/mcp_servers/cicd/test_cicd_lifecycle.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`, `tests/mcp_servers/cicd/test_cicd_security_validation.py`, `tests/mcp_servers/github/test_service_security.py`, `tests/mcp_servers/github/test_service_file.py`, `tests/mcp_servers/github/test_github_mcp_service.py`, `tests/mcp_servers/github/test_github_write_outcomes.py`, `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py`, `tests/mcp_servers/cicd/test_cicd_models.py`, `tests/mcp_servers/github/test_github_request_validation.py`, `tests/mcp_servers/cicd/test_mcp_cicd_edge_cases.py`, `tests/mcp_servers/cicd/test_cicd_credential.py`, `tests/mcp_servers/github/test_github_server_endpoints.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `rules/coding.md`, `skills/python-lint-typecheck/workflow.md`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/github/test_service_dispatch.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_service_dispatch.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/github/test_service_dispatch.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_service_dispatch.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/github/test_service_dispatch.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_service_dispatch.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/github/test_service_security.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_service_security.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/github/test_service_security.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_service_security.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/github/test_service_security.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_service_security.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/github/test_service_file.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_service_file.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/github/test_service_file.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_service_file.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/github/test_service_file.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_service_file.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/github/test_github_mcp_service.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_mcp_service.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/github/test_github_mcp_service.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_mcp_service.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/github/test_github_mcp_service.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_mcp_service.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/github/test_github_write_outcomes.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_write_outcomes.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/github/test_github_write_outcomes.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_write_outcomes.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/github/test_github_write_outcomes.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_write_outcomes.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/cicd/test_cicd_models.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_models.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/cicd/test_cicd_models.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_models.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/cicd/test_cicd_models.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_models.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/github/test_github_request_validation.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_request_validation.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/github/test_github_request_validation.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_request_validation.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/github/test_github_request_validation.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_request_validation.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/cicd/test_mcp_cicd_edge_cases.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_mcp_cicd_edge_cases.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/cicd/test_mcp_cicd_edge_cases.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_mcp_cicd_edge_cases.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/cicd/test_mcp_cicd_edge_cases.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_mcp_cicd_edge_cases.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/cicd/test_cicd_credential.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_credential.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/cicd/test_cicd_credential.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_credential.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/cicd/test_cicd_credential.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/cicd/test_cicd_credential.py` | Explicit in issue |
| REQ-001 | Summary; Problem (146 errors while ungated; 47 malformed suppressions); Required Changes (fix with types only; stale ignores deleted) | `tests/mcp_servers/github/test_github_server_endpoints.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/mcp_servers/github/test_github_server_endpoints.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/mcp_servers/github/test_github_server_endpoints.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `pyproject.toml` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `.github/workflows/ci.yml` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tox.ini` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tools/_validation_gate_toolchain.py` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `rules/coding.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (add to the gate, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `skills/python-lint-typecheck/workflow.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-004 | Required Changes (update rules/toolchain.md backlog and commands); Documentation Impact | `rules/toolchain.md` | 2, 3 | AC-5 | N/A | Explicit in issue |
| REQ-006 | Acceptance Criteria (full suite unchanged); Testing Expectations | N/A: verification only, no file row | 3 | AC-4 | pytest slice suites; full-suite run; run_validation_gates.py | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-000632 -->
