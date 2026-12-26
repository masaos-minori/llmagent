## Goal
- Make all of `tests/rag` mypy-clean with type-only edits and replace the two named `tests/rag/...` file entries in the mypy gate with the single `tests/rag` directory entry, so CI sees new type errors across the whole RAG test tree.

## Priority
Low

## Scope
- **In-Scope**: type-only fixes in the 24 `tests/rag` test files that currently report errors; replacing the `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/test_rag_stages.py` entries with `tests/rag` in the four gate places and updating the scope quotes in `rules/coding.md` and `skills/python-lint-typecheck/workflow.md`; updating the backlog paragraph and command lines in `rules/toolchain.md` section 2; verification runs (targeted mypy, targeted pytest, gates, one full-suite run).
- **Out-of-Scope**: the `scripts/rag/` production typing (a needed production typing change is reported, not made); mypy options other than `files`; the `pyright` run; the pre-commit hook entry (it runs the bare command reading `files` from `pyproject.toml` and is not to change until `NC-022` is decided).
- **Dependencies**: N/A: none at plan time; implementation sequencing against the sibling backlog slices (they edit the same gate places and scope-quoting files) is recorded in `Assumptions`.

## Background
Source issue: `issues/20261225-203646_tmrag001_clear-mypy-errors-in.md` (tmrag001). Source Plan: `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md`, whose `REQ-002` decision (seven naming places, per-directory gate steps) this slice executes.

Verification update (re-verified in this cycle's Step 2 and the shared backlog re-measurement):

- The Issue's totals re-confirm exactly: `uv run mypy --no-namespace-packages tests/rag` reports 309 errors in 24 files (checked 60 source files) (measured 2026-12-25 at plan time). Codes: `arg-type` 207, `attr-defined` 39, `union-attr` 16, `unused-ignore` 13, `syntax` 11, `method-assign` 9, `operator` 8, `override` 2, `var-annotated` 1, `index` 1, `misc` 1, `list-item` 1. The `syntax` errors are 11 malformed `type: ignore` comments in four files (`tests/rag/test_db_connection.py` 5, `tests/rag/test_rag_pipeline.py` 3, `tests/rag/test_chunk_rendering_shapes.py` 2, `tests/rag/test_augment_refiner.py` 1), and 13 `unused-ignore` errors mark suppressions mypy already reports as dead in `tests/rag/ingestion/test_ingestion_freshness.py` (9) and `tests/rag/test_rag_pipeline_stage.py` (4) (checked in Step 2). The Issue names 6 of the 24 files; the full 24-file breakdown is in the Implementation Target Files table.
- No package or conftest work is needed for this directory: `tests/rag` has no `conftest.py` and no `__init__.py` (checked in Step 2). The simulated gate run with all frozen slices' paths plus `tests/rag` — `scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/audit_store tests/tools tests/db tests/integration tests/mcp_servers tests/rag`, with the `tests/mcp_servers/__init__.py` marker the last mcp slice adds present during the probe and removed after — reports `Found 1076 errors in 148 files (checked 1180 source files)` with no `Source file found twice` and no `Duplicate module named` (measured 2026-12-25 at plan time); 1076 equals the sum of the remaining slice counts (27 audit_store + 29 tools + 104 db + 48 integration + 559 mcp_servers + 309 rag). The same run without the mcp marker fails with `Duplicate module named "conftest" (also at "tests/eventbus/conftest.py")` — the marker must land before the parent `tests/mcp_servers` entry (the frozen mcp slice Plan owns that ordering).
- Replacing the two named file entries: `pyproject.toml:138-139` currently lists `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/test_rag_stages.py`; both files are inside `tests/rag` and are type-clean today (they pass in the bare gate run), so the directory entry subsumes them (checked in Step 2).
- The four gate places are as the Issue describes: `pyproject.toml` `[tool.mypy] files` lists 8 entries (`pyproject.toml:131-141`); `.github/workflows/ci.yml:27` and `tox.ini:30` carry identical explicit-path commands; `tools/_validation_gate_toolchain.py:55-60` holds the `mypy` gate definition (checked in Step 2). The pre-commit mypy hook (`pass_filenames` false, `.pre-commit-config.yaml:18-24`) runs the bare `uv run mypy --no-namespace-packages --no-incremental`, which reads `files` from `pyproject.toml`, so it needs no edit and inherits the change (checked in Step 2).
- Scope-quoting places beyond the gate: `rules/coding.md:94` states the current scope, and `skills/python-lint-typecheck/workflow.md:38,43,55,173` quote the exact command (checked in Step 2). The source Plan testmypy001 (`REQ-002`) established that all seven naming places must state the scope identically; this Plan carries that requirement, so the Issue's "four places" is corrected to seven naming places throughout.
- Backlog cross-check: the Issue's corrected values re-measure as `tests/tools` 29 and `tests/integration` 48 (matching), but `tests/mcp_servers` 559 (Issue: 556) and `tests/agent` 1085 (Issue: 1096) (measured 2026-12-25 at plan time). The `rules/toolchain.md` edit therefore records the counts observed at implementation time, not this Plan's snapshot.
- Baselines: bare gate command `uv run mypy --no-namespace-packages --no-incremental` reports `Success: no issues found in 698 source files`; `uv run pytest tests/rag -q` reports 1235 passed in 14.45 s; `tools/run_validation_gates.py drift` reports 55 checkers mapped (all measured 2026-12-25 at plan time).

## Problem
New type errors in these test files are invisible to CI for all but the two already-named files, so they accumulate: 207 of the 309 errors are call-site `arg-type` mismatches against the typed `scripts/rag/` APIs, and 24 errors are suppression debt (11 malformed comments plus 13 suppressions mypy reports as unused).

## Reason for Change
The cost of enabling the gate grows with the number of hidden errors, and each slice is small enough to review and to revert on its own; subsuming the two named-file entries into a directory entry also removes a per-file quoting exception.

## Implementation Intent
Re-measure the scope, fix the errors with annotations, narrowing and `cast` (types only, no behavior change), delete the 13 unused suppressions and fix-then-remove the 11 malformed comments, then replace the two named file entries with `tests/rag` in the four gate places and the two scope-quoting files in one commit with the last fix, and update the backlog paragraph and command lines in `rules/toolchain.md`. Fix file by file, re-running mypy on the file after each edit. The Issue's note that planning may split a very large file but must not widen the scope is honored as implementation pacing: the 127-error file gets its own fix pass.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages tests/rag` reports no error; every error in the 24 Background-listed files is fixed with annotations, narrowing, or `cast`; the 13 `unused-ignore` suppressions are deleted and the 11 malformed `type: ignore` comments are removed after fixing the errors they sit on.
- `REQ-002`: No test behavior change: assertions, values, and fixtures stay as they are; a production typing change (`scripts/rag/`) found necessary is reported as a finding, not made here.
- `REQ-003`: `tests/rag` joins the mypy scope as a single directory entry in the four gate places — `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py` — replacing the `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/test_rag_stages.py` entries; the scope statements in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) name the directory instead (all seven naming places agree, testmypy001 `REQ-002` precedent); the bare `uv run mypy --no-namespace-packages --no-incremental` stays clean; the pre-commit hook entry is not changed.
- `REQ-004`: `rules/toolchain.md` section 2: the backlog paragraph drops `tests/rag` and lists the counts re-measured at implementation time for the remaining slices; section 2's command lines name `tests/rag` as a directory, matching the gate places.
- `REQ-005`: No `type: ignore` added without the justified `# type: ignore[code]  # — reason` form (`rules/coding.md`); fix the type instead wherever possible.
- `REQ-006`: The `tests/rag` suite and the full suite results are unchanged from the plan-time baselines; `uv run python tools/run_validation_gates.py` is green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/ingestion/test_ingester.py` | Edit: type-only fixes | 127 errors (`arg-type` 123, `attr-defined` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_ingestion_summary.py` | Edit: type-only fixes | 27 errors (`attr-defined` 25, `operator` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_augment_refiner.py` | Edit: type-only fixes | 21 errors (`arg-type` 12, `union-attr` 5, `operator` 2, `syntax` 1, `index` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_rag_repository.py` | Edit: type-only fixes | 19 errors (`arg-type` 15, `union-attr` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Edit: type-only fixes | 19 errors (`arg-type` 10, `unused-ignore` 9 (stale suppressions to delete)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_rag_pipeline.py` | Edit: type-only fixes | 14 errors (`arg-type` 6, `method-assign` 4, `syntax` 3 (malformed `type: ignore`), `list-item` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_fts_fallback.py` | Edit: type-only fixes | 12 errors (`arg-type` 9, `operator` 3) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_rerank_validation.py` | Edit: type-only fixes | 10 errors (`arg-type` 8, `union-attr` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_chunk_rendering_shapes.py` | Edit: type-only fixes | 7 errors (`arg-type` 5, `syntax` 2 (malformed `type: ignore`)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Edit: type-only fixes | 7 errors (`attr-defined` 4, `override` 2, `arg-type` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_fts_japanese.py` | Edit: type-only fixes | 6 errors (`arg-type` 6) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_db_connection.py` | Edit: type-only fixes | 5 errors (`syntax` 5 (malformed `type: ignore`)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_delete_chain.py` | Edit: type-only fixes | 5 errors (`arg-type` 5) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_llm_client_timeout.py` | Edit: type-only fixes | 4 errors (`arg-type` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_rag_quality_regression.py` | Edit: type-only fixes | 4 errors (`union-attr` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_rag_pipeline_stage.py` | Edit: type-only fixes | 4 errors (`unused-ignore` 4 (stale suppressions to delete)) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Edit: type-only fixes | 4 errors (`arg-type` 2, `method-assign` 1, `union-attr` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_crawler_utils_hops.py` | Edit: type-only fixes | 4 errors (`attr-defined` 4) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_chunk_utils.py` | Edit: type-only fixes | 2 errors (`arg-type` 1, `operator` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_rag_ingester.py` | Edit: type-only fixes | 2 errors (`attr-defined` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_robots.py` | Edit: type-only fixes | 2 errors (`method-assign` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_crawler_redirects.py` | Edit: type-only fixes | 2 errors (`method-assign` 2) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_chunk_grouping.py` | Edit: type-only fixes | 1 errors (`var-annotated` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `tests/rag/ingestion/test_rag_ingester_callback.py` | Edit: type-only fixes | 1 errors (`misc` 1) | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | measured 2026-12-25 at plan time | `itself` | Verified |
| `pyproject.toml` | Edit: replace the two `tests/rag/...` file entries with `tests/rag` in `[tool.mypy] files` | the directory entry covers the two named files and the rest of the slice | `REQ-003` / `AC-2` | `pyproject.toml:131-141`, entries `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/test_rag_stages.py` (checked in Step 2) | bare mypy run; `tests/tools/test_run_validation_gates.py` (gate-definition consumer) | Verified |
| `.github/workflows/ci.yml` | Edit: replace the two named rag file paths with `tests/rag` in the mypy step | keep the CI command identical to the other gate places | `REQ-003` / `AC-2` | `ci.yml:27` explicit-path command (checked in Step 2) | CI mypy step; gate drift check | Verified |
| `tox.ini` | Edit: replace the two named rag file paths with `tests/rag` | keep identical parity | `REQ-003` / `AC-2` | `tox.ini:30` (checked in Step 2) | tox typecheck env | Verified |
| `tools/_validation_gate_toolchain.py` | Edit: replace the two named rag file paths with `tests/rag` in the mypy gate definition | the local gate orchestrator must run the same scope | `REQ-003` / `AC-2` | `mypy` gate definition at `:55-60` (checked in Step 2) | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/coding.md` | Edit: scope statement in Suppression governance | `:94` names the current gate scope verbatim and would go stale | `REQ-003` / `AC-2` | `rules/coding.md:94` quotes the current scope (checked in Step 2) | `check_skill_size.py --headroom rules/coding.md` | Verified |
| `skills/python-lint-typecheck/workflow.md` | Edit: quoted scope mentions and commands | `:38,43,55,173` quote the exact mypy command and would go stale | `REQ-003` / `AC-2` | `skills/python-lint-typecheck/workflow.md:38,43,55,173` (checked in Step 2) | `check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` | Verified |
| `rules/toolchain.md` | Edit: backlog paragraph and section 2 command lines | the Issue requires the slice removed from backlog and the command lines to show `tests/rag` as a directory | `REQ-004` / `AC-5` | section 2 backlog line lists `tests/rag` 309; command line at `:26` (checked in Step 2) | `tools/run_validation_gates.py drift` parity check; `check_skill_size.py --headroom rules/toolchain.md` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| the `scripts/rag/` modules imported by the 24 test files (read-only) | their typed APIs drive the `arg-type` (207) and `attr-defined` (39) errors; production typing changes are out of scope and only reported | `REQ-001`, `REQ-002` |
| `.pre-commit-config.yaml` | mypy hook runs the bare command (`:18-24`); confirms the hook needs no edit | `REQ-003` |
| `rules/coding.md` (Suppression governance) | the only allowed `type: ignore` justification form; governs the 24 suppression-debt errors this slice clears | `REQ-001`, `REQ-005` |
| `skills/python-lint-typecheck/workflow.md` | the fix-at-the-source workflow the implementation follows; quotes the scope at `:38,43,55,173` | `REQ-001`, `REQ-003` |
| `plans/done/20261225-174506_testmypy001_test-files-outside-mypy.md` | the source Plan whose decision this slice executes; its `REQ-002` fixes the seven-naming-places parity | `REQ-003`, `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `uv run mypy --no-namespace-packages tests/rag` prints `Success: no issues found`; the 13 unused suppressions and the 11 malformed `type: ignore` comments are gone, and any suppression added in the scope is in the justified `# type: ignore[code]  # — reason` form.
- `AC-2` (`REQ-003`): `tests/rag` appears as a directory entry in the mypy path lists of `.github/workflows/ci.yml`, `tox.ini`, `pyproject.toml` `[tool.mypy] files`, and `tools/_validation_gate_toolchain.py`, with the two named `tests/rag/...` file entries removed; the scope statements of `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` name the directory (all seven naming places agree); the `ci.yml` and `tox.ini` commands are identical strings; `uv run mypy --no-namespace-packages --no-incremental` reports `Success`; `.pre-commit-config.yaml` shows no diff.
- `AC-3` (`REQ-002`, `REQ-005`): the diff touches only annotations, casts, narrowing expressions, and deleted/justified suppression comments — no changed assertion, fixture, or stubbing behavior; `uv run pytest tests/rag -q` still reports 1235 passed.
- `AC-4` (`REQ-006`): the full-suite result matches the plan-time baseline (no new failure) and `uv run python tools/run_validation_gates.py` exits 0.
- `AC-5` (`REQ-004`): `rules/toolchain.md` section 2 no longer lists `tests/rag` in the backlog, quotes the widened command, and records the re-measured remaining-slice counts; `check_skill_size.py --headroom rules/toolchain.md` and `run_validation_gates.py drift` pass.

## Tests
- `REQ-001`, `REQ-006`: the existing `tests/rag` suite (1235 passed) is the behavior-preservation check — it must pass with the same counts before and after; deleting 13 suppressions must not change any test outcome (they are type comments, not runtime code). The mypy runs are the correctness check for the type edits (no new test modules: the design adds no runtime branch).
- `REQ-003`: `tests/tools/test_run_validation_gates.py` pins the gate-definition shape and must keep passing with the directory entry; the drift checker verifies `rules/tool-gates.md`/hook parity.

## Documentation Impact
No `docs/*.md` behavioral document changes. The rule/skill files that quote the mypy scope — `rules/coding.md` and `skills/python-lint-typecheck/workflow.md` — are updated as target rows under `REQ-003` (the testmypy001 precedent: all seven naming places agree), alongside `rules/toolchain.md` section 2 under `REQ-004`. `tools/TOOL_DESCRIPTIONS.md` quotes the generic `mypy --no-namespace-packages` flag of `run_refactor_validation.py` but not the gate scope paths (checked with grep in Step 2), so the tool registry is unaffected.

## Assumptions
- Sibling slices: the remaining backlog Issues edit the same gate places and scope-quoting files. Assumption: they are implemented sequentially in the filing order, and each slice's `rules/toolchain.md` edit re-measures the remaining backlog at its own implementation time, so per-Plan count tables need not stay mutually in sync. This Plan carries no ordering dependency on another Plan or Issue beyond the note that the last mcp slice's `tests/mcp_servers/__init__.py` marker must precede any full-scope verification run that gates the mcp parent directory (recorded there because the probe needed it).
- Gate overlap judgment (Step 8b, taken after freezing): the seven naming places also appear in the target tables of the Frozen Plans toolcov002 (section 7 only), tmaudit001, tmtools001, tmdb001, tmintg001, tmmcp001, tmmcp002, and tmmcp003. Judged compatible / sequencing-only: each slice appends or collapses its own paths in the same lists and drops its own backlog entry; implement slices sequentially to avoid textual conflicts. Measured headrooms at plan time (toolchain 4814 B, coding.md 12704 B, workflow.md 2451 B) cover a slice's edits (this slice replaces two file paths with one directory path per place); a slice that lands last should re-measure headroom before editing.
- `tests/rag` needs no package or conftest work: it has neither `conftest.py` nor `__init__.py`, and the simulated full-slice gate probe shows no duplicate module names for it (checked in Step 2).
- The 207 `arg-type` and 39 `attr-defined` errors cluster in calls and attribute accesses against `scripts/rag/` APIs (ingester, repository, pipeline); fixes are expected local to the tests. A `scripts/rag/` signature genuinely mistyped for its contract would be reported as a finding under `REQ-002`, not fixed here.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the 123 `arg-type` errors in `tests/rag/ingestion/test_ingester.py` are one repeated call shape (fixable with a single annotated helper) or many independent sites (a long fix pass) | The error sites were only code-counted at plan time | Phase 1 fixes the file in one pass with per-edit re-measurement; if the shapes repeat, a local typed helper is added inside the test file only | False |
| UNK-02 | Whether removing the 11 malformed suppressions exposes new type errors on the same lines beyond the counted 309 | The suppression history is undocumented | Phase 1 fix-then-removes per `REQ-001`, re-measures each file, and fixes any newly exposed errors with types (the audit_store slice saw this pattern) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/ingestion/test_ingester.py` | Modify | Low: type-only edits, one test module | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_summary.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_augment_refiner.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_repository.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Modify | Low: type-only edits, one test module | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_pipeline.py` | Modify | Low: type-only edits, one test module | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_fts_fallback.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rerank_validation.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_chunk_rendering_shapes.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Modify | Low: type-only edits, one test module | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_fts_japanese.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_db_connection.py` | Modify | Low: type-only edits, one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_delete_chain.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_llm_client_timeout.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_quality_regression.py` | Modify | Low: type-only edits, one test module | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_pipeline_stage.py` | Modify | Low: type-only edits, one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify | Low: type-only edits, one test module | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_utils_hops.py` | Modify | Low: type-only edits, one test module | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_utils.py` | Modify | Low: type-only edits, one test module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_rag_ingester.py` | Modify | Low: type-only edits, one test module | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_robots.py` | Modify | Low: type-only edits, one test module | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify | Low: type-only edits, one test module | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_grouping.py` | Modify | Low: type-only edits, one test module | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_rag_ingester_callback.py` | Modify | Low: type-only edits, one test module | 0 | High (100% single author) | not applicable (rsynced) |
| `pyproject.toml` | Modify | Medium: widens mypy scope for CI, tox, pre-commit, and the gate orchestrator | 17 | High (96% single author) | not applicable (not rsynced) |
| `.github/workflows/ci.yml` | Modify | Medium: widens the CI mypy step | 5 | High (100% single author) | not applicable (not rsynced) |
| `tox.ini` | Modify | Low: widens the typecheck env command | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_toolchain.py` | Modify | Medium: widens the local mypy gate definition | 3 | High (100% single author) | not applicable (not rsynced) |
| `rules/coding.md` | Modify | Low: scope sentence update only | 10 | High (97% single author) | not applicable (not rsynced) |
| `skills/python-lint-typecheck/workflow.md` | Modify | Low: quoted command updates only | 7 | High (94% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low: section 2 backlog and command text only | 25 | High (99% single author) | not applicable (not rsynced) |

## Design
- Classification: Path B (31 target files; CI and gate configuration change), the same shape as the seven slices frozen before it.
- Architecture: two independent layers. Layer 1, the 24 test files: fix each reported error at its use site with annotations, narrowing, or `cast`. Dominant families: `arg-type` (207, call-site shapes into `scripts/rag/` APIs), `attr-defined` (39, attributes on locally-built or stubbed objects), `union-attr` (16, narrowing needed before attribute access), suppression debt (11 malformed comments fixed-then-removed; 13 `unused-ignore` suppressions deleted outright — `warn_unused_ignores = true` already reports them, checked in Step 2), then `method-assign` 9, `operator` 8, singles. Layer 2, the 4 gate places plus the two scope-quoting files plus `rules/toolchain.md`: replace the two named rag file paths with `tests/rag` in one edit per place, keeping all quoted commands byte-identical (testmypy001 `REQ-002` seven-naming-places parity); the pre-commit hook stays untouched (`pass_filenames` false, `.pre-commit-config.yaml:18-24`), checked in Step 2). No `scripts/` production file gains code.
- Dependency graph (Step 5): the 24 test files import `scripts/rag/` modules whose typed APIs drive the errors (read-only context); `tests/rag` has no conftest of its own and the parent `tests/conftest.py` is already gated (the Issue's note that its `:411` fix lowered counts by one is confirmed by the re-measurement); the gate-config chain (`pyproject.toml` `files` → bare command → hook; `ci.yml`/`tox.ini`/gate-definition parity via `tools/run_validation_gates.py drift`; `rules/toolchain.md:26,32` command quotes; `rules/coding.md:94` and `skills/python-lint-typecheck/workflow.md:38,43,55,173` scope quotes) is identical to the one mapped in the seven preceding slice Plans; `rules/tool-gates.md` carries no mypy scope text (grep at plan time), so it needs no edit.
- Order: fix all 24 files to a clean `tests/rag` mypy run first (Phase 1, descending error count: the 127-error file first, in its own pass per UNK-01), then swap the two file entries for the directory entry (Phase 2) — widening the gate before the files are clean would red CI.
- Historical analysis (Step 5): `tests/rag` measured 309 errors unchanged between Issue filing and plan time (the Issue itself re-measured same-day). `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` for the target rows. The seven earlier Plans in this cycle are the shape precedents.
- Predictable fallout check (results):
  - Simulated full-slice gate probe (run at plan time): all frozen slices' paths + `tests/rag` → `Found 1076 errors in 148 files (checked 1180 source files)`, no duplicate module names; without the mcp marker the same run refuses with the `conftest` clash (checked in Step 2).
  - The two subsumed named files are type-clean today (they pass in the bare gate run; checked in Step 2), so replacing them changes nothing until Phase 1 finishes.
  - `rules/tool-gates.md`: no mypy Run cell to sync (grep at plan time); `tools/run_validation_gates.py drift` currently reports 55 checkers mapped, hooks in parity.
  - Doc sizes: `check_skill_size.py --headroom` at plan time — `rules/toolchain.md` 4814 B, `rules/coding.md` 12704 B, `skills/python-lint-typecheck/workflow.md` 2451 B headroom; this slice's quote edits are roughly neutral in size (two file paths become one directory path), within headroom.
  - Known-failure baseline: the plan changes no assertions, so `tools/known_test_failures_baseline.txt` entries are unaffected; the slice baseline is 1235 passed (measured at plan time).
- Operational dependency inspection: N/A — no dependency additions; type-only edits use existing imports.

## Implementation steps
1. **Phase 1: Type-only fixes in the 24 test files**
   - [ ] Fix each error in `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/test_augment_refiner.py`, `tests/rag/test_rag_repository.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_fts_fallback.py`, `tests/rag/test_rerank_validation.py`, `tests/rag/test_chunk_rendering_shapes.py`, `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/test_fts_japanese.py`, `tests/rag/test_db_connection.py`, `tests/rag/ingestion/test_delete_chain.py`, `tests/rag/test_llm_client_timeout.py`, `tests/rag/test_rag_quality_regression.py`, `tests/rag/test_rag_pipeline_stage.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/ingestion/test_crawler_utils_hops.py`, `tests/rag/ingestion/test_chunk_utils.py`, `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_robots.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_chunk_grouping.py`, `tests/rag/ingestion/test_rag_ingester_callback.py` (descending error count) with annotations, narrowing, or `cast`; delete the 13 `unused-ignore` suppressions, fix-then-remove the 11 malformed `type: ignore` comments, and delete any suppression mypy reports as unused (add a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed); re-run mypy on each file after editing it (`REQ-001`, `REQ-002`, `REQ-005`)
2. **Phase 2: Gate entry swap and rule update**
   - [ ] Replace the `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/test_rag_stages.py` entries with `tests/rag` in the four gate places: `pyproject.toml` `[tool.mypy] files`, `.github/workflows/ci.yml` mypy step, `tox.ini` typecheck env command, and the `mypy` gate definition paths in `tools/_validation_gate_toolchain.py`, keeping the explicit commands identical; update the quoted scope in `rules/coding.md` (`:94`) and `skills/python-lint-typecheck/workflow.md` (`:38,43,55,173`) to match; the pre-commit hook entry stays unchanged (`REQ-003`)
   - [ ] Update `rules/toolchain.md` section 2: drop `tests/rag` from the backlog sentence, record the remaining-slice counts re-measured at implementation time, and show `tests/rag` as a directory in section 2's quoted command lines; then `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and `uv run python tools/run_validation_gates.py drift` (`REQ-004`)
3. **Phase 3: Verification**
   - [ ] Run `uv run mypy --no-namespace-packages tests/rag` (expect clean), `uv run mypy --no-namespace-packages --no-incremental` (expect Success on the widened file set), `uv run pytest tests/rag -q`, `uv run python tools/run_validation_gates.py`, and the full suite; no `scripts/` or deploy file changed, so no deploy step applies — the scripts-touching gate set is verified via `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`, which skips `diff-cover` per `rules/toolchain.md` section 7 when no `scripts/` file changed (`REQ-006`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| slice typing | Static check | `uv run mypy --no-namespace-packages tests/rag` | `Success: no issues found` | 309 errors in 24 files, 60 source files (measured 2026-12-25 at plan time) |
| Full-slice gate probe | Static check | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/audit_store tests/tools tests/db tests/integration tests/mcp_servers tests/rag` (with the mcp marker present) | No `Source file found twice` / `Duplicate module named`; only backlog errors before Phase 1 | probe today: 1076 errors in 148 files, 1180 source files, no clash (probe 2026-12-25 at plan time) |
| Bare gate command | Static check | `uv run mypy --no-namespace-packages --no-incremental` | `Success: no issues found` on the widened file set | `Success: no issues found in 698 source files` (2026-12-25) |
| slice suite | Unit | `uv run pytest tests/rag -q` | 1235 passed, unchanged counts | 1235 passed in 14.45 s (2026-12-25) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run) |
| Gate parity | Static check | `uv run python tools/run_validation_gates.py drift` | All checkers mapped, hooks in parity | `OK: 55 rules/tool-gates.md checker(s) all mapped; pre-commit hooks in parity` (2026-12-25) |
| Doc sizes of the edited rule/skill files | Static check | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`; `--headroom rules/coding.md`; `--headroom skills/python-lint-typecheck/workflow.md` | No finding after the edits | headroom 4814 B / 12704 B / 2451 B (2026-12-25) |

## Risks
- **Risk**: the 127-error file `tests/rag/ingestion/test_ingester.py` is large enough that a fix pass could take many edits and accidentally touch behavior → **Mitigation**: fix it in its own pass with per-edit mypy re-measurement and re-run its module tests after each batch of edits (UNK-01); the slice suite run is the behavior check.
- **Risk**: deleting 24 suppressions (11 malformed, 13 unused) can expose previously masked type errors (the counted 309 could grow) → **Mitigation**: delete-and-re-measure per file inside Phase 1 (UNK-02); newly exposed errors are fixed with types under the same Requirement; the Requirement, not the count table, defines done.
- **Risk**: the remaining backlog slices edit the same seven naming places, so concurrent implementation creates textual conflicts and stale count claims → **Mitigation**: implement slices sequentially in the filing order and re-read the gate lines before editing; each slice re-measures the remaining backlog at implementation time before its `rules/toolchain.md` edit (recorded in `Assumptions`).
- **Risk**: counts drift between plan time and implementation (sibling counts moved 556 → 559 and 1096 → 1085 within one day) → **Mitigation**: Phase 1's first action is a fresh re-measurement; the Requirement, not the count table, defines done.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Type-only fixes in the 24 test files | Completed | — | 20261226-120958 | Phase 1 |
| 2 | Gate entry swap and rule update | Completed | — | 20261226-120958 | Phase 2 |
| 3 | Verification runs | Completed | 20261226-120957 | 20261226-120957 | plan-level gate: all 31 procedure docs closed with per-doc proofs; tests/rag mypy 309 -> 0 (60 source files) and the mypy gate now covers the directory as a single entry in pyproject.toml, CI, tox and the gate toolchain with identical scope quotes in the seven naming places; primary mypy Success (1202 source files); drift, skill-size, suppression and docs-consistency gates Pass; full suite green |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-001653_01_tests_rag_ingestion_test_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_02_tests_rag_ingestion_test_ingestion_summary.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_03_tests_rag_test_augment_refiner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_04_tests_rag_test_rag_repository.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_05_tests_rag_ingestion_test_ingestion_freshness.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_06_tests_rag_test_rag_pipeline.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_07_tests_rag_test_fts_fallback.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_08_tests_rag_test_rerank_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_09_tests_rag_test_chunk_rendering_shapes.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_10_tests_rag_ingestion_test_crawl_persister_lang.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_11_tests_rag_test_fts_japanese.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_12_tests_rag_test_db_connection.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_13_tests_rag_ingestion_test_delete_chain.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_14_tests_rag_test_llm_client_timeout.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_15_tests_rag_test_rag_quality_regression.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_16_tests_rag_test_rag_pipeline_stage.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_17_tests_rag_test_pipeline_refiner_fallback_counters.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_18_tests_rag_ingestion_test_crawler_utils_hops.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_19_tests_rag_ingestion_test_chunk_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_20_tests_rag_ingestion_test_rag_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_21_tests_rag_ingestion_test_robots.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_22_tests_rag_ingestion_test_crawler_redirects.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_23_tests_rag_ingestion_test_chunk_grouping.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_24_tests_rag_ingestion_test_rag_ingester_callback.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-001653_25_pyproject.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001653_26_.github_workflows_ci.yml.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001653_27_tox.ini.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001653_28_tools__validation_gate_toolchain.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001653_29_rules_coding.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001653_30_skills_python-lint-typecheck_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-001653_31_rules_toolchain.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-203646_tmrag001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 22:20
- **Evidence revision**: 0999734a297c1ce2fec6ff55d8349b1d23e48bf6 — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/test_augment_refiner.py`, `tests/rag/test_rag_repository.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_fts_fallback.py`, `tests/rag/test_rerank_validation.py`, `tests/rag/test_chunk_rendering_shapes.py`, `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/test_fts_japanese.py`, `tests/rag/test_db_connection.py`, `tests/rag/ingestion/test_delete_chain.py`, `tests/rag/test_llm_client_timeout.py`, `tests/rag/test_rag_quality_regression.py`, `tests/rag/test_rag_pipeline_stage.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/ingestion/test_crawler_utils_hops.py`, `tests/rag/ingestion/test_chunk_utils.py`, `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_robots.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_chunk_grouping.py`, `tests/rag/ingestion/test_rag_ingester_callback.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tox.ini`, `tools/_validation_gate_toolchain.py`, `rules/coding.md`, `skills/python-lint-typecheck/workflow.md`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_ingester.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_ingester.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_ingester.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_ingestion_summary.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_ingestion_summary.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_ingestion_summary.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_augment_refiner.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_augment_refiner.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_augment_refiner.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_rag_repository.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_rag_repository.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_rag_repository.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_ingestion_freshness.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_ingestion_freshness.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_ingestion_freshness.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_rag_pipeline.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_rag_pipeline.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_rag_pipeline.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_fts_fallback.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_fts_fallback.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_fts_fallback.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_rerank_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_rerank_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_rerank_validation.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_chunk_rendering_shapes.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_chunk_rendering_shapes.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_chunk_rendering_shapes.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_crawl_persister_lang.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_crawl_persister_lang.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_crawl_persister_lang.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_fts_japanese.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_fts_japanese.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_fts_japanese.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_db_connection.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_db_connection.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_db_connection.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_delete_chain.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_delete_chain.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_delete_chain.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_llm_client_timeout.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_llm_client_timeout.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_llm_client_timeout.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_rag_quality_regression.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_rag_quality_regression.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_rag_quality_regression.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_rag_pipeline_stage.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_rag_pipeline_stage.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_rag_pipeline_stage.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/test_pipeline_refiner_fallback_counters.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/test_pipeline_refiner_fallback_counters.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/test_pipeline_refiner_fallback_counters.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_crawler_utils_hops.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_crawler_utils_hops.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_crawler_utils_hops.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_chunk_utils.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_chunk_utils.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_chunk_utils.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_rag_ingester.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_rag_ingester.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_rag_ingester.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_robots.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_robots.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_robots.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_crawler_redirects.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_crawler_redirects.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_crawler_redirects.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_chunk_grouping.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_chunk_grouping.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_chunk_grouping.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-001 | Summary; Problem (309 errors while ungated; suppression debt); Required Changes (fix with types only; stale ignores deleted) | `tests/rag/ingestion/test_rag_ingester_callback.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-002 | Constraints (no runtime change in tests; production typing reported, not made) | `tests/rag/ingestion/test_rag_ingester_callback.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-005 | Constraints (no type: ignore without the justified form) | `tests/rag/ingestion/test_rag_ingester_callback.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (directory entry replaces the two file entries, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `pyproject.toml` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (directory entry replaces the two file entries, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `.github/workflows/ci.yml` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (directory entry replaces the two file entries, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tox.ini` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (directory entry replaces the two file entries, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `tools/_validation_gate_toolchain.py` | 2 | AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Summary and Required Changes (directory entry replaces the two file entries, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `rules/coding.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Summary and Required Changes (directory entry replaces the two file entries, identically); Acceptance Criteria (gate places agree); Background correction to seven naming places | `skills/python-lint-typecheck/workflow.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-004 | Required Changes (update rules/toolchain.md backlog and commands); Documentation Impact | `rules/toolchain.md` | 2, 3 | AC-5 | N/A | Explicit in issue |
| REQ-006 | Acceptance Criteria (full suite unchanged); Testing Expectations | N/A: verification only, no file row | 3 | AC-4 | pytest tests/rag; full-suite run; run_validation_gates.py | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-001653 -->
