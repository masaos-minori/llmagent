## Goal
- Add a `--drift` mode to `tools/check_plan_citations.py` that reports, for each `path:LINE` citation of a Plan or Issue that has a backticked symbol in the same table cell or line, whether the symbol is at the cited lines, near them (with the offset), far from them, or absent from the file, and that exits non-zero when any citation drifted, and state in `templates/plan.md` that a line number is a hint and the symbol identifies the location, so Step 3a of `plan-to-implementation-procedure` no longer needs one manual comparison per citation.

## Priority
Medium

## Scope
- **In-Scope**: the `--drift` mode and its per-citation report; the rule that picks the symbols of a citation; the exit status; unit tests with fixture Plans and sources; the line-number policy sentence under the Repository Evidence guidance of `templates/plan.md`; the mention in Step 3a of `skills/plan-to-implementation-procedure/workflow.md` without growing that file; the size baseline row for it; the two rows of `tools/TOOL_DESCRIPTIONS.md` for the tool.
- **Out-of-Scope**: rewriting any existing Plan; `tools/verify_plan_symbol_counts.py`; changing the default output or exit status of `tools/check_plan_citations.py` (the `issue-creator` Step 9c check relies on it); a citation without a symbol is not guessed at.
- **Dependencies**: N/A: none open. The Plans for the step-mapping proposal (wfimp005) and the single finish command (wfimp006) also edit `skills/plan-to-implementation-procedure/workflow.md` (Step 4) and its size baseline row; this Plan edits Step 3a, so the edits are compatible and the size ceiling is the only shared constraint (see Assumptions).

## Background
- `tools/check_plan_citations.py` extracts `path:LINE` and `path:LINE-LINE` citations (the pattern `CITE`, line 30) and prints the cited lines for a person to compare; its findings are only a missing file, a start line past the end of the file, and a range end past the end of the file (lines 61-92). It has no mode that reports drift (the Issue's first Unresolved Question: confirmed, none). `tools/verify_plan_symbol_counts.py` re-measures symbol counts and does not read citations.
- In the flowrev batch (2026-12-17, 20 Plans) line numbers had shifted in the flowrev009, flowrev005, flowrev002, and flowrev018 Plans and an import line of flowrev020 was ten lines off; each was found by reading. Step 3a (`skills/plan-to-implementation-procedure/workflow.md:190`) tells the author to run the tool "first" and compare by eye.
- The sample of the cell shapes in practice (the Issue's second Unresolved Question), taken from `plans/done/20261216-2*flowrev*.md`: a `Repository Evidence` cell holds `` `path:LINE` `` or `` `path:LINE-LINE` `` followed or preceded by backticked names of the symbols it concerns (for example `` `scripts/agent/workflow/attempt_ops.py:18-52` holds `get_owner_id`, `lease_expires_from`, ... ``); a line of prose names a symbol and then the citation (`` `scripts/agent/workflow_engine_adapter.py:309` `` after "the adapter write"); and a few cells cite one path several times with different symbols. The count of citations per Plan is 2 to 26.

## Problem
- Detecting drift costs one manual comparison per citation and was done by reading.

## Reason for Change
- Step 3a is the main time cost of procedure generation; the part that compares a cited symbol with its cited line can be mechanical.

## Implementation Intent
- Keep the default mode as it is. With `--drift`, for each distinct citation find its context (the pipe-delimited cell when the citation is inside a table row, else the line), collect the backticked tokens of that context that are identifiers (letters, digits, underscore, dots, an optional `()`) and are not a path or a citation, and exclude a short list of words that name nothing (`None`, `True`, `False`, `self`, `N/A`). Search the cited file for each symbol as a whole word and classify the citation by the best result: `at` when a symbol occurs inside the cited range, `near` when the nearest occurrence is within a window (default 25 lines, `--near N`), reported with the signed offset, `far` when it occurs only beyond the window (nearest offset reported), `absent` when no candidate occurs in the file, and `unchecked` when the context has no symbol. `near`, `far`, and `absent` are drift. Print one line per citation and a summary, and exit 1 when any citation drifted or a missing-file or range finding remains, 0 otherwise, 2 on a usage or environment error.

## Requirements
- `REQ-001`: `--drift` prints, per distinct citation, its status (`at`, `near`, `far`, `absent`, `unchecked`), the cited location, the symbol used, and for `near` and `far` the signed offset to the nearest occurrence; the default mode prints and returns exactly what it did before.
- `REQ-002`: A citation whose context has no identifiable symbol is `unchecked` and is not counted as drift.
- `REQ-003`: With `--drift` the exit status is 1 when any citation is `near`, `far`, or `absent`, or the existing missing-file or out-of-range findings occur, 0 otherwise, and 2 on a usage or environment error as before.
- `REQ-004`: The tool stays read-only and resolves cited paths against `--root` as before.
- `REQ-005`: `templates/plan.md` states, under the Repository Evidence guidance, that a line number is a hint and that the symbol or content identifies the location.
- `REQ-006`: Step 3a names the `--drift` report in place of the sentence that only says the tool prints each cited line, without making `skills/plan-to-implementation-procedure/workflow.md` larger, and its baseline row equals the new size.
- `REQ-007`: Unit tests cover `at`, `near` with a negative and a positive offset, `far`, `absent`, `unchecked`, the table-cell and the line context, several citations in one cell, a repeated citation, the exit statuses, and the unchanged default mode; the tool's two rows in `tools/TOOL_DESCRIPTIONS.md` describe the mode.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_plan_citations.py` | Modify: add the `--drift` option, the context and symbol rules, the classification, and the drift report; keep the existing citation loop unchanged by moving it into a function | The tool prints cited lines only and reports no drift (`CITE` at line 30, the loop in `main` at lines 51-95) | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; AC-1, AC-2, AC-3, AC-4 | `CITE` at lines 30-32 matches only a whole backticked `path:LINE`; `main` has complexity C (11) (`radon cc`); the exit codes 0, 1, 2 at lines 53-95; `issue-creator` Step 9c uses the default mode (`skills/issue-creator/workflow.md:322`) (checked in Step 3) | `tests/tools/test_check_plan_citations.py` | Verified |
| `tests/tools/test_check_plan_citations.py` | Modify: add the drift tests and a default-mode regression test | The module covers only the default mode (fixture `root` at line 19, helper `_plan` at line 28) | `REQ-007`; AC-5 | Existing tests at lines 35-60 pin the default output and exit codes and stay unchanged (checked in Step 3) | itself | Verified |
| `templates/plan.md` | Modify: add the line-number policy sentence to the Repository Evidence guidance | The template names the `Repository Evidence` cell only to say which files to name (lines 279-282) and says nothing about line numbers | `REQ-005`; AC-6 | Lines 279-282 of the template; headroom 5883 B under the 20480 B limit (checked in Step 3) | `tools/check_skill_size.py` | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify: in Step 3a, replace the sentence about `check_plan_citations.py` with one that names the `--drift` report, without adding bytes | Step 3a (line 190) says the tool "prints each cited line (without it, read the lines)" | `REQ-006`; AC-7 | Line 190; headroom 0 B at 33891 B (`check_skill_size.py --headroom`) (checked in Step 3) | `tools/check_skill_size.py` | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: set the `workflow.md` row of `skills/plan-to-implementation-procedure` to the size after the edit | A change that moves a baselined file's size must move its row in the same change; a shrink must tighten it | `REQ-006`; AC-7 | Row at line 31 reads `33891` before this Plan (checked in Step 3) | `tools/check_skill_size.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: describe `--drift`, the statuses, and the exit status in the tool's index row and detail row | The rows at lines 177 and 406 describe the printed lines and the three findings only | `REQ-007`; AC-8 | Lines 177 and 406 (checked in Step 3); `tools/check_tool_descriptions_sync.py` guards the rows | `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/verify_plan_symbol_counts.py` | The sibling verifier named by the Issue; it reads no citation and is not modified | `REQ-001` |
| `skills/issue-creator/workflow.md` | Step 9c (line 322) runs the default mode on an Issue and expects exit 0 when it has no finding; the default mode must not change | `REQ-001`, `REQ-004` |
| `plans/done/20261216-202422_flowrev001_merge-artifact-ops-module.md` | A real Plan whose `Repository Evidence` cells show the cell shapes the report must handle | `REQ-001`, `REQ-002` |
| `plans/done/20261216-201104_flowrev009_drop-dead-workflow-fields.md` | One of the Plans with known shifted citations used for acceptance | `REQ-001`, AC-1 |
| `plans/done/20261216-211934_flowrev020_move-port-below-commands.md` | The Plan with the import line ten lines off, used for acceptance | `REQ-001`, AC-1 |

## Acceptance Criteria
- AC-1 (`REQ-001`): On the five flowrev Plans named in the Issue (`flowrev009`, `flowrev005`, `flowrev002`, `flowrev018`, `flowrev020`), run against the checkout the procedures were generated against, the report lists drifted citations; each known drift of the Issue's Background is either reported as `near`, `far`, or `absent` or explained in the implementation report as a citation with no symbol (`unchecked`). Run against the tree of each Plan's recorded `Evidence revision`, no citation that has a symbol is reported `far` or `absent` unless the report names why.
- AC-2 (`REQ-002`): A citation with no identifiable symbol is printed `unchecked` and does not change the exit status.
- AC-3 (`REQ-003`): A fixture with one `near` citation exits 1, a fixture with only `at` and `unchecked` citations exits 0, a missing file still exits 1, and a bad `--root` or unreadable Plan exits 2.
- AC-4 (`REQ-001`, `REQ-004`): The default mode output and exit status are byte-identical to the current tool for the existing fixtures, and a run changes no file.
- AC-5 (`REQ-007`): The listed tests exist, pass, and the `near`, `far`, and `absent` tests fail when the classification is removed.
- AC-6 (`REQ-005`): `templates/plan.md` carries the policy sentence under the Repository Evidence guidance and `uv run python tools/check_skill_size.py` reports no violation.
- AC-7 (`REQ-006`): Step 3a names the `--drift` report; `wc -c` of the workflow file is not larger than 33891 B and the baseline row equals the new size.
- AC-8 (`REQ-007`): Both rows of `tools/TOOL_DESCRIPTIONS.md` describe the mode and `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`: a source with `def target()` at line 10 and a citation of line 10 of a fixture file with `` `target` `` in the cell is `at`; a citation of line 12 is `near -2` (and `:8` is `near +2`); the citation `:80` for a symbol at line 10 is `far`; a symbol missing from the file is `absent`.
- `REQ-001`: the context is the cell: two cells of one row that cite different files with different symbols do not borrow each other's symbols; a line outside a table uses its own line.
- `REQ-001`: a cell with two citations to one file and two symbols reports each citation by its best-matching symbol; a repeated citation is reported once.
- `REQ-002`: a cell without a backticked identifier gives `unchecked` and exit 0; the words `None`, `True`, `False`, `self`, and `N/A` are not symbols.
- `REQ-003`: exit 1 when any citation is `near`, `far`, or `absent` and when a file is missing; exit 0 with only `at` and `unchecked`; exit 2 for an unreadable Plan.
- `REQ-004`: the default mode prints the cited lines exactly as before (the existing tests are unchanged and pass); no file is written in either mode.
- `REQ-007`: `--near 5` turns a symbol 8 lines away from `near` into `far`.

## Documentation Impact
- `N/A: no docs/*.md describes the procedure workflow tools`; the documentation changes are the template sentence, the Step 3a sentence, and the two `tools/TOOL_DESCRIPTIONS.md` rows (`REQ-005`, `REQ-006`, `REQ-007`), as the Issue's Documentation Impact states.

## Assumptions
- The Issue's first Unresolved Question is answered by the source: `tools/check_plan_citations.py` has no drift mode (its only findings are a missing file and an out-of-range line). The second is answered by the sample of Background: a symbol sits in the same table cell or the same line as the `path:LINE` citation, so that is the context the report uses; a citation with no symbol there is `unchecked`.
- `drifted` of the Issue is the union of `near`, `far`, and `absent`; the Issue's "at the cited line" is `at`. `far` is added because a symbol present in the file but beyond the window is neither near nor absent and needs a distinct word for the author.
- When a context holds several symbols or the cell cites several locations, a citation takes the best result among its symbols (`at` over `near` over `far` over `absent`). This favors no false drift at the price of hiding a drift of one symbol behind another that matches; the report prints the symbol it used so the author can see which one decided it.
- The default window of 25 lines covers the largest observed shift (ten lines) with margin and is an option, not a constant of the rule.
- The default mode stays as it is because `issue-creator` Step 9c runs it on every filed Issue; `--drift` is opt-in.
- Overlap judgment (Step 8b): the step-mapping proposal Plan (wfimp005) and the single finish command Plan (wfimp006) edit Step 4 of the same workflow file and the same baseline row and `tools/TOOL_DESCRIPTIONS.md` in other rows; this Plan edits Step 3a, the two `check_plan_citations.py` rows, and `templates/plan.md`, so the designs are compatible. Each Plan sets the baseline row to the size it actually produces, and the implementer reads the live size, so the order of landing does not matter.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which checkout the five Plans' procedures were generated against, so that AC-1 can run the report against it | The Plans record only their own `Evidence revision` (`db23b905449831377cebaae5b075e1ec3c0f16d2` for three of them); the generation-time HEAD is in the commit that added the Plans' procedures | Find the commit with `git log --diff-filter=A -- implementations/20261217-*`, extract its tree with `git archive` into a scratch directory, and pass it as `--root`; report the commit used | False |
| UNK-02 | Whether the symbol rule yields too many `unchecked` or false `absent` results on real cells | Measured only by reading a sample | Run the report over the five Plans and report the counts per status; adjust the symbol rule if more than a few results are wrong | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_plan_citations.py` | Modify | Low: callers are `plan-to-implementation-procedure` Step 3a and `issue-creator` Step 9c by command line; the default mode is unchanged | 3 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_plan_citations.py` | Modify | Low: one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `templates/plan.md` | Modify | Medium: every Plan is generated from it; one sentence is added to a guidance section | 12 | High (100% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: loaded by every procedure run; one sentence is reworded and the file has no size headroom | 19 | High (98% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low: one row | 14 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: two table rows | 140 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B: six target rows. No public runtime interface; the new option is part of the CLI of a planning tool.
- Chosen approach: new functions in the same module: `_context(text, start, end)` (the cell or line around a citation), `_symbols(context)` (identifier tokens that are not paths or citations), `_classify(lines, start, end, symbols, near)` (returns status, symbol, offset), and `_drift_report(...)`. `main` has complexity C (11) today; to avoid raising it the existing citation loop moves unchanged into `_print_citations`, and `main` only reads the Plan and dispatches on `--drift`. No behavior of the default mode changes, and the existing tests pin it.
- Alternatives not chosen: (a) changing the default output to include status: it would change the exit status and the output that `issue-creator` Step 9c reads; (b) a separate tool: the citation extraction, `--root`, and findings are the same and would be duplicated; (c) comparing only the first symbol: a cell holds several and the first is often unrelated to this citation.
- Compatibility: the default invocation is unchanged; `--drift` and `--near` are new options.
- Predictable fallout check (checked in Step 3): module size: the tool is 3100 B of the 32768 B gate, so no split row; skill size: `templates/plan.md` has 5883 B headroom and gains one sentence (no baseline row), `workflow.md` has 0 B headroom so Step 3a is reworded within its size and the baseline row is target row 5; pinned counts: `rg "check_plan_citations" tests/` finds only its own test module; tool inventory: no tool is added, the two existing rows are target row 6; generated blocks: none.
- Consumer scan: not applicable, no symbol is renamed or removed; `CITE` and `build_parser` keep their names and the only importer is the test module.
- Validation baseline (checked in Step 5): `radon cc tools/check_plan_citations.py -s` reports `main` C (11) and `build_parser` A (1); `vulture --min-confidence 80` reports nothing (exit 0); `bandit` reports no issue. diff-cover reads `scripts/` only and no `scripts/` file changes, so its baseline is `N/A: no scripts/ change`.

## Implementation steps
1. **Phase 1: The drift mode**
   - [ ] In `tools/check_plan_citations.py`, move the existing citation loop into a function without changing it, add the `--drift` and `--near` options, the context and symbol rules, the classification, and the report, and update the module docstring (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; `tools/check_plan_citations.py`)
2. **Phase 2: Tests**
   - [ ] In `tests/tools/test_check_plan_citations.py`, add the tests listed above and confirm the classification tests fail when the classification is removed (`REQ-007`; `tests/tools/test_check_plan_citations.py`)
3. **Phase 3: Documentation**
   - [ ] Add the line-number policy sentence under the Repository Evidence guidance (`REQ-005`; `templates/plan.md`)
   - [ ] In Step 3a, name the `--drift` report in place of the sentence that only says the tool prints each cited line, within the current size (`REQ-006`; `skills/plan-to-implementation-procedure/workflow.md`)
   - [ ] Set the `workflow.md` row of the baseline to the new size (`REQ-006`; `tools/check_skill_size_baseline.txt`)
   - [ ] Update the tool's index row and detail row (`REQ-007`; `tools/TOOL_DESCRIPTIONS.md`)
4. **Phase 4: Verification**
   - [ ] Run the validation plan commands, including the report over the five flowrev Plans. No deploy step: no `scripts/` or `config/` file changes, and `tools/` is not rsynced to a service (`REQ-001`, `REQ-007`; `tools/check_plan_citations.py`, `tests/tools/test_check_plan_citations.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_check_plan_citations.py` | Unit | `uv run pytest tests/tools/test_check_plan_citations.py -v` | New and existing tests pass without edits to the existing assertions |
| `tools/check_plan_citations.py` | Static | `uv run ruff format` and `uv run ruff check` on both files, `uv run mypy tools/check_plan_citations.py`, `uv run bandit tools/check_plan_citations.py`, `uv run radon cc tools/check_plan_citations.py -s`, `uv run vulture tools/check_plan_citations.py --min-confidence 80` | No findings; no function above the baseline C (11), and `main` lower than before |
| `tools/check_plan_citations.py` | Smoke on archived Plans | `uv run python tools/check_plan_citations.py --drift plans/done/20261216-2*flowrev{009,005,002,018,020}*.md` against the current checkout, then with `--root` set to a tree extracted with `git archive` at the generation commit and at each Plan's evidence revision | Drifted citations are listed with offsets; the counts per status are reported; the known drifts of the Issue are accounted for |
| `templates/plan.md`, `skills/plan-to-implementation-procedure/workflow.md`, `tools/check_skill_size_baseline.txt`, `tools/TOOL_DESCRIPTIONS.md` | Consistency | `wc -c skills/plan-to-implementation-procedure/workflow.md`, `uv run python tools/check_skill_size.py`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/check_skills_references.py`, `uv run python tools/run_validation_gates.py` | Workflow size not above 33891 B and equal to the baseline row; exit 0 |

## Risks
- **Risk**: The symbol rule attributes the wrong symbol to a citation and reports a false drift or hides a real one → **Mitigation**: the report prints the symbol used, takes the best result so a false drift is the rarer error, and the implementation measures the five Plans and reports the counts (UNK-02); the tool never writes or blocks.
- **Risk**: `workflow.md` has 0 B of headroom, so a longer Step 3a sentence fails the size gate → **Mitigation**: the sentence replaces words and the baseline row is its own target row, tightened if the file shrinks.
- **Risk**: Moving the citation loop out of `main` changes the default mode → **Mitigation**: the loop is moved without edits and the existing tests plus a new byte-for-byte regression test pin its output and exit status.
- **Risk**: A repeated-citation or multi-citation cell hides one drift behind another symbol that matches → **Mitigation**: documented in Assumptions; the report line names the symbol so the author sees which one decided.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the drift mode to `tools/check_plan_citations.py` | Completed | — | 20261218-124513 |  |
| 2 | Add the tests to `tests/tools/test_check_plan_citations.py` | Completed | — | 20261218-124513 |  |
| 3 | Update `templates/plan.md`, Step 3a of `skills/plan-to-implementation-procedure/workflow.md`, `tools/check_skill_size_baseline.txt`, and `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261218-124513 |  |
| 4 | Verify all six files | Completed | — | 20261218-124513 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-120858_01_tools_check_plan_citations.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261218-120858_03_templates_plan.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-120858_04_skills_plan-to-implementation-procedure_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-120858_05_tools_check_skill_size_baseline.txt.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-120858_06_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195118_wfimp007_plan-evidence-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-115044
- **Evidence revision**: 08344ee7dd787da150656b417d763ba094c49f5a
- **Related target files**: `tools/check_plan_citations.py`, `tests/tools/test_check_plan_citations.py`, `templates/plan.md`, `skills/plan-to-implementation-procedure/workflow.md`, `tools/check_skill_size_baseline.txt`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Implementation Intent, Required Changes, Acceptance Criteria; `tools/check_plan_citations.py:30-95` | `tools/check_plan_citations.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_check_plan_citations.py` | Confirmed by repository evidence |
| REQ-002 | Issue: Constraints (not checkable, not drifted) | `tools/check_plan_citations.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_check_plan_citations.py` | Explicit in issue |
| REQ-003 | Issue: Required Changes (exit code tells whether any citation drifted); `tools/check_plan_citations.py:53-95` | `tools/check_plan_citations.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_check_plan_citations.py` | Derived from confirmed evidence |
| REQ-004 | Issue: Constraints (read-only); `skills/issue-creator/workflow.md:322` relies on the default mode | `tools/check_plan_citations.py` | 1, 4 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_check_plan_citations.py` | Confirmed by repository evidence |
| REQ-007 | Issue: Testing Expectations, Documentation Impact; `tools/TOOL_DESCRIPTIONS.md:177,406` | `tests/tools/test_check_plan_citations.py` | 2, 4 | AC-5 | `tests/tools/test_check_plan_citations.py` | Confirmed by repository evidence |
| REQ-005 | Issue: Required Changes (template sentence); `templates/plan.md:279-282` | `templates/plan.md` | 3 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue: Required Changes (mention in Step 3a); `skills/plan-to-implementation-procedure/workflow.md:190` | `skills/plan-to-implementation-procedure/workflow.md` | 3 | AC-7 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue: Required Changes (mention in Step 3a); `skills/plan-to-implementation-procedure/workflow.md:190` | `tools/check_skill_size_baseline.txt` | 3 | AC-7 | N/A | Confirmed by repository evidence |
| REQ-007 | Issue: Testing Expectations, Documentation Impact; `tools/TOOL_DESCRIPTIONS.md:177,406` | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-8 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-120858 -->
