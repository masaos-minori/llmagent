## Goal
- Put the rules for the names a procedure document creates or cites into one checklist of `templates/implementation-procedure.md`, link it from Step 3c of `skills/plan-to-implementation-procedure/workflow.md`, and make `tools/detect_stale_references.py` print one fix hint per kind of finding, so a generator author learns each rule before a check fails and not one finding at a time.

## Priority
Medium

## Scope
- **In-Scope**: one checklist subsection in the template (names created, names cited from other Plans, line citations, placeholders) that replaces the two scattered `(new)` restatements while keeping their normative sentences; one reference sentence in Step 3c (the checklist and `tools/mark_procedure_new_symbols.py`); a hint line per finding kind in the detector's summary of a stale result; tests for the hint text; the two size-ceiling rows that the added bytes require; the detector's rows and section in `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: any change to what the detector detects, to its exit codes, to `StaleResult.mismatches` and `to_dict`, or to the text of a mismatch detail; auto-marking names as new (the marker tool stays operator-driven); documents that were already generated; the restatement audit of the workflow files (a separate Issue).
- **Dependencies**: The related Issue `issues/20261218-102245_stale002_import-coverage-wording.md` (wording of the import rule in the docstring, the template, and the tool description) is independent: this Plan's checklist already states the real rule, and the Issue aligns the other three places. The sibling Issue wfimp013 (workflow restatement audit, Low) also edits `skills/plan-to-implementation-procedure/workflow.md`, and the siblings wfimp002 and wfimp004 also edit `tools/TOOL_DESCRIPTIONS.md`. All are related, none is a prerequisite: wfimp013 needs an owner decision per item and removes text, the others touch different rows. No ordering bullet is recorded.

## Background
- During the flowrev batch (2026-12-17, 102 procedure documents for 20 plans) the same mistakes repeated: new symbols or a new target file not marked `(new)`, names that belong to another Plan's not yet executed procedures written in backticks, a line citation beyond the file's length read as an out-of-bounds finding, and a placeholder written like an import statement or like an identifier read as a missing import or symbol. The `(new)` rules appear in several places of `templates/implementation-procedure.md` (the Companion test files bullet, "Target file that this document creates", "Marking what the procedure creates"). `tools/mark_procedure_new_symbols.py` is named by `skills/plan-to-implementation-procedure/workflow-edge.md` and `skills/code-implementation/workflow.md`, not by the Step 3c text that generates documents. The detector's messages carry no fix hint for any of its eight kinds of finding.

## Problem
- The generator author learns each rule by failing a check, one finding at a time, after the documents are already written.

## Reason for Change
- Each failure costs a regenerate or edit cycle; the batch had at least five.

## Implementation Intent
- Write the rules once in the template and link them from Step 3c. Give the detector's summary one hint line per distinct finding kind that names the fix (the marker tool for symbols, `(new)` after the Target file path for a missing source file, plain words for another Plan's names). The hint lines are rendering only: the mismatch records, the exit codes, and every mismatch detail stay as they are.

## Requirements
- `REQ-001`: `templates/implementation-procedure.md` has one checklist subsection for created and cited names that covers the names the document creates (symbol, import statement, target file, companion file), the names that only another Plan's unexecuted procedures create, line citations, and placeholders; the two scattered `(new)` bullets it replaces are removed and their normative sentences are kept in it.
- `REQ-002`: Step 3c of `skills/plan-to-implementation-procedure/workflow.md` names the checklist and `tools/mark_procedure_new_symbols.py`.
- `REQ-003`: A stale result's summary prints one hint line per distinct finding kind, in first-seen order, after the mismatch lines, for each of the detector's kinds (`file_not_found`, `source_missing`, `new_target_dir_missing`, `new_target_exists`, `line_out_of_bounds`, `symbol_missing`, `import_missing`, `before_block_missing`); exit codes, `mismatches`, `to_dict`, `from_dict`, the mismatch details, and the summary of a clean result are unchanged.
- `REQ-004`: Unit tests assert the hint text of at least the missing-symbol, missing-import, and missing-source cases, a hint for every kind, no hint for a clean result, one hint per kind for repeated findings, and the unchanged mismatch records.
- `REQ-005`: The size ceilings that the added bytes exceed are re-recorded to the accepted size: the detector's row in `tools/check_module_size_tools_baseline.txt` and the workflow's row in `tools/check_skill_size_baseline.txt`.
- `REQ-006`: The detector's row and its "Stale detector rules" section in `tools/TOOL_DESCRIPTIONS.md` describe the hint lines.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/detect_stale_references.py` | Modify: add the hint table and print one hint line per distinct finding kind in `StaleResult.summary`; update the module docstring | `summary` (line 401) lists the mismatch lines only and none of the eight emitters carries a hint (lines 518, 556, 654, 824, 830, 881, 888, 967, 989, 1039) | `REQ-003`; AC-3, AC-4, AC-5 | `StaleResult.summary` at lines 401-418; the emitters at the lines listed; consumers of the text: `tools/finalize_procedures.py:65` and `:114-125` (name regex and the `- ` line filter) and `tools/mark_procedure_new_symbols.py:50-52` (name regex), neither reads a line that starts with `hint`; no `.summary` reader outside the detector (checked in Step 3) | `tests/tools/test_detect_stale_references.py` | Verified |
| `tests/tools/test_detect_stale_references.py` | Modify: add the hint tests | The module pins the clean summary (line 1543) and the mismatch records (line 1562) but has no test of a hint; `test_summary_stale_shows_mismatches` (line 107) checks substrings only | `REQ-004`; AC-4, AC-5 | Tests at lines 103-111, 1543-1584 (`test_stale_document_mismatches_are_unchanged` at line 1562) and the fixtures built with `tmp_path` (checked in Step 3) | itself | Verified |
| `tools/check_module_size_tools_baseline.txt` | Modify: re-record the detector's ceiling to the accepted size | The detector is 40812 B and its row records exactly 40812 B (line 6); the checker fails a baselined file that grows past its row | `REQ-005`; AC-6 | Row at line 6; `tools/check_module_size.py` docstring (a baselined file that grows past its size fails as a regression); commit `ce010ca13` is the precedent of a corrected row for this file (checked in Step 3) | `tools/check_module_size.py` | Verified |
| `templates/implementation-procedure.md` | Modify: add the checklist subsection and remove the two bullets it replaces | The `(new)` rule is written in the bullets at lines 132-136 and 160-169 and again in the Companion test files bullet (lines 116-130); no single place lists created names, cited names, line citations, and placeholders | `REQ-001`; AC-1 | Bullets at the lines listed; the section `## Notes on filling sections` at line 82 is outside the fenced skeleton, which is the only part read by `tools/generate_workitem.py:136` and the structure checker; the heading is pinned by `tests/tools/test_check_metadata_field_policy.py:122`; `rg` found no document that cites either removed bullet by name (checked in Step 3) | `tools/check_skills_references.py` | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify: add the reference to the checklist and the marker tool in Step 3c | The Step 3c bullets (lines 303-314) tell the author to run the detector after writing and send mismatches to `workflow-edge.md`; nothing points to the rules before writing, and the marker tool is named only in `workflow-edge.md:58` | `REQ-002`; AC-2 | Step 3c bullets at lines 303-314; `skills/plan-to-implementation-procedure/workflow-edge.md:55-69` (the classification text that names the tool); the file is 33715 B against a 33732 B ceiling (checked in Step 3) | `tools/check_skills_references.py` | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: re-record the workflow's ceiling to the accepted size | The added sentence is about 120 B and the headroom is 17 B; `tools/check_skill_size.py` fails a baselined file that grows past its row | `REQ-005`; AC-6 | Row at line 28 (`skills/plan-to-implementation-procedure/workflow.md` 33732); `uv run python tools/check_skill_size.py --headroom` reports 33715 B and 17 B of headroom (checked in Step 3) | `tools/check_skill_size.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: describe the hint lines in the detector's row and in the "Stale detector rules" section | Row at line 225 says the CLI "reports the result by exit code"; the section at lines 436-452 lists the other printed lines (`Sibling resolution`, `resolved from sibling`, `warning:`) and not the hints | `REQ-006`; AC-7 | The row at line 225 and the section at lines 436-452 (checked in Step 3); `tools/check_tool_descriptions_sync.py` guards `tools/`↔`TOOL_DESCRIPTIONS.md` drift (`AGENTS.md` Global Rule 9) | `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/finalize_procedures.py` | Parses the detector's output (`parse_missing_symbols`, lines 114-125) and prints it in failing rows; a hint line must not change what it parses | `REQ-003` |
| `tools/mark_procedure_new_symbols.py` | The marker tool the symbol hint names; its name regex reads the detector's mismatch lines; it handles backticked symbol names only, not import statements or target paths | `REQ-002`, `REQ-003` |
| `skills/plan-to-implementation-procedure/workflow-edge.md` | Lines 55-69 hold the stale mismatch classification that the checklist and hints must agree with | `REQ-001`, `REQ-002` |
| `tests/tools/test_finalize_procedures.py` | `test_parse_pattern_matches_the_real_detector_summary` renders a real `StaleResult.summary` and must still pass | `REQ-003` |
| `tools/check_module_size.py` | Baseline semantics for the module-size row | `REQ-005` |
| `tools/check_skill_size.py` | Baseline semantics and the `--headroom` report for the skill-size row | `REQ-005` |

## Acceptance Criteria
- AC-1 (`REQ-001`): The template has exactly one checklist subsection for created and cited names with the four groups; the bullets "Target file that this document creates" and "Marking what the procedure creates" are gone, every sentence of theirs that states a rule is present in the checklist, and `uv run python tools/check_skills_references.py` passes.
- AC-2 (`REQ-002`): Step 3c names the checklist and `tools/mark_procedure_new_symbols.py`, and the skill size check passes.
- AC-3 (`REQ-003`): Each of the eight finding kinds printed by the detector is followed by a hint line of its kind in the summary, one per distinct kind, and the kind's hint names the fix.
- AC-4 (`REQ-003`, `REQ-004`): For every existing fixture in `tests/tools/test_detect_stale_references.py` the exit code, `mismatches`, details, and the clean summary are unchanged; the existing tests pass without edits to their assertions.
- AC-5 (`REQ-004`): The new tests assert the exact hint text of the symbol, import, and source cases, and fail when the hints are removed.
- AC-6 (`REQ-005`): `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` and `uv run python tools/check_skill_size.py` report no violation, and each re-recorded ceiling equals the measured accepted size.
- AC-7 (`REQ-006`): The detector's row and section in `tools/TOOL_DESCRIPTIONS.md` describe the hint lines and `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-003`, `REQ-004`: a procedure whose target file is missing, one citing a missing symbol, and one with an import statement at the end of the text each print the expected hint line (exact text) after the mismatch line.
- `REQ-003`, `REQ-004`: one fixture per remaining kind (`file_not_found`, `new_target_dir_missing`, `new_target_exists`, `line_out_of_bounds`, `before_block_missing`) asserts the hint of its kind.
- `REQ-003`: a document with three `symbol_missing` findings prints one `symbol_missing` hint; a clean document's summary equals the existing pinned text; `StaleResult.mismatches` and `to_dict()` of a stale result equal the values asserted before the change.
- `REQ-003`: `tests/tools/test_finalize_procedures.py` and `tests/tools/test_mark_procedure_new_symbols.py` pass unchanged, which proves the two parsers ignore the hint lines.

## Documentation Impact
- `N/A: no docs/*.md describes the detector`; `rg` over `docs/` found no mention of `detect_stale_references`. The documentation change is the `tools/TOOL_DESCRIPTIONS.md` row and section (`REQ-006`), and the template and workflow text that are themselves the subject of `REQ-001` and `REQ-002`.

## Assumptions
- The hint lines go into `StaleResult.summary` only. `mismatches`, `to_dict`, and the details stay as recorded, because `tests/tools/test_detect_stale_references.py:1562` pins the records and `_resolve_from_siblings` reads the details (`_MISSING_NAME_RE`, line 89).
- A hint is printed once per distinct kind, not once per finding, so a document with many missing symbols does not repeat the same sentence.
- Re-recording the two ceilings is the repository's own rule for a baselined file whose size grows (`templates/plan.md` names the baseline file as its own row, and `tools/check_module_size.py` and `tools/check_skill_size.py` fail a regression); the alternative of a new module for the hint table would add a file that the Issue does not list and would still grow the detector by the import and print code.
- Overlap judged compatible (Step 8b): the finalize-hook-parity Plan (wfimp002) also targets `tools/TOOL_DESCRIPTIONS.md`; it edits the two finalize rows (lines 158 and 382), this Plan edits the detector's row (line 225) and its "Stale detector rules" section (lines 436-452), so no row is shared and neither design contradicts the other.
- The workflow's reference is one short sentence; the whole text is kept to the minimum that names the checklist and the marker tool.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | `_IMPORT_RE` (line 78) has no `re.MULTILINE`, so its `$` matches only at the end of the text or before ` # comment`; a line-leading import statement followed by other text is not checked, while the module docstring and the template say only "at the start of a line" | Whether the narrow coverage is intended: it is (verified in Step 3a): `test_line_leading_import_followed_by_text_stays_unreported` pins it and says that widening would abort procedures that add imports; the wording is what disagrees | The checklist states the real rule (an import statement is checked when it ends the text, is followed by a `#` comment, or precedes a heading; one followed by other text is not checked), and the wording of the other three places is the separate Issue `issues/20261218-102245_stale002_import-coverage-wording.md`, outside this Plan | False |
| UNK-02 | Whether the owner accepts re-recording the detector's module-size ceiling (already above the 32768 B limit) and the workflow's skill-size ceiling upward | Owner decision; the ceilings are described as "a ceiling, not a license" | The Plan carries the two rows so the decision is visible at Plan review; the sibling Issue `issues/20261217-195124_wfimp013_workflow-restatement-audit.md` can reclaim workflow bytes later | False |
| UNK-03 | How the audit of the sibling Issue `issues/20261217-195124_wfimp013_workflow-restatement-audit.md` will change Step 3c, which this Plan also edits | That Issue has no Plan yet | Coordinate when either Plan is implemented; the later one rebases on the earlier | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/detect_stale_references.py` | Modify | Medium: used in process by `tools/_inprocess_checks.py`, as a gate by `tools/_validation_gate_defs.py`, and through its output by `tools/finalize_procedures.py` and `tools/mark_procedure_new_symbols.py`; only `summary` changes | 3 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_detect_stale_references.py` | Modify | Low: one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tools/check_module_size_tools_baseline.txt` | Modify | Low: one number of one row | 25 | High (100% single author) | not applicable (not rsynced) |
| `templates/implementation-procedure.md` | Modify | Medium: read by every procedure-generation run; only the Notes section outside the fenced skeleton changes | 8 | High (100% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: loaded by every procedure-generation run; one sentence changes | 19 | High (98% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low: one number of one row | 13 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: one row and one section | 143 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B: 7 target rows (more than 3). No public or runtime interface changes and no schema change. The detector's CLI output gains lines after the mismatch list of a stale result; its exit code, its mismatch records, and its clean output do not change.
- Chosen approach for the detector: a module-level table `_FIX_HINTS` mapping each of the eight kinds to one line, and `summary` appends, after the mismatch lines, `  hint ({kind}): {text}` for each distinct kind in first-seen order. A kind that is not in the table prints no hint, so a future kind is not an error. The hint texts to write (the wording may be tightened, the content is fixed): `file_not_found`: pass the path of an existing procedure document; `source_missing`: if this document creates the file, write `(new)` right after its path in `### Target file` (after a companion's path for a companion), otherwise correct the path; `new_target_dir_missing`: `(new)` needs an existing directory, create it first or correct the path; `new_target_exists`: the file already exists, remove `(new)` or correct the path; `line_out_of_bounds`: cite a line that exists in the file now (a backticked path earlier in the same paragraph or list item scopes the citation), or drop the number, because a file this document creates has no lines; `symbol_missing`: mark a name this document creates with `uv run python tools/mark_procedure_new_symbols.py mark <document> --symbols <names>`, and write a name that only another Plan's procedure creates, or a placeholder, in plain words without backticks; `import_missing`: write `(new)` after an import statement this document creates, and do not write a placeholder as a statement that starts a line (the marker tool does not mark imports); `before_block_missing`: copy the `# Before:` block from the current source exactly, or drop it when the code does not exist yet.
- Findings verified in Step 3 that fix the checklist wording: a backticked identifier placeholder with an underscore (a probe used `target_file_name`) is reported as `symbol_missing`, while `<name>` and `{seq}` are not; a bare `line 50` in prose is checked against the target file or the nearest backticked `.py`/`.md` path of the same paragraph or list item (`_find_scoped_path`, line 229); a name marked `(new)` by an earlier `seq` procedure of the same Plan is resolved by the detector, and a name that only another Plan creates is not (`_find_siblings` keeps only documents with the same `Source plan`, line 694); the marker tool marks backticked symbol names only, so imports and target paths are marked by hand.
- Checklist placement: a `###` subsection under `## Notes on filling sections`, outside the fenced skeleton. `tools/generate_workitem.py` reads only the fenced block, the structure checker reads the `## ` headings of that block, and the metadata policy drops sections whose name starts with `Notes on filling`; so the subsection changes no generated document. The checklist keeps the normative sentences of the two bullets it replaces: the `(new)` marker follows the backticked name or the Target file path, the detector skips the existence check of a marked file, requires its directory, reports a file that already exists, and skips line citations that resolve to it, and only an earlier-`seq` sibling's `(new)` resolves a name.
- Alternatives not chosen: (a) appending the hint to each mismatch `detail`: it changes the records that `tests/tools/test_detect_stale_references.py:1562` pins, the sibling resolution reads, and the parsers match with a regex; (b) one hint per finding: it repeats the same sentence for each missing symbol; (c) a new module for the hint table: it adds a file outside the Issue's list and the detector still grows; (d) offsetting the added bytes by removing text from the detector or the workflow: it edits unrelated text, which `AGENTS.md` Global Rule 5 forbids.
- Predictable fallout check (checked in Step 3): module size gate: the detector is at its ceiling (40812 B, row at line 6), so any added byte fails `check_module_size_tools` until the row is re-recorded (target row 3); skill size ceilings: the workflow has 17 B of headroom against about 120 B of added text (target row 6), and the template (9331 B) is far under the 20480 B limit and stays near its size because the checklist replaces two bullets; no pinned count or inventory changes; no tool is added or removed. Consumer scan: not applicable, no symbol is renamed or removed.
- Validation baseline (checked in Step 5): `radon cc` on the detector: `_resolve_from_siblings` D (26), `_check_symbol_refs` C (18), `_check_before_blocks` C (14), `_configuration_keys` C (11), `StaleResult.from_procedure` C (11), `StaleResult.summary` B (6); `vulture --min-confidence 80` reports nothing (exit 0); `bandit` reports 0 issues. diff-cover reads `scripts/` only and no `scripts/` file changes, so the diff-cover baseline is `N/A: no scripts/ change`; the 90% threshold of `rules/toolchain.md` section 7 is not measurable for this Plan. `summary` must stay at B or below.

## Implementation steps
1. **Phase 1: Detector hints and tests**
   - [ ] In `tools/detect_stale_references.py`, add `_FIX_HINTS` and the hint lines in `StaleResult.summary`, and update the module docstring; in `tests/tools/test_detect_stale_references.py`, add the hint tests first and confirm they fail on the current code; then re-record the detector's row in `tools/check_module_size_tools_baseline.txt` to the measured size (`REQ-003`, `REQ-004`, `REQ-005`; `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py`, `tools/check_module_size_tools_baseline.txt`)
2. **Phase 2: Template checklist**
   - [ ] In `templates/implementation-procedure.md`, add the checklist subsection and remove the two bullets it replaces, keeping their normative sentences (`REQ-001`; `templates/implementation-procedure.md`)
3. **Phase 3: Step 3c reference**
   - [ ] In `skills/plan-to-implementation-procedure/workflow.md`, add the sentence that names the checklist and `tools/mark_procedure_new_symbols.py`, then re-record the workflow's row in `tools/check_skill_size_baseline.txt` to the measured size (`REQ-002`, `REQ-005`; `skills/plan-to-implementation-procedure/workflow.md`, `tools/check_skill_size_baseline.txt`)
4. **Phase 4: Documentation**
   - [ ] Update the detector's row at line 225 and its "Stale detector rules" section of `tools/TOOL_DESCRIPTIONS.md` (`REQ-006`; `tools/TOOL_DESCRIPTIONS.md`)
5. **Phase 5: Verification**
   - [ ] Run the validation plan commands, including the before/after comparison over the existing procedure documents. No deploy step: no `scripts/` or `config/` file changes, and `tools/` is not rsynced to a service (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`; `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py`, `tools/check_module_size_tools_baseline.txt`, `templates/implementation-procedure.md`, `skills/plan-to-implementation-procedure/workflow.md`, `tools/check_skill_size_baseline.txt`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_detect_stale_references.py` | Unit | `uv run pytest tests/tools/test_detect_stale_references.py tests/tools/test_finalize_procedures.py tests/tools/test_mark_procedure_new_symbols.py tests/tools/test_procedure_checks.py tests/tools/test_inprocess_checks.py -v` | New and existing tests pass without edits to existing assertions; the new tests fail when the hints are removed |
| `tools/detect_stale_references.py` | Static | `uv run ruff format tools/detect_stale_references.py tests/tools/test_detect_stale_references.py`, `uv run ruff check` on both, `uv run mypy tools/detect_stale_references.py`, `uv run bandit tools/detect_stale_references.py`, `uv run radon cc tools/detect_stale_references.py -s` | No findings; `summary` is B or better |
| `tools/detect_stale_references.py` | Behavior unchanged on live data | Copy `git show HEAD:tools/detect_stale_references.py` to a scratch directory, run the old and the new tool with `PYTHONPATH` set to the repository root over every `implementations/*.md` and a sample of `implementations/done/*.md`, and compare the exit code and the output with the `hint (` lines removed | Identical exit codes and identical output once the hint lines are removed |
| `tools/check_module_size_tools_baseline.txt`, `tools/check_skill_size_baseline.txt` | Gate | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`, `uv run python tools/check_skill_size.py`, `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow.md templates/implementation-procedure.md` | No violation; each ceiling equals the measured size |
| `templates/implementation-procedure.md`, `skills/plan-to-implementation-procedure/workflow.md`, `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_skills_references.py`, `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py` (after `git add -N` of any new file) | Exit 0 |

## Risks
- **Risk**: Another tool parses the detector's text and a hint line changes its result → **Mitigation**: the hint lines start with `hint (`, never begin with `- `, and never contain `not found in source`; the readers found in Step 3 (`finalize_procedures.parse_missing_symbols`, `mark_procedure_new_symbols`) match only the mismatch lines, and their test modules run unchanged in the validation plan.
- **Risk**: Raising the two ceilings is seen as licence to grow the files → **Mitigation**: each row is re-recorded to the measured accepted size, with the cause and the date in a comment line of `tools/check_skill_size_baseline.txt` as its existing rows have (`tools/check_module_size_tools_baseline.txt` has no comment lines, so only the number changes), and UNK-02 makes the decision visible at Plan review.
- **Risk**: The template consolidation drops a sentence that another text relies on → **Mitigation**: `rg` found no outside citation of the two bullets by name, the checklist keeps every rule sentence, and `check_skills_references.py` runs in the validation plan.
- **Risk**: A hint states a fix that the tool does not support (for example the marker tool does not mark imports) → **Mitigation**: the texts above were checked against the tool's scope in Step 3, and each kind has a test on its exact text.
- **Risk**: The siblings wfimp002, wfimp004, and wfimp013 edit the same files and can conflict textually → **Mitigation**: each edits different rows or sentences; the later one rebases on the earlier.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Detector hints, tests, and the module-size row | Completed | — | 20261218-113742 |  |
| 2 | Template checklist in `templates/implementation-procedure.md` | Completed | — | 20261218-113742 |  |
| 3 | Step 3c reference and the skill-size row | Completed | — | 20261218-113742 |  |
| 4 | Documentation in `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261218-113742 |  |
| 5 | Verification of all seven files | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-102835_01_tools_detect_stale_references.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261218-102835_03_tools_check_module_size_tools_baseline.txt.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261218-102835_04_templates_implementation-procedure.md.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261218-102835_05_skills_plan-to-implementation-procedure_workflow.md.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261218-102835_06_tools_check_skill_size_baseline.txt.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261218-102835_07_tools_TOOL_DESCRIPTIONS.md.md | 4,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195114_wfimp003_new-marker-guidance.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-101325
- **Evidence revision**: 069c409e84923abe0f5ed213e27fd163d2ffe21a
- **Related target files**: `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py`, `tools/check_module_size_tools_baseline.txt`, `templates/implementation-procedure.md`, `skills/plan-to-implementation-procedure/workflow.md`, `tools/check_skill_size_baseline.txt`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Required Changes, Implementation Intent; `templates/implementation-procedure.md` lines 116-169 | `templates/implementation-procedure.md` | 2, 5 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue: Required Changes; `skills/plan-to-implementation-procedure/workflow.md` lines 303-314 | `skills/plan-to-implementation-procedure/workflow.md` | 3, 5 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-003 | Issue: Required Changes, Constraints; `tools/detect_stale_references.py:401-418` | `tools/detect_stale_references.py` | 1, 5 | AC-3, AC-4, AC-5 | `tests/tools/test_detect_stale_references.py` | Confirmed by repository evidence |
| REQ-004 | Issue: Required Changes, Testing Expectations | `tests/tools/test_detect_stale_references.py` | 1, 5 | AC-4, AC-5 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-005 | Derived: `tools/check_module_size_tools_baseline.txt` line 6 and `tools/check_skill_size_baseline.txt` line 28 record the current sizes | `tools/check_module_size_tools_baseline.txt` | 1, 5 | AC-6 | N/A | Derived from confirmed evidence |
| REQ-005 | Derived: `tools/check_skill_size_baseline.txt` line 28 and a 17 B headroom of the workflow | `tools/check_skill_size_baseline.txt` | 3, 5 | AC-6 | N/A | Derived from confirmed evidence |
| REQ-006 | Issue: Documentation Impact; `tools/TOOL_DESCRIPTIONS.md` line 225 and lines 436-452 | `tools/TOOL_DESCRIPTIONS.md` | 4, 5 | AC-7 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-102835 -->
