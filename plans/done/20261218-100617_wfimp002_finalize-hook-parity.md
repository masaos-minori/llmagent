## Goal
- Make `tools/finalize_procedures.py` run, for the Plan's active procedures, the same per-document traceability check that the `workitem-traceability` pre-commit hook gates on, so a target-file mismatch is reported when the documents are accepted and not at commit time.

## Priority
High

## Scope
- **In-Scope**: one added check in `finalize_procedures.py` (the hook's `check_workitem_traceability.py --active-only` run, reduced to the Plan's active procedures and to the categories the hook gates on); tests in `tests/tools/test_finalize_procedures.py`; the audit of the other hooks that act on `issues/`, `plans/` and `implementations/`, recorded in the tool's module docstring; the finalize rows of `tools/TOOL_DESCRIPTIONS.md`. The Step 3c and Step 4 text of the skill workflow is checked and left unchanged (see Design).
- **Out-of-Scope**: changing the hook configuration; changing what any checker detects, including `check_workitem_traceability.py` and its exit semantics; fixing the cause of a mismatch (the companion-path generator defect, already fixed and archived); moving the repository-wide checker run into the in-process list of `tools/_inprocess_checks.py`.
- **Dependencies**: The companion-related-targets Plan (wfimp001) that fixed the observed cause is already archived, so nothing is open. The siblings wfimp003 (stale-reference hints) and wfimp004 (release unit autofill) also edit `tools/TOOL_DESCRIPTIONS.md`; they touch different rows, none is a prerequisite, and no ordering bullet is recorded.

## Background
- The flowrev batch (2026-12-17) generated 102 procedure documents for 20 plans. `finalize_procedures.py` printed `OK:` while the `workitem-traceability` hook then rejected 16 documents. The tool runs `check_workitem_structure.py --file` and `detect_stale_references.py` per procedure, `append_plan_work_items.py <prefix> <plan> --dry-run` once per generation prefix, and `check_workitem_traceability.py --plan-coverage` once. The hook runs `check_workitem_traceability.py --active-only` over every active work item, which includes the per-document target-file equality check; the plan-coverage mode does not run it.

## Problem
- The acceptance step and the commit gate check different things, so a green acceptance result does not predict a passing commit.

## Reason for Change
- A failure at commit time costs a fix cycle after the Plan's procedures are written, and for the archived-plan flow after the Plan has been closed.

## Implementation Intent
- After the per-document checks, run `check_workitem_traceability.py --active-only --format json` once through the existing `run_check`, parse the findings, keep those whose `file` is one of the Plan's active procedures and whose `category` is one the hook gates on (`missing-source-file`, `target-file-mismatch`), and print each failing document in the existing `document | tool | exit N | first finding` format. The checker takes no file arguments, so the scope is applied to its output; the checker itself is not changed. Every check still runs after a failure, and a Plan that passes still prints exactly one `OK:` line.

## Requirements
- `REQ-001`: `finalize_procedures.py` runs the hook's traceability check once per run and reports, per active procedure of the Plan, each `missing-source-file` and `target-file-mismatch` finding, naming the document in the existing failing-row format and making the exit code 1.
- `REQ-002`: The check does not change the other behavior: all other checks still run after a failure, a Plan whose documents pass still prints exactly one `OK:` line in the current format, findings for documents outside the Plan and findings of categories the hook does not gate on are ignored, archived procedures (`--include-done`) are not checked, and a run whose output cannot be read is reported as a failing row, never skipped.
- `REQ-003`: The audit of the other hooks that act on `issues/`, `plans/` and `implementations/` is recorded in the module docstring: per hook, whether finalize covers it, and coverage is added for each cheap uncovered one (the audit found none besides this check).
- `REQ-004`: Unit tests in `tests/tools/test_finalize_procedures.py` cover a target-file mismatch naming the document, a passing Plan, a finding for another Plan's document, a non-gating category, a checker run with unreadable output, and a drift guard for the gating categories; `Recorder` and the call counts of the existing tests are updated for the added call.
- `REQ-005`: The finalize rows of `tools/TOOL_DESCRIPTIONS.md` state the added check; the Step 3c and Step 4 text of `skills/plan-to-implementation-procedure/workflow.md` was checked and stays unchanged because it remains true.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/finalize_procedures.py` | Modify: add the hook-scoped traceability run and its result handling in `run`, and extend the module docstring with the check list and the hook audit | `run` (line 269) runs the structure, stale, release-unit and `--plan-coverage` checks only; `--plan-coverage` produces coverage findings only (`tools/check_workitem_traceability.py:779-785`), so the per-document equality check never runs | `REQ-001`, `REQ-002`, `REQ-003`; AC-1, AC-2, AC-3, AC-5 | `run` at line 269 and the coverage call at lines 286-289; `CheckResult` (line 78) and `_print_failures` (line 208) reused for the row format; the module docstring at lines 5-10; consumers `tools/finalize_plan.py:42` (imports `CheckResult`, `run_check`) and `tools/manage_workitem_stage.py:93` (imports `find_procedures`), which stay unchanged (checked in Step 3) | `tests/tools/test_finalize_procedures.py` | Verified |
| `tests/tools/test_finalize_procedures.py` | Modify: add the new tests, give `Recorder` a JSON default for the traceability call, update the two `len(rec.calls) == 5` assertions | `Recorder` returns `No findings.` for every call (line 183), which is not JSON, and lines 198 and 212 pin the call count at 5 | `REQ-004`; AC-4, AC-5 | `Recorder` at line 164, the count assertions at lines 198 and 212, the fixtures `repo` (line 152) and `_stale_failure` (line 225) (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the check to the finalize rows | Row at line 158 lists "stale, structure, Plan coverage, and release-unit checks" and row at line 382 lists the exact commands; neither names the hook-scoped traceability run | `REQ-005`; AC-6 | The rows at lines 158 and 382 (checked in Step 3); `tools/check_tool_descriptions_sync.py` guards `tools/`↔`TOOL_DESCRIPTIONS.md` drift (`AGENTS.md` Global Rule 9) | `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Lines 48 and 387 describe finalize; both stay true after this change (see Design), so the file is read, not modified | `REQ-005` |
| `tools/check_workitem_traceability.py` | Owns the checker: `--active-only` and `--format` arguments (lines 725-745), the finding fields, the gating set in `main` (lines 795-797), and `find_target_file_mismatches`; it is not modified | `REQ-001`, `REQ-002`, `REQ-004` |
| `.pre-commit-config.yaml` | The hook definitions to compare against: `workitem-traceability` (line 114), `workitem-structure` (line 126), `plan-target-overlaps` (line 102), `archived-procedure-status` (line 120), `metadata-field-policy` (line 96), `docs-consistency` (line 24); read only | `REQ-001`, `REQ-003` |
| `tools/_inprocess_checks.py` | `run_checker` runs the traceability checker as a subprocess (it is not in the in-process list); defines the `(exit code, stdout, stderr)` contract | `REQ-001`, `REQ-002` |
| `tools/_report.py` | `ReportFinding` fields (`message`, `file`, `code`) that the JSON output renders as `detail`, `file`, `category` | `REQ-001` |
| `tools/finalize_plan.py` | Imports `CheckResult` and `run_check`; their signatures must not change | `REQ-002` |
| `tools/_validation_gate_defs.py` | Local gate definitions for the same directories, to confirm the audit | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): A fixture procedure of the Plan whose `Related target files` disagrees with its body makes `finalize_procedures.py` exit 1 and print a row that names the document, the tool `check_workitem_traceability.py`, and `target-file-mismatch`.
- AC-2 (`REQ-002`): A Plan whose documents pass still prints exactly one `OK:` line, with the same format as before, and exit 0.
- AC-3 (`REQ-002`): A finding for a document that is not one of the Plan's active procedures, a finding of a non-gating category, and a finding for an archived procedure under `--include-done` each leave the result unchanged; unreadable checker output is one failing row.
- AC-4 (`REQ-004`): The new tests fail when the added check is removed, and a drift guard fails when the checker's gating categories differ from the tool's set.
- AC-5 (`REQ-003`): The module docstring lists, per hook acting on `issues/`, `plans/` and `implementations/`, whether finalize covers it, and no uncovered hook that is cheap and blocks a commit remains.
- AC-6 (`REQ-005`): The finalize rows of `tools/TOOL_DESCRIPTIONS.md` name the added check, `skills/plan-to-implementation-procedure/workflow.md` has no diff, and `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`: stub `run_check` to return a `target-file-mismatch` JSON finding for one procedure and assert the failing row text and exit 1.
- `REQ-002`: all-pass Plan prints one `OK:` line and the traceability call is made once; a finding for another file, a finding with a non-gating category, and a finding for a done document are ignored; output that is not JSON gives one failing row.
- `REQ-002`: with `--include-done`, no traceability finding is attributed to an archived procedure.
- `REQ-004`: a drift guard reads the gating set of `check_workitem_traceability.main` and compares it with the tool's constant.
- `REQ-004`: end to end on a synthetic root with the real checker is not possible (the checker scans the repository root), so a live smoke run is part of the validation plan.

## Documentation Impact
- `N/A: no docs/*.md describes this tool`; the only documentation change is the `tools/TOOL_DESCRIPTIONS.md` rows (`REQ-005`). `rg` over `docs/` found no mention of `finalize_procedures`.

## Assumptions
- The hook gates on exactly the two categories in `main`'s `gating_categories` set (`tools/check_workitem_traceability.py:795`); the other categories are informational and the hook exits 0 for them, so reporting them would make finalize stricter than the commit gate and break AC-2.
- A finding's `file` equals the repository-relative path of the document (`doc.rel_path`, `tools/check_workitem_traceability.py:551`), which is the path `finalize_procedures.py` computes with `relative_to(root).as_posix()`; confirmed by a temporary fixture run in Step 3.
- One extra repository-wide checker run per finalize run is acceptable: it measured 3.9 s on this host.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the run time of the added repository-wide checker stays acceptable as the number of active work items grows | Only one measurement exists (3.9 s on this host with the current set of active documents) | Re-measure at implementation; if it exceeds the existing per-run cost noticeably, raise it as a separate Issue (moving the checker into `_inprocess_checks.py` is out of scope here) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/finalize_procedures.py` | Modify | Medium: imported by `tools/finalize_plan.py` (`CheckResult`, `run_check`) and `tools/manage_workitem_stage.py` (`find_procedures`); their symbols are not changed | N/A | N/A | not applicable (not rsynced) |
| `tests/tools/test_finalize_procedures.py` | Modify | Low: one test module | N/A | N/A | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: two table rows | N/A | N/A | not applicable (not rsynced) |

## Design
- Path A: 3 target rows. No public or runtime interface changes, no schema change; the importers of `finalize_procedures.py` use `CheckResult`, `run_check` and `find_procedures`, none of which changes.
- Chosen approach: one `run_check(root, "check_workitem_traceability.py", "--active-only", "--format", "json")` after the per-document loop (so the documents are final after `--apply`), a helper that parses its output with `json.loads`, keeps entries whose `file` is a path of an active procedure and whose `category` is in a module constant `GATING_CATEGORIES = ("missing-source-file", "target-file-mismatch")`, and builds one `CheckResult` per failing document (`tool` `check_workitem_traceability.py`, exit 1, output one `category: detail` line per finding) that `_print_failures` prints unchanged. A non-zero exit other than 1, or output that is not a JSON list, becomes one failing row for the Plan carrying the raw output. Archived procedures never appear because `--active-only` omits them, which matches the hook.
- Alternatives not chosen: (a) running the checker per document: it takes no file arguments and scans the whole repository, so it would cost about 4 s per document; (b) importing `find_target_file_mismatches` and calling it in process: it fixes the root to the repository's own, so a `--root` run or a test root would silently check the wrong tree, while `run_check` keeps the existing `root/tools` subprocess contract; (c) sharing the gating set through a constant exported by the checker: it would add a fifth target file, so the constant is duplicated and a drift-guard test compares it with the checker's source (the `gating_categories` set literal in `main`).
- Hook audit (checked in Step 3; recorded in the docstring by the procedure). Hooks that act on these directories, from `.pre-commit-config.yaml`: `workitem-structure` (`^(issues|plans|implementations)/[^/]+\.md$`, line 126): covered, finalize runs `check_workitem_structure.py --file` per procedure. `workitem-traceability` (line 114): not covered before this Plan; covered by REQ-001. `plan-target-overlaps` (`^plans/[^/]+\.md$`, line 102): acts on Plans, not procedures; `finalize_plan.py --stage post-freeze` runs it, so not added. `archived-procedure-status` (`^(implementations|plans)/done/`, line 120): acts on archived documents only; not added. `metadata-field-policy` (all Markdown, line 96): warning-only, exit 0 unless `--strict`, so it never blocks a commit; not added. `docs-consistency` (all Markdown, line 24): `tools/check_docs_quality.py` scans `docs/` only (`DOCS_DIR`, line 43); not applicable. `gates-hook-parity` (line 131): its file pattern excludes these directories; not applicable. Result: the traceability check is the only cheap uncovered hook that blocks a commit.
- Resolves the Issue's Unresolved Questions: the other uncovered hooks are the ones listed above, none of them a gap; the checker's arguments do not support scoping to documents (it has `--active-only`, `--plan-coverage`, `--format`, `--age-threshold-days` only), so the scope is applied to its JSON output.
- Workflow text decision (checked in Step 3): the Issue asks for the Step 4 text of `skills/plan-to-implementation-procedure/workflow.md` only "if the described checks change". Line 387 says `finalize_procedures.py` runs the coverage check "with the per-document checks", which stays true; line 48 and `workflow-edge.md:69` list the checks without claiming to be complete and already omit the release-unit check that `95e38554d` added to finalize. The file is 33715 B against the 33732 B ceiling in `tools/check_skill_size_baseline.txt` (17 B of headroom), so added text would risk the skill size gate and the sibling Plan wfimp003, which also needs room in that file. Neither file is changed.
- Predictable fallout check (checked in Step 3): `tools/finalize_procedures.py` is 11804 B against the 32768 B gate and is not in `tools/check_module_size_tools_baseline.txt`, so no split or baseline row; the test file grows by a few tests and is not a tools module; no covered instruction file gains text; no tool is added or removed, so the tool inventory gains no row. Consumer scan: not applicable, no symbol is renamed or removed.
- Validation baseline (checked in Step 5): `radon cc` on `tools/finalize_procedures.py`: `_classify_span` C (12), `classify_symbol` B (9), `run` B (9), the rest A or B; `vulture --min-confidence 80` reports nothing (exit 0); `bandit` reports 0 issues. diff-cover reads `scripts/` only and no `scripts/` file changes, so the diff-cover baseline is `N/A: no scripts/ change`; the 90% threshold of `rules/toolchain.md` section 7 is not measurable for this Plan. `run` is already B (9): the new call goes into a helper so `run` stays at or below its current complexity.

## Implementation steps
1. **Phase 1: Checker run in finalize**
   - [ ] In `tools/finalize_procedures.py`, add `GATING_CATEGORIES`, the helper that runs and filters the traceability check, its call in `run` after the per-document loop, and the module docstring text (check list and hook audit) (`REQ-001`, `REQ-002`, `REQ-003`; `tools/finalize_procedures.py`)
2. **Phase 2: Tests**
   - [ ] In `tests/tools/test_finalize_procedures.py`, update `Recorder` and the call counts, then add the mismatch, pass, other-document, non-gating, done-document, unreadable-output and drift-guard tests; confirm the new tests fail without the Phase 1 change (`REQ-004`; `tests/tools/test_finalize_procedures.py`)
3. **Phase 3: Documentation**
   - [ ] Update the finalize rows at lines 158 and 382 of `tools/TOOL_DESCRIPTIONS.md` (`REQ-005`; `tools/TOOL_DESCRIPTIONS.md`)
4. **Phase 4: Verification**
   - [ ] Run the validation plan commands, including the live smoke run with a temporary mismatching procedure that is removed afterwards. No deploy step: no `scripts/` or `config/` file changes, and `tools/` is not rsynced to a service (`REQ-001`, `REQ-002`, `REQ-004`; `tools/finalize_procedures.py`, `tests/tools/test_finalize_procedures.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_finalize_procedures.py` | Unit | `uv run pytest tests/tools/test_finalize_procedures.py tests/tools/test_finalize_plan.py -v` | New and existing tests pass; the new tests fail when the Phase 1 call is removed |
| `tools/finalize_procedures.py` | Static | `uv run ruff format tools/finalize_procedures.py tests/tools/test_finalize_procedures.py`, `uv run ruff check tools/finalize_procedures.py tests/tools/test_finalize_procedures.py`, `uv run mypy tools/finalize_procedures.py`, `uv run bandit tools/finalize_procedures.py`, `uv run radon cc tools/finalize_procedures.py -s` | No findings; `run` is not more complex than B (9) |
| `tools/finalize_procedures.py` | Smoke on live data | Create a temporary `implementations/` procedure whose `Source plan` is this Plan and whose `Related target files` disagrees with its body, run `uv run python tools/finalize_procedures.py plans/<this plan>.md`, then delete the temporary file | A row naming the temporary document and `target-file-mismatch`; exit 1; `git status --short` is clean afterwards |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py` (after `git add -N` of any new file), `git diff --stat -- skills/` | Exit 0; no diff under `skills/` |

## Risks
- **Risk**: The gating set is duplicated in `finalize_procedures.py`, so a change of the checker's gating categories makes finalize stricter or laxer than the hook without notice → **Mitigation**: a drift-guard test compares the constant with the `gating_categories` literal of `check_workitem_traceability.main` and fails on a difference; likelihood is low.
- **Risk**: The checker's JSON shape (`category`, `detail`, `file`) changes, so parsing breaks → **Mitigation**: the tests pin the shape with the real `ReportFinding` renderer (`tools/_report.py`), and an unreadable result is reported as a failing row, never as a pass.
- **Risk**: The repository-wide run reports a gating finding for the Plan's procedure that comes from another document's content → **Mitigation**: findings are matched by the finding's own `file`, so another document's finding is ignored; this equals what the hook reports for the same document.
- **Risk**: Sibling Issues wfimp003 and wfimp004 also edit `tools/TOOL_DESCRIPTIONS.md`, which can conflict textually → **Mitigation**: each Plan edits different rows; the later one rebases on the earlier.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Checker run, docstring and hook audit in `tools/finalize_procedures.py` | Completed | — | 20261218-113737 |  |
| 2 | Tests in `tests/tools/test_finalize_procedures.py` | Completed | — | 20261218-113737 |  |
| 3 | Documentation in `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261218-113737 |  |
| 4 | Verification of all three files | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-102624_01_tools_finalize_procedures.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261218-102624_03_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195113_wfimp002_finalize-hook-parity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-100617
- **Evidence revision**: 069c409e84923abe0f5ed213e27fd163d2ffe21a
- **Related target files**: `tools/finalize_procedures.py`, `tests/tools/test_finalize_procedures.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Required Changes, Acceptance Criteria; `tools/finalize_procedures.py:269`, `tools/check_workitem_traceability.py:779-785` | `tools/finalize_procedures.py` | 1, 4 | AC-1, AC-2, AC-3, AC-5 | `tests/tools/test_finalize_procedures.py` | Confirmed by repository evidence |
| REQ-002 | Issue: Constraints, Acceptance Criteria; `tools/check_workitem_traceability.py:795-797` | `tools/finalize_procedures.py` | 1, 4 | AC-1, AC-2, AC-3, AC-5 | `tests/tools/test_finalize_procedures.py` | Derived from confirmed evidence |
| REQ-003 | Issue: Required Changes, Acceptance Criteria; `.pre-commit-config.yaml` lines 24-131 | `tools/finalize_procedures.py` | 1, 4 | AC-1, AC-2, AC-3, AC-5 | `tests/tools/test_finalize_procedures.py` | Confirmed by repository evidence |
| REQ-004 | Issue: Required Changes, Testing Expectations | `tests/tools/test_finalize_procedures.py` | 2, 4 | AC-4, AC-5 | `tests/tools/test_finalize_procedures.py` | Explicit in issue |
| REQ-005 | Issue: Documentation Impact; `tools/TOOL_DESCRIPTIONS.md` lines 158 and 382 | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-6 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-102624 -->
