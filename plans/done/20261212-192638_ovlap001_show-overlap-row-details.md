## Goal
- Make `tools/check_plan_target_overlaps.py` print the overlapping Plan's row cells for the shared file behind `--show-rows`, so the Step 8b judgment can be made from the report instead of by grepping each other Plan, and let `finalize_plan.py --stage post-freeze` pass that option through.

## Priority
Low

## Scope
- **In-Scope**: `tools/check_plan_target_overlaps.py` — a `--show-rows` option (default off) that prints, per overlapping file and Plan, the row's `Change Responsibility` and `Reason for Modification` cells in text mode; `tools/_workitem_markdown.py` — the `Reason for Modification` cell exposed on `TargetRow`, which is the single canonical table parser both the overlap tool and the other work-item tools read; `tools/finalize_plan.py` — the option passed through to the overlap tool on the post-freeze stage; the three named test modules; and the `tools/TOOL_DESCRIPTIONS.md` rows for the option, the passed-through option, and the exposed column.
- **Out-of-Scope**: judging the overlap automatically; changing the default output, the exit code, or the `--format json` and `--format csv` payloads; printing row cells in machine-readable formats; the `detail` string's wording; the Step 8b judgment rules in `skills/issue-to-plan/workflow-edge.md`.
- **Dependencies**: none (the issue states none). The plan is the second of the two memo items, so it is written after the kdsync001 Plan and its rows do not overlap with that Plan's rows.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `329a048b09b3db9a600515ad5f93bbbe059c33fc` on 2026-12-13 (the plan's original revision was `5ea6a4b54f5287cafcf69e882ae177737ada480a`); all cited lines, coverage figures, module sizes, and the consumer-scan counts (53 tool, 28 test candidates) re-measure identically at the re-verified revision, and the measured values replace the issue's figures.

- `Explicit in code`, the report as it stands: `find_cross_plan_target_overlaps()` (`tools/check_plan_target_overlaps.py:102-127`) builds findings from `PlanDocument.target_files`, which is only the `File Path` column produced by `extract_target_file_rows()` (`:71-77`, `return [row.path for row in target_rows(text)]`), so a finding carries `category`, `file`, and `detail` (`make_finding()` at `:98`) and no row cells. `render_text()` (`:154-160`) prints one line per finding and the total, and `render_json()` (`:162`) and `render_csv()` (`:168`) write the same three keys.
- `Explicit in code`, what the judgment needs: the tool's own text ends with `verify their designs do not contradict each other before/while implementing` (`:118-124`), and `skills/issue-to-plan/workflow-edge.md` Step 8b (`:81-91`) requires reading the other Plan's design and classifying each finding as compatible, a sequencing dependency, or a conflict — which is the lookup the issue wants the report to carry.
- `Explicit in code`, the field gap: `TargetRow` (`tools/_workitem_markdown.py:75-83`) exposes `seq`, `line_index`, `path`, `responsibility`, `requirement`, and `tests` only, so `Reason for Modification` — template column index 2, per `templates/plan.md`'s header order — is not readable through `target_rows()`. `_DEFAULT_COLUMNS` (`:40`) maps `responsibility` to 1, `requirement` to 3, and `tests` to 5, and `target_rows()` resolves those three by header with the template positions as fallback (`:271-280`); no position is reserved for the reason column, which is why the overlap tool cannot print it.
- `Confirmed by repository evidence`, the single-parser choice: `target_rows()` is the only table parser for `Implementation Target Files`, and fourteen tools read it (`tools/TOOL_DESCRIPTIONS.md` row 100); every consumer reads named attributes (`row.path`, `row.tests`, `row.requirement`, `row.responsibility`), and the only construction site is `tools/_workitem_markdown.py:292`. Reading the cell through a new field therefore adds no second parser; parsing the reason cell locally in the overlap tool would duplicate header resolution that the shared base already owns. This is the recommended option, recorded as UNK-01.
- `Confirmed by repository evidence`, consumers of the added field are unaffected: the eleven readers named in row 100 read attributes that already exist, `tools/check_plan_target_rows.py:32-35` builds its own dict from `seq`/`path`/`tests`/`requirement`, and `tools/view_workitem.py:325,358` serializes its own `Item`, not `TargetRow`. No consumer enumerates the dataclass fields, so adding a field with a default changes no existing output.
- `Explicit in code`, the pass-through: `run_post_freeze()` (`tools/finalize_plan.py:87-100`) calls `run_check(root, "check_plan_target_overlaps.py", "--plan", plan)` and prints the report; `run()` (`:102-111`) takes five positional arguments and `tests/tools/test_finalize_plan.py:41,55,64,72,86,102,111` call it with exactly those five, so the new argument must be keyword-defaulted to keep every existing call working. `build_arg_parser()` (`:113-132`) is where the option is added.
- `Explicit in code`, the byte-identical requirement: `test_default_run_is_unchanged_without_plan` (`tests/tools/test_check_plan_target_overlaps.py:207`) and `test_plan_keeps_findings_naming_it_in_every_format` (`:138`) pin today's output and the machine formats; `test_post_freeze_reports_overlaps_without_failing` (`tests/tools/test_finalize_plan.py:95-105`) pins the exact call tuple `("check_plan_target_overlaps.py", "--plan", PLAN)`, so the option is passed only when it is set. The fixture `_plan_text()` (`tests/tools/test_check_plan_target_overlaps.py:19-36`) already carries a `Reason for Modification` cell, so the row test can assert the printed cell without a new fixture.
- `Confirmed by repository evidence`, exit-code contract: the tool is report-only and `main()` returns 0 in every case (`:202-222`), and the post-freeze stage always returns 0 (`tools/finalize_plan.py:87-100`); the option changes printed text only.
- Validation quality baseline: `uv run radon cc tools/check_plan_target_overlaps.py tools/_workitem_markdown.py tools/finalize_plan.py -s` — max B (7) at `find_cross_plan_target_overlaps()` and `main()` of the overlap tool, C (17) at `parse_table()` of the shared base with `target_rows()` at B (8), A (4) at `run_post_freeze()`; `uv run vulture --min-confidence 80` clean on all three; `uv run bandit -q -c pyproject.toml` clean on all three. Target-module coverage (`--cov=tools`) is 97% on `tools/check_plan_target_overlaps.py` (uncovered `:50,83,227`), 100% on `tools/_workitem_markdown.py`, and 93% on `tools/finalize_plan.py` (uncovered `:39,90-91,139,143`); the 58 tests in the three test modules pass at HEAD. CI coverage gate: `diff-cover --fail-under=90` (`rules/toolchain.md` section 7). Module sizes 7758 B, 11009 B, and 5435 B against `DEFAULT_LIMIT` 32768 B (`tools/check_module_size.py:43`) with no baseline row for any of the three, so the added option, field, and print fit without a new baseline entry. `pip-audit` unchanged (no dependency change).

## Problem
The overlap report names the Plans that share a file but not what each Plan does to it, so every Step 8b judgment repeats the same grep of the other Plan's `Change Responsibility` and `Reason for Modification` cells.

## Reason for Change
The report is the place the judgment is made, and it already has the row data in hand; carrying the two cells into the report turns a required manual lookup into one printed line per Plan.

## Implementation Intent
Expose the `Reason for Modification` cell on `TargetRow` through the header-resolved position already used for the other columns, with the template position 2 as the fallback, so the shared parser stays the single source of the table. Add `--show-rows` to the overlap tool, default off, and print each overlapping Plan's two cells as indented lines under the finding in text mode only. Keep `detail` byte-identical and keep `--format json` and `--format csv` unchanged, because the option is a readability aid for the human judgment step. Pass the option through `finalize_plan.py --stage post-freeze` as a keyword-defaulted argument so the existing positional calls and the pinned call tuple keep working. Record the commands and exit codes.

## Requirements
- `REQ-001`: `TargetRow` exposes the `Reason for Modification` cell, resolved by header name with template position 2 as the fallback, in the shared table parser rather than in a local parse inside the overlap tool.
- `REQ-002`: `tools/check_plan_target_overlaps.py` accepts `--show-rows`, default off.
- `REQ-003`: with `--show-rows`, each finding prints the `Change Responsibility` and `Reason for Modification` cells of every overlapping Plan's row for the shared file.
- `REQ-004`: without `--show-rows` the text, JSON, and CSV output is byte-identical to today's, and the `detail` string is unchanged.
- `REQ-005`: the exit code stays 0 for the tool and for `finalize_plan.py --stage post-freeze`; the tool remains report-only.
- `REQ-006`: `tools/finalize_plan.py` passes `--show-rows` to the overlap tool on the post-freeze stage only when the flag is set, and its existing positional call sites keep working.
- `REQ-007`: tests in the three named test modules fail before the change and pass after it, including a test with two Plans sharing one file.
- `REQ-008`: `tools/TOOL_DESCRIPTIONS.md` names the option on both tools and the column the shared parser exposes.

## Implementation Target Files
**Freeze status**: Frozen (all seven rows `Verified` per Initial validation; no duplicates between
Implementation Target Files and Reference Files; no directory, glob, component, group, or
vague-phrase rows; no citation issues or pending `--apply` wraps; no overlap with another
`Frozen` Plan on its own rows except `tools/TOOL_DESCRIPTIONS.md`, recorded by title with the
kdsync001 Plan at the original revision and judged compatible; at HEAD that Plan is archived in
`plans/done/` and the catalog rows the check reports are the testref001 and testhost001 Plans,
also judged compatible, see Assumptions; the text-mode-only scope of the option is
recorded in Unknowns as UNK-02 with the recommended option this Plan adopts).
Verified by `uv run python tools/finalize_plan.py plans/20261212-192638_ovlap001_show-overlap-row-details.md --stage post-freeze`.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_workitem_markdown.py` | Modify | Add the `Reason for Modification` field to `TargetRow` and resolve its column by header with template position 2 as the fallback in `target_rows()` | `REQ-001`, AC-1 | `:75-83` (`TargetRow` fields, no reason field), `:40` (`_DEFAULT_COLUMNS` has no reason position), `:271-280` (header resolution with template fallback), `:292` (the only construction site) | `tests/tools/test_workitem_markdown.py` | Verified |
| `tests/tools/test_workitem_markdown.py` | Modify | Assert the newly exposed cell, including the header-less fallback case, so the shared parser's contract is pinned | `REQ-001`, `REQ-007`, AC-1, AC-5 | `:195-203` (`test_target_rows_reads_paths_cells_and_sequence` asserts the three exposed cells and nothing else), `:226` (`test_target_rows_falls_back_to_template_positions_without_header_names`) | this row | Verified |
| `tools/check_plan_target_overlaps.py` | Modify | Add the `--show-rows` option and print each overlapping Plan's `Change Responsibility` and `Reason for Modification` cells in text mode; read the cells through the rows the parser already returns | `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, AC-2, AC-3, AC-4, AC-6 | `:71-77` (paths only), `:98` (`make_finding` three keys), `:102-127` (`find_cross_plan_target_overlaps`), `:154-160` (`render_text`), `:162-176` (JSON and CSV renderers), `:178-200` (`build_arg_parser`), `:202-222` (`main`, always 0) | `tests/tools/test_check_plan_target_overlaps.py` | Verified |
| `tests/tools/test_check_plan_target_overlaps.py` | Modify | Add the two-Plan shared-file test for the printed cells and keep the existing byte-identical default and format tests green | `REQ-003`, `REQ-004`, `REQ-005`, `REQ-007`, AC-2, AC-3, AC-4, AC-6 | `:19-36` (`_plan_text` already carries the reason cell), `:38` (`TestCrossPlanTargetOverlap`), `:138` (formats), `:207` (`test_default_run_is_unchanged_without_plan`) | this row | Verified |
| `tools/finalize_plan.py` | Modify | Add the keyword-defaulted `show_rows` argument to `run()` and `run_post_freeze()` and pass `--show-rows` to the overlap tool only when it is set; add the option to `build_arg_parser()` | `REQ-006`, AC-5, AC-6 | `:87-100` (`run_post_freeze` call and print), `:102-111` (`run`'s five positional parameters), `:113-132` (`build_arg_parser`), `:134-140` (`main`) | `tests/tools/test_finalize_plan.py` | Verified |
| `tests/tools/test_finalize_plan.py` | Modify | Add the pass-through test for the post-freeze stage, with the flag set and unset, without breaking the pinned call tuple or the positional calls | `REQ-006`, `REQ-007`, AC-5 | `:41,55,64,72,86,102,111` (positional `run()` calls), `:95-105` (`test_post_freeze_reports_overlaps_without_failing` pins the exact call tuple) | this row | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Name the new option on both tool rows and the `Reason for Modification` column the shared parser exposes | `REQ-008`, AC-7 | Row 100 lists the columns `target_rows()` resolves and does not name the reason column; rows 140 and 379 describe `finalize_plan.py` and its post-freeze call; rows 152 and 388 describe `check_plan_target_overlaps.py` and its options | `uv run python tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `templates/plan.md` | The canonical `Implementation Target Files` header order, which fixes `Reason for Modification` at template position 2 and is the fallback the shared parser uses | `REQ-001` |
| `skills/issue-to-plan/workflow-edge.md` | Step 8b (`:81-91`) is the judgment the printed cells serve; read to confirm the option does not change the judgment rules | `REQ-003` |
| `rules/tool-gates.md` | Row 63 is the `plan-target-overlaps` hook that runs the tool with default arguments, so the default output shape must not change | `REQ-004`, `REQ-005` |
| `skills/plan-to-implementation-procedure/workflow.md` | Step 2 runs the same tool (`:47,134`); read to confirm the added option does not change what the procedure step reads | `REQ-004` |
| `tools/check_plan_target_rows.py` | A `target_rows()` consumer (`:32-35`) that builds its own dict from `seq`/`path`/`tests`/`requirement`; read to confirm the added field does not change its output | `REQ-001` |
| `tools/view_workitem.py` | A `target_rows()` consumer that serializes its own `Item` (`:325,358`), not `TargetRow`; read to confirm the added field does not change its JSON shape | `REQ-001` |
| `tools/check_workitem_traceability.py` | A `target_rows()` consumer (`:579`) that reads `path` and `tests` only | `REQ-001` |
| `tests/tools/test_workitem_markdown.py` | Already a target row; the corpus test at `:286` reads every plan in the corpus through the parser, so the added field must not change its assertions | `REQ-001`, `REQ-007` |

## Acceptance Criteria
- AC-1: `TargetRow` exposes the `Reason for Modification` cell, resolved by header and by template position 2 without header names, and the test asserting it is red before the change.
- AC-2: with `--show-rows` each finding lists the `Change Responsibility` and `Reason for Modification` cells of every overlapping Plan's row for the shared file.
- AC-3: without `--show-rows` the output is byte-identical to today's, including `--format json` and `--format csv`, and the `detail` string is unchanged.
- AC-4: the tool stays report-only and exits 0 with and without the option.
- AC-5: `finalize_plan.py --stage post-freeze` passes `--show-rows` when the flag is set and does not add it when it is not; the existing positional call sites and the pinned call tuple still pass.
- AC-6: the three test modules pass, and the mutation check confirms each new test fails when its change is reverted.
- AC-7: `uv run python tools/check_tool_descriptions_sync.py` passes with the option named on both tool rows and the exposed column named on the shared-base row.

## Tests
- `uv run pytest tests/tools/test_workitem_markdown.py tests/tools/test_check_plan_target_overlaps.py tests/tools/test_finalize_plan.py` — the new tests are red before the source change and green after it (`REQ-007`, AC-1, AC-6).
- Two-Plan shared-file test: two fixtures written with `_plan_text()`, one shared file path, `--show-rows` on, asserting both rows' cells appear in the text output (`REQ-003`, AC-2).
- Byte-identical check: run the tool on the same fixtures with and without the option and compare the text, JSON, and CSV output with today's (`REQ-004`, AC-3).
- Mutation check: revert the `TargetRow` field and confirm its test fails; revert the option and confirm the overlap test fails; revert the pass-through and confirm the finalize test fails (`REQ-007`, AC-6).
- Deterministic runtime: the tests use `tmp_path` and a monkeypatched `ROOT_DIR`, not the live `plans/` tree, so they do not depend on the current plan corpus (`REQ-007`).
- Tool validation sequence of `routing.md` "Adding a new tool": `uv run ruff format`, `uv run ruff check --fix`, `uv run mypy`, and `uv run bandit` on the three changed source files, plus a smoke run on live data (`uv run python tools/check_plan_target_overlaps.py --show-rows` and `uv run python tools/finalize_plan.py <plan> --stage post-freeze --show-rows`) with the commands and exit codes recorded (`REQ-008`, AC-7).
- Coverage: `uv run pytest tests/tools/ --cov=tools --cov-report=term` and `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90`; the option branch and the new field path move from uncovered to covered (`REQ-007`, AC-6).

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` only: rows 100, 140, 152, 379, and 388 must name the new option and the exposed column (`REQ-008`). No governance document changes: the option does not change the report-only posture, the exit code, or the gate mapping, so `docs/00_governance/governance_04_documentation-checks.md` and `rules/tool-gates.md` stay as they are. `skills/issue-to-plan/workflow-edge.md` Step 8b is not changed; the option is an aid the workflow may use, not a new rule.

## Assumptions
- The shared parser stays the single source of the target table, so the reason cell is exposed on `TargetRow` (UNK-01, recommended option adopted here) rather than parsed locally in the overlap tool.
- Row cells are printed in text mode only, so `--format json` and `--format csv` payloads stay the three-key findings they are today; no consumer parses this tool's machine output (`tools/check_plan_target_overlaps.py` is run by the `plan-target-overlaps` hook with default arguments and by `finalize_plan.py --plan`, `rules/tool-gates.md` row 63).
- `run()` keeps its five positional parameters, so the new argument is keyword-defaulted; every existing call in `tests/tools/test_finalize_plan.py` passes unchanged.
- The pass-through applies only to the post-freeze stage, because the pre-freeze stage does not run the overlap tool.
- The tool remains report-only, so the option cannot change the exit code, and the pinned exit-code tests stay green.
- No module-size baseline row is needed: all three source files are far below `DEFAULT_LIMIT` 32768 B.
- Overlap with the kdsync001 Plan on `tools/TOOL_DESCRIPTIONS.md` is judged compatible: that Plan extends the `check_known_deviation_sync.py` row, this Plan extends rows 100, 140, 152, 379, and 388. Different rows of the same catalog file, so no design conflict; whichever lands second must re-read the file. Recorded from `uv run python tools/finalize_plan.py plans/20261212-192638_ovlap001_show-overlap-row-details.md --stage post-freeze`.
- Re-measured at HEAD `329a048b09b3db9a600515ad5f93bbbe059c33fc`, the overlap check reports `tools/TOOL_DESCRIPTIONS.md` shared with the testref001 and testhost001 Plans, because the kdsync001 Plan is archived in `plans/done/` and the check scans active Plans only. Both are judged compatible: those Plans add a new tool row each and reconcile the weak-verb prose count on line 5, while this Plan extends the existing rows for the option and the exposed column and writes no prose count. No design contradiction, and the same re-read rule applies to whichever lands second.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the `Reason for Modification` cell is exposed on `TargetRow` in the shared base or parsed locally inside the overlap tool | No owner decision; the shared base has no reason field (`tools/_workitem_markdown.py:75-83`, `_DEFAULT_COLUMNS` at `:40`) while the overlap tool has access to the raw table only through `target_rows()` | Recommended option adopted by this Plan: extend `TargetRow`, because `target_rows()` is the only `Implementation Target Files` parser and fourteen tools read it (`tools/TOOL_DESCRIPTIONS.md` row 100), so a local parse would duplicate header resolution. Report to the owner for confirmation | False |
| UNK-02 | Whether `--show-rows` must also print the cells in `--format json` and `--format csv` | No consumer reads this tool's machine-readable output, and the existing format tests pin the current three-key shape | Recommended option adopted by this Plan: text mode only; the option is a readability aid for the human Step 8b judgment. If the owner wants machine-readable cells, the field name must be agreed and the format tests extended | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_workitem_markdown.py` | Modify | Medium: a shared dataclass read by fourteen work-item tools; a new field with no consumer today | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_workitem_markdown.py` | Modify | Low, test-only | 2 | High (100% single author) | not applicable (rsynced) |
| `tools/check_plan_target_overlaps.py` | Modify | Low: a report-only hook with no parser; text output only, default unchanged | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_plan_target_overlaps.py` | Modify | Low, test-only | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/finalize_plan.py` | Modify | Low: the Step 8a/8b runner; the pass-through is additive and gated by a default-false flag | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_finalize_plan.py` | Modify | Low, test-only | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low, catalog text; `check_tool_descriptions_sync.py` compares the catalog against the live directory | 140 | Medium (2 authors) | not applicable (rsynced) |

## Design
- Path B (7 target rows, above the Path A threshold of 3; and a shared base dataclass field whose consumers are read by other tools), decided in Step 3 and recorded here.
- Architecture: no new module and no new responsibility. `tools/_workitem_markdown.py` keeps sole ownership of table parsing and gains one more exposed column; the overlap tool keeps sole ownership of the finding shape and gains one print path; `finalize_plan.py` keeps the runner role and forwards the option. The default text renderer is untouched.
- Contract: `TargetRow` gains `reason: str = ""`; the header lookup is `table.column("reason for modification")` with template position 2 as the fallback, matching the pattern already used for the other three columns. The overlap tool's finding dict keeps the same three keys, and the row cells are carried as a separate lookup so `render_json()` and `render_csv()` are unchanged.
- CLI: `check_plan_target_overlaps.py --show-rows` (default off, text mode only) and `finalize_plan.py --stage post-freeze --show-rows` (default off). `run()` and `run_post_freeze()` take `show_rows: bool = False` as a keyword argument so the five positional parameters keep their order.
- Predictable fallout check: module sizes stay under `DEFAULT_LIMIT` 32768 B; no skill, prompt, template, or routing file changes; no pinned count changes; the `plan-target-overlaps` hook runs the tool with default arguments, so its behavior is unchanged; `tools/check_tool_descriptions_sync.py` needs the three rows extended; the generated blocks are untouched.
- Consumer scan (`tools/scan_change_consumers.py --seed TargetRow --seed target_rows --seed check_plan_target_overlaps.py --seed finalize_plan.py`): 53 tool candidates — 3 in `tools/_workitem_markdown.py` (the shared-base target row), 2 in `tools/check_plan_target_overlaps.py` (the overlap target row), 1 in `tools/TOOL_DESCRIPTIONS.md` row 100 (the catalog target row), and 10 readers recorded as `not affected` because they read attributes that already exist (`tools/append_plan_work_items.py:68`, `tools/check_plan_target_rows.py:32-35`, `tools/check_workitem_traceability.py:579`, `tools/close_procedures_batch.py:218`, `tools/fill_affected_areas.py:120`, `tools/generate_repeated_procedures.py:73,105,143`, `tools/generate_requirement_traceability.py:103`, `tools/generate_workitem.py:329`), plus `tools/view_workitem.py:325,358` which serializes its own `Item`; 28 test candidates — 17 in `tests/tools/test_workitem_markdown.py` (the test target row), 10 in `tests/tools/test_check_plan_target_overlaps.py` and `tests/tools/test_finalize_plan.py` (the two test target rows), and 2 in `tests/tools/test_run_validation_gates.py:184,203` (gate mapping, not affected).
- Operational dependency inspection: no service, port, configuration key, or database surface changes; the tool runs from a pre-commit hook and from the workflow's Step 8 runner, both unchanged.

## Implementation steps
1. **Phase 1: failing tests**
   - [ ] Add the `TargetRow` reason-cell test, the two-Plan shared-file `--show-rows` test, the byte-identical-without-the-option test, and the `finalize_plan.py` pass-through tests; run them against the unfixed tools and record the red results (`REQ-001`, `REQ-003`, `REQ-004`, `REQ-006`, `REQ-007`, AC-1, AC-2, AC-3, AC-5; `tests/tools/test_workitem_markdown.py`, `tests/tools/test_check_plan_target_overlaps.py`, `tests/tools/test_finalize_plan.py`)
2. **Phase 2: shared-parser field**
   - [ ] Add the `reason` field to `TargetRow` and resolve its column by header with template position 2 as the fallback (`REQ-001`, AC-1; `tools/_workitem_markdown.py`)
3. **Phase 3: option and pass-through**
   - [ ] Add `--show-rows` to the overlap tool and print each overlapping row's two cells in text mode only, keeping `detail` and the machine formats byte-identical (`REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, AC-2, AC-3, AC-4; `tools/check_plan_target_overlaps.py`)
   - [ ] Add the keyword-defaulted pass-through to `finalize_plan.py` so the option reaches the overlap tool on the post-freeze stage only when set (`REQ-006`, AC-5; `tools/finalize_plan.py`)
4. **Phase 4: validation**
   - [ ] Run the tool validation sequence on the three changed source files — ruff format and check, mypy, bandit, a smoke run on live data with the option, and the three test modules with the mutation check and diff-cover (`REQ-007`, `REQ-008`, AC-6, AC-7; `tests/tools/test_check_plan_target_overlaps.py`, `tests/tools/test_finalize_plan.py`, `tests/tools/test_workitem_markdown.py`)
   - [ ] Extend the three catalog rows for the option and the exposed column and run `uv run python tools/check_tool_descriptions_sync.py` (`REQ-008`, AC-7; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run `uv run python tools/run_validation_gates.py` and record the commands and exit codes (all requirements; `tools/check_plan_target_overlaps.py`)

### Release units
**Unit**: red tests, shared field, and option | **Phases**: 1, 2, 3 | **Reason**: the overlap test prints cells that only exist after the shared-base field lands, so Phase 1 cannot be validated alone; the pass-through test depends on the option's name, so Phase 3 is released with the same unit. Phase 4 validation covers all three.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_workitem_markdown.py` | Unit, fixture-first | `uv run pytest tests/tools/test_workitem_markdown.py` | Red before Phase 2; green after it; the reason cell resolves by header and by template position 2 |
| `tests/tools/test_check_plan_target_overlaps.py` | Unit, fixture-first | `uv run pytest tests/tools/test_check_plan_target_overlaps.py` | Red before Phase 3; green after it; the two-Plan fixture prints both rows' cells, and the default output and both machine formats stay byte-identical |
| `tests/tools/test_finalize_plan.py` | Unit, stubbed runner | `uv run pytest tests/tools/test_finalize_plan.py` | Red before Phase 3; green after it; the call tuple gains `--show-rows` only when the flag is set |
| `tools/_workitem_markdown.py` | Tool sequence | `uv run ruff format tools/_workitem_markdown.py`, `uv run ruff check tools/_workitem_markdown.py`, `uv run mypy tools/_workitem_markdown.py`, `uv run bandit tools/_workitem_markdown.py` | Clean, no new finding |
| `tools/check_plan_target_overlaps.py` | Tool sequence | `uv run ruff format tools/check_plan_target_overlaps.py`, `uv run ruff check tools/check_plan_target_overlaps.py`, `uv run mypy tools/check_plan_target_overlaps.py`, `uv run bandit tools/check_plan_target_overlaps.py` | Clean, no new finding |
| `tools/finalize_plan.py` | Tool sequence | `uv run ruff format tools/finalize_plan.py`, `uv run ruff check tools/finalize_plan.py`, `uv run mypy tools/finalize_plan.py`, `uv run bandit tools/finalize_plan.py` | Clean, no new finding |
| `tools/check_plan_target_overlaps.py` | Live data smoke run | `uv run python tools/check_plan_target_overlaps.py` then `uv run python tools/check_plan_target_overlaps.py --show-rows` | First run byte-identical to today's, exit 0; second run prints the current audit-plan overlaps with both rows' cells for each shared file, exit 0 |
| `tools/finalize_plan.py` | Live data smoke run | `uv run python tools/finalize_plan.py plans/20261212-192638_ovlap001_show-overlap-row-details.md --stage post-freeze --show-rows` | Reports no overlap for this Plan's own rows, exit 0 |
| `tools/TOOL_DESCRIPTIONS.md` | Documentation consistency | `uv run python tools/check_tool_descriptions_sync.py` | Passes with the extended rows |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py`, plus `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90` | Lint, type, security, and coverage gates pass; the option branch and the new field path are covered |

## Risks
- **Risk**: adding a field to a dataclass read by fourteen tools could change an output that a consumer derives from the whole record → **Mitigation**: measured at HEAD that no consumer enumerates `TargetRow` fields; eleven read named attributes, `check_plan_target_rows.py` builds its own dict, and `view_workitem.py` serializes its own `Item`; the field defaults to an empty string, and a regression test asserts the existing assertions in `tests/tools/test_workitem_markdown.py` still pass.
- **Risk**: the byte-identical requirement is easy to break by rendering cells into the `detail` string → **Mitigation**: `detail` stays the same string and the cells are printed as separate lines by the text renderer only, and a test compares the with-and-without output byte-for-byte in all three formats.
- **Risk**: the pass-through changes the pinned call tuple in `tests/tools/test_finalize_plan.py` → **Mitigation**: the flag is forwarded only when set, so the existing test that pins `("check_plan_target_overlaps.py", "--plan", PLAN)` stays green; the new test asserts the tuple with the flag added.
- **Risk**: the option is a readability aid, so a future machine consumer could start depending on the printed cells and the text-only scope becomes a contract → **Mitigation**: recorded as UNK-02 with the adopted text-mode-only scope; if a consumer needs the cells, the finding key and the format tests are extended by a separate change.
- **Risk**: `--show-rows` prints cells for rows whose header names differ from the template, so the fallback position can point at the wrong column → **Mitigation**: header lookup takes precedence over the template position, and the header-less fallback case is asserted in `tests/tools/test_workitem_markdown.py`; a row with no reason cell prints an empty cell rather than a wrong one.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`. Default rows for a freshly generated Plan (replace with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: the four failing tests in the three test modules, recorded red against the unfixed tools | Completed | — | 2026-12-13 | procedure documents generated; red-before results recorded against the unfixed tools implemented 2026-12-13; red runs: parser 2, overlaps 2, finalize 1; green 13+39+12 tests; diff-cover 100%; gates exit 0 |
| 2 | Phase 2: the `reason` field and header-resolved position in the shared parser (`tools/_workitem_markdown.py`) | Completed | — | 2026-12-13 | procedure document generated implemented 2026-12-13; red runs: parser 2, overlaps 2, finalize 1; green 13+39+12 tests; diff-cover 100%; gates exit 0 |
| 3 | Phase 3: `--show-rows` and the text-mode print path (`tools/check_plan_target_overlaps.py`), and the keyword-defaulted pass-through (`tools/finalize_plan.py`) | Completed | — | 2026-12-13 | procedure documents generated implemented 2026-12-13; red runs: parser 2, overlaps 2, finalize 1; green 13+39+12 tests; diff-cover 100%; gates exit 0 |
| 4 | Phase 4: validation sequence, the five catalog rows (`tools/TOOL_DESCRIPTIONS.md`), mutation check, coverage, and the gates | Completed | — | 2026-12-13 | procedure documents generated; gates pass at revision 329a048; tool validation sequence of routing.md Adding a new tool with live smoke runs recorded implemented 2026-12-13; red runs: parser 2, overlaps 2, finalize 1; green 13+39+12 tests; diff-cover 100%; gates exit 0 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-020357_01_tools__workitem_markdown.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-020357_02_tests_tools_test_workitem_markdown.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261213-020357_03_tools_check_plan_target_overlaps.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261213-020357_04_tests_tools_test_check_plan_target_overlaps.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261213-020357_05_tools_finalize_plan.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261213-020357_06_tests_tools_test_finalize_plan.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261213-020357_07_tools_TOOL_DESCRIPTIONS.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261211-104225_ovlap001_show-overlap-row-details.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261212-192638
- **Evidence revision**: 329a048b09b3db9a600515ad5f93bbbe059c33fc
- **Related target files**: `tools/_workitem_markdown.py`, `tests/tools/test_workitem_markdown.py`, `tools/check_plan_target_overlaps.py`, `tests/tools/test_check_plan_target_overlaps.py`, `tools/finalize_plan.py`, `tests/tools/test_finalize_plan.py`, `tools/TOOL_DESCRIPTIONS.md` — the full list of `File Path` values from `Implementation Target Files` above

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent and the field gap; `tools/_workitem_markdown.py:75-83`, `:40`, `:271-280` | `tools/_workitem_markdown.py` | Phase 2 | AC-1 | `uv run pytest tests/tools/test_workitem_markdown.py`, mutation check | Confirmed by repository evidence |
| REQ-001 | Same evidence, test side | `tests/tools/test_workitem_markdown.py` | Phase 1 | AC-1, AC-6 | red-before/green-after run | Confirmed by repository evidence |
| REQ-002 | Implementation Intent and Required Changes; `tools/check_plan_target_overlaps.py:178-200` | `tools/check_plan_target_overlaps.py` | Phase 3 | AC-2, AC-3, AC-4 | `uv run pytest tests/tools/test_check_plan_target_overlaps.py` | Explicit in issue |
| REQ-003 | Implementation Intent and AC-1; `:154-160` text renderer, `:19-36` fixture | `tools/check_plan_target_overlaps.py` | Phase 3 | AC-2 | two-Plan shared-file test | Explicit in issue |
| REQ-003 | Same evidence, test side | `tests/tools/test_check_plan_target_overlaps.py` | Phase 1 | AC-2, AC-6 | red-before/green-after run, mutation check | Explicit in issue |
| REQ-004 | Constraints and AC-2; `test_default_run_is_unchanged_without_plan` at `:207`, format test at `:138` | `tests/tools/test_check_plan_target_overlaps.py` | Phase 1, Phase 4 | AC-3 | byte-identical comparison in text, JSON, and CSV | Explicit in issue |
| REQ-005 | Constraints; `main()` at `:202-222` always returns 0, `run_post_freeze()` at `tools/finalize_plan.py:87-100` | `tools/check_plan_target_overlaps.py` | Phase 3 | AC-4 | exit-code comparison before and after | Explicit in issue |
| REQ-006 | Required Changes and the pinned call tuple at `tests/tools/test_finalize_plan.py:95-105` | `tools/finalize_plan.py` | Phase 3 | AC-5 | pass-through tests with the flag set and unset | Explicit in issue |
| REQ-006 | Same evidence, test side | `tests/tools/test_finalize_plan.py` | Phase 1 | AC-5, AC-6 | red-before/green-after run, mutation check | Confirmed by repository evidence |
| REQ-007 | Testing Expectations | `tests/tools/test_check_plan_target_overlaps.py` | Phase 1, Phase 4 | AC-6 | targeted pytest run, mutation check, diff-cover | Explicit in issue |
| REQ-007 | Testing Expectations, shared-base side | `tests/tools/test_workitem_markdown.py` | Phase 1, Phase 4 | AC-6 | targeted pytest run, mutation check | Explicit in issue |
| REQ-007 | Testing Expectations, pass-through side | `tests/tools/test_finalize_plan.py` | Phase 1, Phase 4 | AC-6 | targeted pytest run, mutation check | Explicit in issue |
| REQ-008 | Testing Expectations (documentation consistency) and Documentation Impact; rows 100, 140, 152, 379, 388 | `tools/TOOL_DESCRIPTIONS.md` | Phase 4 | AC-7 | `uv run python tools/check_tool_descriptions_sync.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-020357 -->
