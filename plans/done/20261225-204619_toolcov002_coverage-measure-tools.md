## Goal
- Settle the coverage-scope question for `tools/` by recording the scripts-only decision with its measured reason in `rules/toolchain.md`, and close the direct-reference gap for the `tools/` modules that no test file names, by adding companion test modules for the 13 private helpers that carry neither a test reference nor an existing exemption.

## Priority
Medium

## Scope
- **In-Scope**: a coverage-scope decision record in `rules/toolchain.md` section 7; 13 new companion test modules under `tests/tools/` for the private `_`-prefixed helpers; mutation proofs for each new companion; `tests/tools`, gate, and full-suite verification runs.
- **Out-of-Scope**: changing `pyproject.toml` or `.github/workflows/ci.yml` (measurement is not extended); adding `tools/` to the coverage source (rejected by the recorded decision); any change to `tools/` code (read-only; a suspected defect is filed as a follow-up Issue); companion tests for the 8 public tools already carrying `no test: <reason>` triage rows; companion tests for the 2 helpers now already referenced by tests; retiring or restructuring `tools/` modules.
- **Dependencies**: N/A: none. The `toolcov001` precedent is archived and needs no ordering (checked in Step 1b: no active Plan references this Issue).

## Background
`pyproject.toml` `[tool.coverage.run]` sets `source = ["scripts"]`, so the measured `coverage.xml` covers 466 files, all under `scripts/` (parsed 2026-12-25); `diff-cover` therefore never sees a `tools/` file. The 2026-12-25 analysis mapped every test file's imports, `patch()` strings, and referenced tool filenames: 23 `tools/` modules have zero test references (Explicit in code, confidence High): `_adr_decision_identifier_rules`, `_detect_unexecuted_archive`, `_docs_content_policy_helpers`, `_docs_size_exceptions`, `_known_deviation_identifiers`, `_stepmap_delete_measurement`, `_validation_gate_ids`, `_workitem_archived_check`, `_workitem_pass_timestamp`, `_workitem_plan_scaffold`, `_workitem_release_unit_check`, `_workitem_route`, `_workitem_slug_rules`, `_workitem_status_check`, `_workitem_trace`, `apply_procedure_corrections`, `fix_procedure_decision_notes`, `fix_procedure_status_cells`, `normalize_execution_status_sections`, `replace_procedure_batch_notes`, `scan_import_graph`, `set_cycle_rows`, `summarize_pytest_failures`. They are live pipeline machinery: a whole-repository text scan shows each is referenced by other tools, gates, or workflow documents (for example `fix_procedure_status_cells` by 9 files), so this is a test gap, not dead code. Several private helpers are exercised indirectly through their parent tool's test (for example `_adr_decision_identifier_rules` via `check_adr_structure.py`); the analysis flagged them because no test names them. `toolcov001` (`issues/done/20261225-072843_toolcov001_four-untested-tools-lack.md`) already added companion tests for the four public tools the unreferenced-tool inventory flagged, but did not change coverage measurement.

Verification update (re-verified in this cycle's Step 2 at HEAD `c8da4c121`; corrected facts supersede the Issue's Background):

- The `pyproject.toml` claim holds: `source = ["scripts"]` at `pyproject.toml:168`; the repo-root coverage.xml (run 2026-12-25 16:27) holds 466 classes, all `scripts/`-rooted (checked in Step 2).
- Refuted for 2 of the 23: `_detect_unexecuted_archive` is referenced by `tests/tools/test_manage_workitem_stage.py` and `_workitem_trace` by 6 test files (companions added by upstream commit `2a26569fc` after the Issue was filed). 21 of the 23 modules still have zero test references (checked in Step 2 with a fixed-string scan over `tests/`).
- The Issue's exemption question is already answered for 8 of the 21: `apply_procedure_corrections`, `fix_procedure_decision_notes`, `fix_procedure_status_cells`, `normalize_execution_status_sections`, `replace_procedure_batch_notes`, `scan_import_graph`, `set_cycle_rows`, `summarize_pytest_failures` each carry a `no test: <reason>` cell in the `tools/TOOL_DESCRIPTIONS.md` triage table (rows at `:87-93`, `:104`, checked in Step 2).
- The remaining 13 zero-reference modules are all private `_`-prefixed shared-base helpers, listed in `tools/TOOL_DESCRIPTIONS.md` without a triage-status column (private helpers are excluded from the inventory triage stages — `tools/TOOL_DESCRIPTIONS.md:77`, checked in Step 2). 12 of the 13 are imported by a parent tool that has a same-named companion test under `tests/tools/` (`check_adr_structure.py`, `check_docs_content_policy.py`, `check_docs_structure.py`, `check_known_deviation_sync.py`, `run_validation_gates.py`, `check_workitem_structure.py`, `generate_workitem.py`, `manage_workitem_stage.py` — verified companion files exist, checked in Step 2); `_stepmap_delete_measurement.py` has no importer (a one-shot `plans/done/` measurement aid per its own docstring and `tools/TOOL_DESCRIPTIONS.md:77`, checked in Step 2).
- Coverage fact the Issue did not state: with `--cov=tools` over `tests/tools`, all 23 modules measure 100% statements with zero missing lines (example: `_workitem_route.py` 80/80, `set_cycle_rows.py` 138/138), while the whole `tools/` tree measures 35.95% (measured 2026-12-25 at plan time). The gap is name-level pinning, not statement coverage.
- `_stepmap_delete_measurement.py` accepts `--root DIR` (its usage block), so a companion can run it over a fixture-built tree without touching the live repository (checked in Step 2).
- Gate baselines at plan time: `check_test_taxonomy.py` `no findings`; `check_tool_descriptions_sync.py` `No issues found`; `check_module_size.py` `ALL OK`; `rules/toolchain.md` 13489 B with 6991 B headroom under its 20480 B ceiling (measured 2026-12-25).

## Problem
A regression in a shared pipeline helper — a workitem table reader, a gate-id list, a status writer — is invisible to every coverage gate and surfaces only as a failure during a live issue-to-plan-to-implementation run. Coverage percentage is not a pin: the 13 helpers measure 100% statement coverage through their parents' companions, yet no test names them, so a rename or a helper-local behavior change is caught only through whatever the parent test happens to exercise.

## Reason for Change
The pipeline toolchain is in continuous use (five pipeline cycles on 2026-12-25 alone), and `toolcov001` has just established the tools companion-test shape; the zero-reference list is fresh and measured.

## Implementation Intent
Record the coverage-scope decision first (per the Issue's instruction order): keep `source = ["scripts"]` and state in `rules/toolchain.md` section 7 why `tools/` stays out of the measured coverage — the `diff-cover` gate is a production-code gate, `tools/` quality is enforced by its own 3942-test suite plus the checker gates, and the measured CI coverage budget stays untouched. Then add one thin companion module per private helper (`test_<stem>.py` in `tests/tools/`, the leading underscore dropped, the `toolcov001` same-name idiom), importing the helper in-process and pinning its observable helper-level behavior: the regexes and decision-list scoping for the ADR/docs helpers, the argv-token and checker-id rules for `_validation_gate_ids`, the filename/slug/status/archived/release-unit rules for the workitem helpers, the scaffold and pass-timestamp behavior for the generation helpers, the route table for `_workitem_route`, and the `--root` verdict output for `_stepmap_delete_measurement` over a fixture-built tree. Mutation-proof every companion. No `tools/`, `pyproject.toml`, or CI changes.

## Requirements
- `REQ-001`: Record in `rules/toolchain.md` section 7 that coverage measurement stays scripts-only by decision, with the measured reason: `diff-cover` gates production changes; `tools/` is enforced by the `tests/tools` suite and the checker gates (`check_tool_descriptions_sync.py`, `check_module_size.py`); extending the source would import 466+ `tools/` files into every CI coverage run for no gate benefit. `pyproject.toml` and `.github/workflows/ci.yml` stay unchanged.
- `REQ-002`: Add `tests/tools/test_adr_decision_identifier_rules.py`, `tests/tools/test_docs_content_policy_helpers.py`, `tests/tools/test_docs_size_exceptions.py`, `tests/tools/test_known_deviation_identifiers.py` importing each helper in-process and pinning its public constants, regexes, and scoping helpers.
- `REQ-003`: Add `tests/tools/test_validation_gate_ids.py` pinning the two changed-file argv tokens and `_checker_id_from_command` behavior.
- `REQ-004`: Add `tests/tools/test_workitem_archived_check.py`, `tests/tools/test_workitem_release_unit_check.py`, `tests/tools/test_workitem_status_check.py`, `tests/tools/test_workitem_slug_rules.py` pinning the archived-status, release-unit, status-vocabulary, and filename-slug rules.
- `REQ-005`: Add `tests/tools/test_workitem_pass_timestamp.py`, `tests/tools/test_workitem_plan_scaffold.py`, `tests/tools/test_workitem_route.py` pinning the pass-timestamp fill, plan-scaffold extraction, and stage-route table behavior.
- `REQ-006`: Add `tests/tools/test_stepmap_delete_measurement.py` running the module over a fixture-built `--root` tree (never the live repository) and pinning the per-Plan verdict lines and total line.
- `REQ-007`: Mutation-proof every one of the 13 new companions (perturb the pinned behavior in the helper, confirm the companion fails, revert), recorded in Execution Status Notes, per the `toolcov001` precedent.
- `REQ-008`: All gates stay green: `tests/tools` passes, `check_test_taxonomy.py`, `check_tool_descriptions_sync.py`, `check_mock_patch_targets.py`, `check_module_size.py`, and `check_skill_size.py --headroom rules/toolchain.md` report no findings; the repo-root `coverage.xml` keeps its scripts-only class set (no `tools/` classes) because the measurement decision was recorded, not changed.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Edit: add coverage-scope decision record | Section 7 runs `--cov=scripts` but never states the scope is a decision; the Issue requires the decision recorded with its reason | `REQ-001` / `AC-1` | `pyproject.toml:168` `source = ["scripts"]`; 15666 B of 20480 B used (checked in Step 2) | `tests/tools/test_run_validation_gates.py` (gate-doc consumer scan) | Verified |
| `tests/tools/test_adr_decision_identifier_rules.py` | Create companion test module | Zero test references to `_adr_decision_identifier_rules`; exercised only via `test_check_adr_structure.py` | `REQ-002` / `AC-2` | 0 stem hits in tests (checked in Step 2); 137/137 statements under `--cov=tools` (measured at plan time) | `itself` | Verified |
| `tests/tools/test_docs_content_policy_helpers.py` | Create companion test module | Zero test references; exercised only via `test_check_docs_content_policy.py` | `REQ-002` / `AC-2` | 0 stem hits (checked in Step 2); 5/5 statements (measured at plan time) | `itself` | Verified |
| `tests/tools/test_docs_size_exceptions.py` | Create companion test module | Zero test references; the highest-churn helper of the 13 (23 commits in 30 d) | `REQ-002` / `AC-2` | 0 stem hits (checked in Step 2); 1/1 statement (measured at plan time) | `itself` | Verified |
| `tests/tools/test_known_deviation_identifiers.py` | Create companion test module | Zero test references; exercised only via `test_check_known_deviation_sync.py` | `REQ-002` / `AC-2` | 0 stem hits (checked in Step 2); 29/29 statements (measured at plan time) | `itself` | Verified |
| `tests/tools/test_validation_gate_ids.py` | Create companion test module | Zero test references; gate-id rules underpin the gate table, `rules/tool-gates.md`, and pre-commit hooks | `REQ-003` / `AC-2` | 0 stem hits (checked in Step 2); 44/44 statements (measured at plan time) | `itself` | Verified |
| `tests/tools/test_workitem_archived_check.py` | Create companion test module | Zero test references; exercised only via `test_check_workitem_structure.py` | `REQ-004` / `AC-2` | 0 stem hits (checked in Step 2); 44/44 statements (measured at plan time) | `itself` | Verified |
| `tests/tools/test_workitem_release_unit_check.py` | Create companion test module | Zero test references; same parent-only exercise | `REQ-004` / `AC-2` | 0 stem hits (checked in Step 2); 60/60 statements (measured at plan time) | `itself` | Verified |
| `tests/tools/test_workitem_status_check.py` | Create companion test module | Zero test references; status vocabulary shared by plan and procedure checks | `REQ-004` / `AC-2` | 0 stem hits (checked in Step 2); 11/11 statements (measured at plan time) | `itself` | Verified |
| `tests/tools/test_workitem_slug_rules.py` | Create companion test module | Zero test references; slug rule shared by `generate_workitem.py` and `check_workitem_structure.py` | `REQ-004` / `AC-2` | 0 stem hits (checked in Step 2); 29/29 statements (measured at plan time) | `itself` | Verified |
| `tests/tools/test_workitem_pass_timestamp.py` | Create companion test module | Zero test references; exercised only via `test_generate_workitem.py` | `REQ-005` / `AC-2` | 0 stem hits (checked in Step 2); 28/28 statements (measured at plan time) | `itself` | Verified |
| `tests/tools/test_workitem_plan_scaffold.py` | Create companion test module | Zero test references; same parent-only exercise | `REQ-005` / `AC-2` | 0 stem hits (checked in Step 2); 22/22 statements (measured at plan time) | `itself` | Verified |
| `tests/tools/test_workitem_route.py` | Create companion test module | Zero test references; stage-route table used by `manage_workitem_stage.py` | `REQ-005` / `AC-2` | 0 stem hits (checked in Step 2); 80/80 statements (measured at plan time) | `itself` | Verified |
| `tests/tools/test_stepmap_delete_measurement.py` | Create companion test module | Zero test references and zero importers: the only helper with no parent test exercising it by name chain in this list's gate sense; pins its `--root` CLI | `REQ-006` / `AC-2` | 0 stem hits and 0 importer files repo-wide (checked in Step 2); 31/31 statements under `--cov=tools` (measured at plan time) | `itself` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_adr_decision_identifier_rules.py` | Helper under pin: notation constants, decision-list scoping, `check_decision_identifiers` | `tests/tools/test_adr_decision_identifier_rules.py`, `REQ-002` |
| `tools/_docs_content_policy_helpers.py` | Helper under pin (5 statements) | `tests/tools/test_docs_content_policy_helpers.py`, `REQ-002` |
| `tools/_docs_size_exceptions.py` | Helper under pin (exception file read by `check_docs_structure.py`) | `tests/tools/test_docs_size_exceptions.py`, `REQ-002` |
| `tools/_known_deviation_identifiers.py` | Helper under pin: deviation-id extraction shared with `check_known_deviation_sync.py` | `tests/tools/test_known_deviation_identifiers.py`, `REQ-002` |
| `tools/_validation_gate_ids.py` | Helper under pin: argv tokens, `expand_each_file`, `_checker_id_from_command` | `tests/tools/test_validation_gate_ids.py`, `REQ-003` |
| `tools/_workitem_archived_check.py` | Helper under pin: archived-procedure/plan status findings | `tests/tools/test_workitem_archived_check.py`, `REQ-004` |
| `tools/_workitem_release_unit_check.py` | Helper under pin: release-unit row findings | `tests/tools/test_workitem_release_unit_check.py`, `REQ-004` |
| `tools/_workitem_status_check.py` | Helper under pin: Execution Status vocabulary | `tests/tools/test_workitem_status_check.py`, `REQ-004` |
| `tools/_workitem_slug_rules.py` | Helper under pin: slug regex, cap, normalization, filename parse | `tests/tools/test_workitem_slug_rules.py`, `REQ-004` |
| `tools/_workitem_pass_timestamp.py` | Helper under pin: pass-timestamp fill behavior | `tests/tools/test_workitem_pass_timestamp.py`, `REQ-005` |
| `tools/_workitem_plan_scaffold.py` | Helper under pin: plan-scaffold extraction | `tests/tools/test_workitem_plan_scaffold.py`, `REQ-005` |
| `tools/_workitem_route.py` | Helper under pin: stage-route table consumed by `manage_workitem_stage.py` | `tests/tools/test_workitem_route.py`, `REQ-005` |
| `tools/_stepmap_delete_measurement.py` | Module under pin: `propose`-over-`plans/done` verdict output, `--root` handling | `tests/tools/test_stepmap_delete_measurement.py`, `REQ-006` |
| `tests/tools/test_check_adr_structure.py` | Parent-companion style to mirror (in-process import idiom) | `REQ-002` |
| `tests/tools/test_manage_workitem_stage.py` | Parent-companion style; also the file that already references `_detect_unexecuted_archive` | `REQ-005` |
| `tests/tools/test_compare_worktree_with_remote.py` | `toolcov001` companion shape (docstring citation of the source Issue/Plan) | `REQ-002`-`REQ-006` |
| `rules/toolchain.md` | Section 7 hosts the coverage commands the decision record annotates | `REQ-001` |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory rows describe each helper's contract the companions pin; the 8 existing `no test:` exemption rows satisfy the Issue's AC for the public tools | `REQ-002`-`REQ-006` |
| `plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md` | Companion-module and mutation-proof precedent | `REQ-007` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rules/toolchain.md` section 7 carries a coverage-scope decision paragraph stating scripts-only, the reason, and that `tools/` quality is enforced by `tests/tools` plus the checker gates; `pyproject.toml` and `.github/workflows/ci.yml` show no diff; the repo-root `coverage.xml` run afterwards still contains only `scripts/` classes.
- `AC-2` (`REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`): a fixed-string stem scan over `tests/` returns at least one hit for each of the 13 helper stems (`adr_decision_identifier_rules`, `docs_content_policy_helpers`, `docs_size_exceptions`, `known_deviation_identifiers`, `validation_gate_ids`, `workitem_archived_check`, `workitem_release_unit_check`, `workitem_status_check`, `workitem_slug_rules`, `workitem_pass_timestamp`, `workitem_plan_scaffold`, `workitem_route`, `stepmap_delete_measurement`), the hit being the same-named companion. (At plan time all 13 stems return 0 hits — the detector fails before the fix, as required.) The 8 exempt public tools keep their existing `no test:` triage rows, and the 2 already-referenced helpers need nothing.
- `AC-3` (`REQ-007`): each of the 13 companions has one recorded mutation proof (helper perturbed, companion failed, reverted) in Execution Status Notes.
- `AC-4` (`REQ-008`): `uv run pytest tests/tools -q` shows no new failure against the plan-time baseline; `check_test_taxonomy.py`, `check_tool_descriptions_sync.py`, `check_mock_patch_targets.py`, `check_module_size.py`, and `check_skill_size.py --headroom rules/toolchain.md` all report clean; the full suite shows no new failure against `tools/known_test_failures_baseline.txt`.

## Tests
- The 13 new companion modules are the tests; one pinned case per pinned behavior: notation constants and each `check_decision_identifiers` finding kind (`REQ-002`); the docs-size exception file parse (`REQ-002`); deviation-id extraction and comparison (`REQ-002`); the two argv tokens, `expand_each_file`, and `_checker_id_from_command` per command shape (`REQ-003`); slug regex accept/reject cases, cap truncation, `parse_issue_filename` three-part/negative cases (`REQ-004`); archived-status and release-unit finding builders over fixture documents (`REQ-004`); status-vocabulary accept/reject values (`REQ-004`); pass-timestamp and plan-scaffold fill over template fixtures (`REQ-005`); route-table entries per stage (`REQ-005`); `--root` verdict lines and total line over a fixture `plans/done` tree with and without `Delete` rows (`REQ-006`).
- Mutation proofs for all 13 per the `toolcov001` precedent: perturb the pinned behavior inside the helper, confirm the matching companion fails, revert.

## Documentation Impact
N/A: no `docs/*.md` change — the decision record lands in `rules/toolchain.md` (a `rules/` file, required by `REQ-001`), and `tools/TOOL_DESCRIPTIONS.md` changes only if a tool is fixed, which is out of scope (Issue Documentation Impact).

## Assumptions
- Owner decision from the Issue's Unresolved Questions is proceeded with the recommended option per this cycle's instruction: coverage stays scripts-only (decision recorded, measurement not extended), and the 13 private helpers get their own thin companion modules rather than a blanket parent-test exemption, consistent with this Plan's Background finding that statement coverage is not a name-level pin; falsifiable by owner reversal (a recorded decision is one paragraph and companions are deletable).
- The `toolcov001` companion shape applies: same-named module in `tests/tools/`, in-process import, docstring citing the source Issue/Plan, mutation proof per companion; the leading underscore is dropped in test filenames because pytest does not collect `_*.py` (checked in Step 2: no existing `tests/tools/` file starts with an underscore).
- The 13 helpers are shared-base libraries with no CLI of their own (except `_stepmap_delete_measurement`, which takes `--root`), so companions pin function behavior in-process, not subprocess exit codes (checked in Step 2).
- `tools/` sources are unchanged by this Plan, so the plan-time `--cov=tools` statement counts stay valid through implementation.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The exact assertion set per helper: each helper's full public surface (constants, regexes, finding builders) must be read to decide which observable behaviors to pin without over-pinning internals | Per-helper reading at implementation time | Phase 1-3 steps read each helper first, pin its documented contract (the `tools/TOOL_DESCRIPTIONS.md` row states it), and record any behavior that looks wrong as a finding instead of pinning or fixing it | False |
| UNK-02 | Whether `_stepmap_delete_measurement`'s verdict output is stable enough to pin as a characterization test (it runs `propose` from `tools/propose_step_mapping.py`, whose behavior may evolve) | None blocking: the output format is documented in the helper's docstring | Pin the per-Plan verdict line shape and total line over a fixture tree as `characterization`; if the format changes upstream, the companion is updated with it (characterization semantics) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Low: decision-record paragraph only | 23 | High (99% single author) | not applicable (not rsynced) |
| `tests/tools/test_adr_decision_identifier_rules.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_docs_content_policy_helpers.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_docs_size_exceptions.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_known_deviation_identifiers.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_validation_gate_ids.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_workitem_archived_check.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_workitem_release_unit_check.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_workitem_status_check.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_workitem_slug_rules.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_workitem_pass_timestamp.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_workitem_plan_scaffold.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_workitem_route.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/tools/test_stepmap_delete_measurement.py` | Create | Low: new companion module | N/A (new) | N/A (new) | not applicable (rsynced) |

## Design
- Architecture: each companion imports its helper in-process (`tools._workitem_slug_rules`-style module import, the idiom of `tests/tools/test_check_adr_structure.py` and the `toolcov001` companions) and pins the documented contract stated in that helper's `tools/TOOL_DESCRIPTIONS.md` row; only `_stepmap_delete_measurement` runs as a subprocess over a `--root` fixture tree. No `scripts/` or `tools/` file gains code, so the import-layer contract, module-size gate, and tool-descriptions sync are untouched by construction.
- Dependency graph (Step 5): the 13 helpers sit one layer below 8 parent tools that already have companion tests; the new companions add a direct test→helper edge without changing tool→tool edges. `_validation_gate_ids` is the deepest consumer (its ids compare the gate table, `rules/tool-gates.md` Run cells, and pre-commit hooks), so its companion pins the id derivation on representative commands rather than the current table content (a table change must not break it). `_workitem_slug_rules` is consumed by both `generate_workitem.py` and `check_workitem_structure.py`; its companion pins the shared rule once.
- Order: helpers grouped by parent tool (ADR/docs checkers, gate ids, workitem checkers, workitem generators, then the standalone measurement aid), so each step's `tests/tools` run stays close to the parent companions that already exercise the same helpers — a regression shows up immediately next to the parent's expectations. `_docs_size_exceptions.py` (23 commits in 30 days, the churn hotspot among the 13, checked in Step 5) is pinned first inside Phase 1.
- Historical analysis: `tools/fill_affected_areas.py` fills `Churn (30d)`/`Bus Factor` (13 targets new files, `N/A (new)`; `rules/toolchain.md` churn filled by the tool); `toolcov001` (commit `2a26569fc`) is the shape precedent; the 13 helpers show 0-2 commits in 30 days apart from the hotspot (checked in Step 5).
- Predictable fallout check (results):
  - `check_tool_descriptions_sync.py`: stays clean — no `tools/` file changes; new test files do not enter the inventory scan stages (checked in Step 2/5).
  - `check_test_taxonomy.py`: clean — `tests/tools` is not a classified area (`tools/check_test_taxonomy.py:11-15`) and the new modules carry no taxonomy marker, matching the existing `toolcov001` companions (15 of 142 `tests/tools` files carry `pytestmark`, checked in Step 5).
  - `check_skill_size.py --headroom rules/toolchain.md`: 6991 B headroom; the decision paragraph is budgeted under ~700 B.
  - Known-failure baseline: `tools/known_test_failures_baseline.txt` holds none of the 13 helper names (checked in Step 5).
  - Repo-scan marker rule: only `_stepmap_delete_measurement` reads a repository; its companion passes a fixture `--root`, so no `repo_scan` marker is needed and the live tree is never read (checked in Step 2).
  - Consumer scan: no shipped file imports test modules; new companions cannot break existing importers (checked in Step 5).
- Operational dependency inspection: N/A — no dependency additions; companions use `pytest` and stdlib only.

## Implementation steps
1. **Phase 1: Decision record + checker-side helpers**
   - [ ] Add the coverage-scope decision paragraph to `rules/toolchain.md` section 7 (scripts-only, reason, enforcement path for `tools/`), then run `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` and `uv run python tools/run_validation_gates.py` for the `rules/` change (`REQ-001`)
   - [ ] Add `tests/tools/test_docs_size_exceptions.py`, `tests/tools/test_docs_content_policy_helpers.py`, `tests/tools/test_adr_decision_identifier_rules.py`, `tests/tools/test_known_deviation_identifiers.py` pinning the contracts of `tools/_docs_size_exceptions.py`, `tools/_docs_content_policy_helpers.py`, `tools/_adr_decision_identifier_rules.py`, `tools/_known_deviation_identifiers.py`, run `uv run pytest tests/tools -q -k "docs_size or docs_content_policy or adr_decision or known_deviation"` (`REQ-002`)
   - [ ] Add `tests/tools/test_validation_gate_ids.py` pinning the contract of `tools/_validation_gate_ids.py`, run `uv run pytest tests/tools -q -k "validation_gate_ids"` (`REQ-003`)
2. **Phase 2: Workitem helpers and the measurement aid**
   - [ ] Add `tests/tools/test_workitem_archived_check.py`, `tests/tools/test_workitem_release_unit_check.py`, `tests/tools/test_workitem_status_check.py`, `tests/tools/test_workitem_slug_rules.py` pinning the contracts of the four `tools/_workitem_archived_check.py`, `tools/_workitem_release_unit_check.py`, `tools/_workitem_status_check.py`, `tools/_workitem_slug_rules.py` helpers, run `uv run pytest tests/tools -q -k "workitem_archived or workitem_release_unit or workitem_status or workitem_slug"` (`REQ-004`)
   - [ ] Add `tests/tools/test_workitem_pass_timestamp.py`, `tests/tools/test_workitem_plan_scaffold.py`, `tests/tools/test_workitem_route.py` pinning the contracts of `tools/_workitem_pass_timestamp.py`, `tools/_workitem_plan_scaffold.py`, `tools/_workitem_route.py`, run `uv run pytest tests/tools -q -k "workitem_pass or workitem_plan_scaffold or workitem_route"` (`REQ-005`)
   - [ ] Add `tests/tools/test_stepmap_delete_measurement.py` pinning the `--root` fixture-tree verdict output of `tools/_stepmap_delete_measurement.py` (`REQ-006`)
   - [ ] Run mutation proofs for each of the 13 companion modules added by the Phase 1 and Phase 2 items (perturb the pinned behavior in the helper, confirm failure, revert), recording each in Execution Status Notes (`REQ-007`)
3. **Phase 3: Verification**
   - [ ] Run `uv run pytest tests/tools -q`, `uv run python tools/check_test_taxonomy.py`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_mock_patch_targets.py`, `uv run python tools/check_module_size.py`, `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`, then the full suite and a `--cov` run confirming `coverage.xml` still holds only `scripts/` classes; no `scripts/` or deploy file changed, so no deploy step applies, verified via `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` (`REQ-008`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| The 13 new companion modules | Unit | `uv run pytest tests/tools -q` | All pass | 3942 passed in 153.88 s (2026-12-25 `tests/tools` run with `--cov=tools` at plan time) |
| Whole suite | Integration | `uv run pytest -q` | No new failure against `tools/known_test_failures_baseline.txt` | 20850 passed, 12 skipped in 1191.64 s (2026-12-25 full run at plan time) |
| Direct-reference detector | Static check | `rg -l -F "<helper stem>" tests/` per helper stem | >=1 hit per stem after implementation | 0 hits for all 13 helper stems (checked in Step 2) — the detector fails before the fix |
| `tools/` helper coverage (informational) | Coverage run | `uv run pytest tests/tools -q --cov=tools --cov-report=term` | Each of the 13 helpers stays at 100% statements | all 23 Issue-listed modules at 0 missing lines, `tools/` root 35.95% (measured 2026-12-25 at plan time) |
| Decision-record size | Static check | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | No finding | `rules/toolchain.md: 13489 B, ceiling 20480 B, headroom 6991 B` (2026-12-25) |
| Tool inventory sync | Static check | `uv run python tools/check_tool_descriptions_sync.py` | `No issues found` unchanged | `No issues found` (2026-12-25) |
| Taxonomy of new modules | Static check | `uv run python tools/check_test_taxonomy.py` | `test taxonomy: no findings` | `test taxonomy: no findings` (2026-12-25) |
| Module size gate (regression guard) | Static check | `uv run python tools/check_module_size.py` | `ALL OK` unchanged | `ALL OK - every scripts/ module is at most 32768 B.` (2026-12-25) |
| diff-cover | Coverage gate | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | N/A: no `scripts/` Python target — the gate skips `diff-cover` per `rules/toolchain.md` section 7 when no `scripts/` file changed | scripts-only `coverage.xml` (466 classes, run 2026-12-25 16:27) |

## Risks
- **Risk**: a companion exposes a suspected defect in a helper (the Issue's Out-of-Scope forbids fixing tools) → **Mitigation**: pin only measured current behavior, file a follow-up Issue with the reproduction, do not edit the helper.
- **Risk**: companions over-pin helper internals and freeze future checker refactors (12 of 13 helpers were split out of parents by `split_module_nodes.py`) → **Mitigation**: pin only the contract stated in each helper's `tools/TOOL_DESCRIPTIONS.md` row; implementation steps read the helper before writing assertions.
- **Risk**: `rules/toolchain.md` edit breaks a doc-pin or the skill-size ceiling → **Mitigation**: paragraph budgeted under the measured 6991 B headroom; `check_skill_size.py --headroom` and `check_canonical_document_prose.py` run in the Phase 1 gate sequence.
- **Risk**: `_stepmap_delete_measurement` companion reads the live repository and mislabels itself under the `repo_scan` rule → **Mitigation**: fixture-built `--root` tree only (the module supports it, checked in Step 2); no marker needed, and `check_test_taxonomy.py` plus the marker-rule scan stay clean.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Decision record + checker-side helpers | Completed | — | 20261226-044524 | Phase 1 |
| 2 | Workitem helpers, measurement aid, mutation proofs | Completed | — | 20261226-044524 | Phase 2 |
| 3 | Verification runs | Completed | 20261226-044714 | 20261226-044714 | 2026-12-26 end-of-batch: tests/tools 4097 passed, 0 failed; taxonomy and docs gates clean; primary mypy Success (700 files); mypy tests/tools 29=29 vs HEAD baseline; full suite 21164 passed, 12 skipped, 0 failed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-234457_01_rules_toolchain.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-234457_02_tests_tools_test_adr_decision_identifier_rules.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-234457_03_tests_tools_test_docs_content_policy_helpers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-234457_04_tests_tools_test_docs_size_exceptions.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-234457_05_tests_tools_test_known_deviation_identifiers.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-234457_06_tests_tools_test_validation_gate_ids.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-234457_07_tests_tools_test_workitem_archived_check.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-234457_08_tests_tools_test_workitem_release_unit_check.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-234457_09_tests_tools_test_workitem_status_check.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-234457_10_tests_tools_test_workitem_slug_rules.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-234457_11_tests_tools_test_workitem_pass_timestamp.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-234457_12_tests_tools_test_workitem_plan_scaffold.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-234457_13_tests_tools_test_workitem_route.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-234457_14_tests_tools_test_stepmap_delete_measurement.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-194709_toolcov002_coverage-measure-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25 20:46
- **Evidence revision**: c8da4c121a4cde5e7052ee0f775a40045579324a
- **Related target files**: `rules/toolchain.md`, `tests/tools/test_adr_decision_identifier_rules.py`, `tests/tools/test_docs_content_policy_helpers.py`, `tests/tools/test_docs_size_exceptions.py`, `tests/tools/test_known_deviation_identifiers.py`, `tests/tools/test_validation_gate_ids.py`, `tests/tools/test_workitem_archived_check.py`, `tests/tools/test_workitem_release_unit_check.py`, `tests/tools/test_workitem_status_check.py`, `tests/tools/test_workitem_slug_rules.py`, `tests/tools/test_workitem_pass_timestamp.py`, `tests/tools/test_workitem_plan_scaffold.py`, `tests/tools/test_workitem_route.py`, `tests/tools/test_stepmap_delete_measurement.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (first bullet); Acceptance Criteria (first bullet) | `rules/toolchain.md` | 1 | AC-1 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-002 | Background (helper list); Required Changes (second bullet); Target Files or Areas | `tests/tools/test_adr_decision_identifier_rules.py` | 1, 2 | AC-2 | `tests/tools/test_adr_decision_identifier_rules.py` | Explicit in issue |
| REQ-002 | Background (helper list); Required Changes (second bullet); Target Files or Areas | `tests/tools/test_docs_content_policy_helpers.py` | 1, 2 | AC-2 | `tests/tools/test_docs_content_policy_helpers.py` | Explicit in issue |
| REQ-002 | Background (helper list); Required Changes (second bullet); Target Files or Areas | `tests/tools/test_docs_size_exceptions.py` | 1, 2 | AC-2 | `tests/tools/test_docs_size_exceptions.py` | Explicit in issue |
| REQ-002 | Background (helper list); Required Changes (second bullet); Target Files or Areas | `tests/tools/test_known_deviation_identifiers.py` | 1, 2 | AC-2 | `tests/tools/test_known_deviation_identifiers.py` | Explicit in issue |
| REQ-003 | Background (helper list); Required Changes (second bullet) | `tests/tools/test_validation_gate_ids.py` | 1, 2 | AC-2 | `tests/tools/test_validation_gate_ids.py` | Explicit in issue |
| REQ-004 | Background (helper list); Required Changes (second bullet) | `tests/tools/test_workitem_archived_check.py` | 2 | AC-2 | `tests/tools/test_workitem_archived_check.py` | Explicit in issue |
| REQ-004 | Background (helper list); Required Changes (second bullet) | `tests/tools/test_workitem_release_unit_check.py` | 2 | AC-2 | `tests/tools/test_workitem_release_unit_check.py` | Explicit in issue |
| REQ-004 | Background (helper list); Required Changes (second bullet) | `tests/tools/test_workitem_status_check.py` | 2 | AC-2 | `tests/tools/test_workitem_status_check.py` | Explicit in issue |
| REQ-004 | Background (helper list); Required Changes (second bullet) | `tests/tools/test_workitem_slug_rules.py` | 2 | AC-2 | `tests/tools/test_workitem_slug_rules.py` | Explicit in issue |
| REQ-005 | Background (helper list); Required Changes (second bullet) | `tests/tools/test_workitem_pass_timestamp.py` | 2 | AC-2 | `tests/tools/test_workitem_pass_timestamp.py` | Explicit in issue |
| REQ-005 | Background (helper list); Required Changes (second bullet) | `tests/tools/test_workitem_plan_scaffold.py` | 2 | AC-2 | `tests/tools/test_workitem_plan_scaffold.py` | Explicit in issue |
| REQ-005 | Background (helper list); Required Changes (second bullet) | `tests/tools/test_workitem_route.py` | 2 | AC-2 | `tests/tools/test_workitem_route.py` | Explicit in issue |
| REQ-006 | Background (helper list); Required Changes (second bullet) | `tests/tools/test_stepmap_delete_measurement.py` | 2 | AC-2 | `tests/tools/test_stepmap_delete_measurement.py` | Explicit in issue |
| REQ-007 | Testing Expectations (companion-test precedent); plans/done precedent's mutation-proof practice | N/A: verification only, no file row | 2 | AC-3 | mutation proof per companion, recorded in Execution Status Notes | Derived from confirmed evidence |
| REQ-008 | Acceptance Criteria (third bullet); Testing Expectations | N/A: verification only, no file row | 3 | AC-4 | tests/tools run; check_test_taxonomy; check_tool_descriptions_sync; check_mock_patch_targets; check_module_size; coverage.xml class set | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-234457 -->
