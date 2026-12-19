## Goal
- State the stale detector's real import-coverage rule in the three places that still claim only "start of a line" (`tools/detect_stale_references.py` docstring and `_IMPORT_RE` comment, `tools/TOOL_DESCRIPTIONS.md` bullet), without changing what the detector detects.

## Priority
Low

## Scope
- **In-Scope**: the module docstring sentence, the comment above `_IMPORT_RE`, and the `Import references` bullet of the "Stale detector rules" section
- **Out-of-Scope**: widening the import coverage (it would abort procedures that add imports); the hint and checklist text of the sibling Plan; any other detection rule; `_IMPORT_RE`, exit codes, and every file under `tests/`; re-recording the detector's size ceiling
- **Dependencies**: Related to the `wfimp003_new-marker-guidance` Plan by id only; that Plan is archived and its 7 procedures read `Completed`, so no ordering dependency remains.
  - **Depends on**: N/A: none

## Background
The finding came from a probe run on 2026-12-18 while planning the stale-marker guidance: of seven placements of `from some.module import name` in a procedure document, only a statement at the end of the text and a statement followed by a trailing comment were reported. The cause is the closing alternative `(?:\s*$|\s+#)` of `_IMPORT_RE` (`tools/detect_stale_references.py:86`), compiled without `re.MULTILINE`. The narrowness is deliberate: `tests/tools/test_detect_stale_references.py` (`test_line_leading_import_followed_by_text_stays_unreported`, line 281) pins it. Step 2 re-ran the probe over ten placements and confirmed the rule, and narrowed two of the Issue's statements: a statement followed by blank lines and then ordinary text is not reported (only a following `#` line or the end of the text is), and the coverage is not limited to the same line. Step 2 also found that one of the four wording places the Issue lists is already corrected: `templates/implementation-procedure.md:179-183` states the full rule, because the sibling Plan's procedures were implemented (`implementations/done/20261218-102835_01..07`, all `Completed`). The remaining places are the docstring (lines 14-16), the comment above `_IMPORT_RE` (lines 77-81), and the tool-description bullet (`tools/TOOL_DESCRIPTIONS.md:448`).

## Problem
A procedure author who reads "only an import statement at the start of a line is checked" expects every line-leading import to be checked and cannot predict when the detector reports one. The documented rule and the pinned behavior disagree in three places.

## Reason for Change
The sibling Plan's checklist and its `import_missing` fix hint repeat the documented rule, so the wording should be corrected at its source. Nothing is time-sensitive: no check gives a wrong verdict.

## Implementation Intent
State the actual rule once, in the module docstring, and make the other two places agree with or point to it. Keep the wording short and identical in meaning across the three places. Do not change what the detector detects: the narrow coverage stays and stays pinned by the existing test.

## Requirements
- `REQ-001`: The module docstring of `tools/detect_stale_references.py` states the actual rule: a line-leading import statement is checked only when the text ends after it (blank lines allowed), a `#` comment follows, or the next line starts a `#` heading.
- `REQ-002`: The comment above `_IMPORT_RE` agrees with the docstring: it keeps the example and the capture-group notes and points to the docstring for the rule instead of restating a shorter version of it.
- `REQ-003`: The `Import references` bullet of the "Stale detector rules" section of `tools/TOOL_DESCRIPTIONS.md` states the same rule and keeps the mention-in-prose exclusion.
- `REQ-004`: Detection behavior is unchanged: `_IMPORT_RE`, every other line of code in the detector, the exit codes, and every file under `tests/` stay byte-identical.
- `REQ-005`: `tools/detect_stale_references.py` does not exceed its recorded 43077 B ceiling: the docstring growth is paid for inside the same file, and `tools/check_module_size_tools_baseline.txt` is not modified.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/detect_stale_references.py` | Modify: the module docstring import-coverage sentence and the comment above `_IMPORT_RE` | Both state only "at the start of a line", which disagrees with the regex and with the pinned test | `REQ-001`, `REQ-002`, `REQ-004`, `REQ-005`; AC-1, AC-2, AC-3, AC-6 | docstring lines 14-16 read "An import is recognized only as a statement at the start of a line (after an optional list marker and backtick)"; the comment at lines 77-81 says the same; `_IMPORT_RE` (lines 82-87) closes with `(?:\s*$|\s+#)` (line 86) and is compiled without `re.MULTILINE`; a probe over ten placements matched only end-of-text, a trailing `#` comment, blank lines then a heading, and trailing whitespace at the end, and did not match the next list item, the next paragraph, a closing code fence, or a mid-sentence mention; `wc -c` reports 43077 B, equal to `tools/check_module_size_tools_baseline.txt` line 6 (0 B headroom) (checked in Step 2) | `tests/tools/test_detect_stale_references.py` (`test_line_leading_import_followed_by_text_stays_unreported`, line 281; the hint text at line 1613) | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: the `Import references` bullet of the "Stale detector rules" section | The bullet states only the line-leading half of the rule | `REQ-003`; AC-1, AC-4 | line 448 reads "Import references: only import statements that start at the beginning of a line are checked. Mentions inside prose are out of scope."; the section heading "Stale Detector Rules" is at line 439; no test asserts this bullet's text or the bullet count (the two `tests/` files that name the document use a temporary fixture, `tests/tools/test_find_tool.py:42`, or a file-naming case, `tests/tools/test_generate_workitem.py:198`); `uv run python tools/check_skill_size.py --headroom tools/TOOL_DESCRIPTIONS.md` reports "not covered by the size gate" (checked in Step 3) | `tools/check_tool_descriptions_sync.py` (gate; ran clean at HEAD) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `templates/implementation-procedure.md` | Its "Placeholders" bullet (lines 179-183) already states the corrected rule and is the wording the other places must agree with; it needs no modification | `REQ-001`, `REQ-003` |
| `tests/tools/test_detect_stale_references.py` | Line 281 pins the narrow coverage the new wording describes and line 1613 pins the hint text; both bound the wording and MUST NOT be modified | `REQ-004` |
| `tools/check_module_size.py` | Its rule set defines the byte budget: a baselined file that grows past its recorded size fails as a regression, a shrink is an advisory `IMPROVED BASELINE ENTRIES` line at exit 0, and an entry becomes stale only when the file drops under the 32768 B limit | `REQ-005` |
| `tools/check_module_size_tools_baseline.txt` | Line 6 records the detector's 43077 B ceiling; this Plan MUST NOT change it | `REQ-005` |
| `plans/done/20261218-101325_wfimp003_new-marker-guidance.md` | Dependency proof: the sibling Plan is archived with all 7 procedures `Completed`, its template rewrite is already in the source, and its step re-recorded the detector's ceiling from 40812 B to its accepted size | `REQ-001`, `UNK-01` |

## Acceptance Criteria
- AC-1 (`REQ-001`, `REQ-002`, `REQ-003`): the docstring sentence, the `_IMPORT_RE` comment, and the tool-description bullet state the same rule, each naming the three checked cases (text ends after it, a `#` comment, a following `#` heading line) and the not-checked case (other text follows). None of them says that every line-leading import is checked. `rg -n "start of a line|beginning of a line" tools/detect_stale_references.py tools/TOOL_DESCRIPTIONS.md` leaves no line that claims the line-leading rule without the trailing-context condition. The `tools/detect_stale_references.py:211` hit states the symbol-reference rule, not the import rule, and stays unchanged.
- AC-2 (`REQ-004`): `git diff` shows no change to `_IMPORT_RE`, to any other executable line of `tools/detect_stale_references.py`, and to any file under `tests/`.
- AC-3 (`REQ-005`): `wc -c tools/detect_stale_references.py` is at most 43077 B after the edit, and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exits 0 with no `BASELINE REGRESSIONS` line.
- AC-4 (`REQ-003`): `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/check_skills_references.py` exit 0.
- AC-5 (`REQ-004`): `uv run pytest tests/tools/test_detect_stale_references.py -q` passes with the same collected count as before the change.
- AC-6 (`REQ-001`, `REQ-002`): `uv run ruff format --check tools/detect_stale_references.py`, `uv run ruff check tools/detect_stale_references.py`, and `uv run mypy tools/detect_stale_references.py` report no findings.

## Tests
- No test is added or modified (`REQ-004`, AC-2, AC-5): the change is docstring, comment, and documentation wording only, as the Issue's Testing Expectations state.
- `tests/tools/test_detect_stale_references.py` (`REQ-004`, AC-5): run the whole file unchanged; `test_line_leading_import_followed_by_text_stays_unreported` (line 281) stays the anchor that pins the coverage the new wording describes.
- Gates instead of tests (`REQ-003`, `REQ-005`): `tools/check_tool_descriptions_sync.py`, `tools/check_skills_references.py`, and `tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` (AC-3, AC-4).

## Documentation Impact
N/A: no `docs/*.md` describes the detector (`rg -ln "detect_stale_references" docs/` returns no file). The corrected wording lives in `tools/TOOL_DESCRIPTIONS.md`, the inventory document of `tools/` itself (`REQ-003`).

## Assumptions
- The recorded ceiling is the operative size limit for the detector and stays unchanged: its row in `tools/check_module_size_tools_baseline.txt` (line 6, 43077 B) equals the file's current size, so the edit has 0 B of headroom and must be byte-neutral or shrinking (`REQ-005`).
- The docstring rewrite grows that sentence by about 82 B and the comment rewrite (rule replaced by a pointer to the docstring) shrinks the comment by about 110 B, so the file shrinks; both measured in Step 3 against the current text.
- New prose lines stay at most 88 characters, matching `pyproject.toml:103` (`line-length = 88`); `E501` is ignored for prose (`pyproject.toml:117`) and `ruff format` does not reflow docstring or comment prose.
- A shrinking baselined file leaves the recorded ceiling above the file's size, which the checker reports as an advisory `IMPROVED BASELINE ENTRIES` line and exits 0; four such advisory entries already exist at HEAD, so this does not create a new failing state.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the wording should have been fixed inside the sibling Plan's implementation instead of as a separate change (the Issue's Unresolved Question) | None: resolved from repository evidence in Step 2 | Resolved: that Plan is in `plans/done/` with all 7 procedures `Completed`, and its procedures did not rewrite the docstring or comment sentences, so a separate change is the only remaining route | False |
| UNK-02 | Whether the maintainers want the narrow coverage itself widened, since the probe shows that an import citation followed by ordinary text or by the next list item is silently unchecked | An owner decision about procedures that add imports, which is the recorded reason the coverage is narrow | Out of scope here (the Issue's Out of Scope names it); file a separate Issue through `issue-creator` if the owner wants the coverage reviewed | False |
| UNK-03 | Whether to tighten `tools/check_module_size_tools_baseline.txt` with `--update-baseline` after the shrink | None about the tool's behavior; the missing input is an owner decision about the baseline file | Out of scope: tightening rewrites the whole baseline, which already carries four unrelated improved entries at HEAD; the owner may tighten it separately | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/detect_stale_references.py` | Modify | Low: docstring and comment prose only, no executable line changes | N/A | N/A | not applicable (`tools/` is not rsynced to a service) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: one bullet of an inventory document | N/A | N/A | not applicable (not rsynced) |

## Design
- Canonical rule sentence to reuse in all three places: "A line-leading import statement is checked as an import citation when the text ends after it (blank lines allowed), a `#` comment follows, or the next line starts a `#` heading; a statement followed by ordinary text, by another list item, or by a closing code fence is not checked." Verified against `_IMPORT_RE` by a probe over ten placements (Step 2) and consistent with `templates/implementation-procedure.md:179-183`, which already carries this rule in shorter form.
- Consumer scan: not affected: no persisted schema, public API, shared constant, symbol, or rename changes; the edit is prose in a docstring, a comment, and a documentation bullet (checked in Step 3).
- Predictable fallout check (checked in Step 3):
  - Module size: `wc -c tools/detect_stale_references.py` is 43077 B and its ceiling row records 43077 B, so the headroom is 0 B. The edit pays for the docstring growth inside the same file by compressing the comment. No split row: `check_module_size.py` fails growth past the ceiling, not a shrink, and a wording change does not justify splitting a baselined module.
  - Skill size: not affected for `tools/TOOL_DESCRIPTIONS.md` (`check_skill_size.py --headroom` reports "not covered by the size gate"); `templates/implementation-procedure.md` gains no text.
  - Pinned counts: not affected: no test asserts the text of the `Import references` bullet or the number of bullets in the section (checked in Step 3).
  - Tool inventory: not affected: no `tools/*.py` is added or removed, and `check_tool_descriptions_sync.py` compares file names against the document, not prose.
  - Generated blocks: not affected: `tools/TOOL_DESCRIPTIONS.md` is hand-maintained (its checker diffs it against the live `tools/` directory), not output of `generate_reference_table.py`.
- Decision recorded: the rule is stated in full once, in the docstring, and the comment above `_IMPORT_RE` points to it while keeping the example and the capture-group notes. Rejected alternatives: raising the ceiling row (0 B headroom, and the sibling Plan just re-recorded that row for its own code, so raising it again for wording would weaken the gate); restating the rule in both places (the duplication is what drifted); byte-exact neutrality (fragile, and a shrink is what the size gate prefers).
- Path A classification (recorded in Step 3, reconfirmed in Step 5): 2 target rows, no public or runtime-facing interface change, no schema change.

## Implementation steps
1. **Phase 1: Detector wording**
   - [ ] In `tools/detect_stale_references.py`, replace the module docstring's import-coverage sentence (lines 14-16) with the canonical rule sentence, and rewrite the comment above `_IMPORT_RE` (lines 77-81) so it keeps the example and the capture-group notes and points to the docstring for the rule; measure `wc -c` before and after and keep the size at or below 43077 B; `_IMPORT_RE` and every other executable line stay unchanged (`REQ-001`, `REQ-002`, `REQ-004`, `REQ-005`; `tools/detect_stale_references.py`)
2. **Phase 2: Tool description wording**
   - [ ] In `tools/TOOL_DESCRIPTIONS.md`, replace the `Import references` bullet (line 448) with the same rule, keeping the sentence that mentions inside prose are out of scope (`REQ-003`; `tools/TOOL_DESCRIPTIONS.md`)
3. **Phase 3: Verification**
   - [ ] Run every Validation plan command, including the `rg` wording sweep, the detector test file, and the three gates, and confirm `git diff` touches only the two target files. Change only wording in the listed places, and stop and report if the pinned test and the new wording cannot both be satisfied. No deploy step: no `scripts/` or `config/` file changes, and `tools/` is not rsynced to a service (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`; `tools/detect_stale_references.py`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/detect_stale_references.py` | Regression (existing suite, no new test) | `uv run pytest tests/tools/test_detect_stale_references.py -q` | all tests pass with the same collected count; no file under `tests/` in `git diff` |
| `tools/detect_stale_references.py` | Gate (module size) | `wc -c tools/detect_stale_references.py`, then `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | at most 43077 B; exit 0 with no `BASELINE REGRESSIONS` line |
| `tools/detect_stale_references.py` | Static | `uv run ruff format --check tools/detect_stale_references.py`, `uv run ruff check tools/detect_stale_references.py`, `uv run mypy tools/detect_stale_references.py` | no findings |
| `tools/TOOL_DESCRIPTIONS.md` | Gate (inventory sync) | `uv run python tools/check_tool_descriptions_sync.py` | `No issues found.`, exit 0 |
| both | Wording consistency sweep | `rg -n "start of a line|beginning of a line" tools/detect_stale_references.py tools/TOOL_DESCRIPTIONS.md` | every remaining hit states the trailing-context condition; no line-leading-only claim survives |
| both | Cross-reference gate | `uv run python tools/check_skills_references.py` | `No issues found.`, exit 0 |
| both | Diff scope | `git diff --name-only` after the change | exactly `tools/detect_stale_references.py` and `tools/TOOL_DESCRIPTIONS.md` |

- Validation baseline (checked in Step 5): `radon cc tools/detect_stale_references.py -s` reports `_resolve_from_siblings` D (26), `_check_symbol_refs` C (18), `_check_before_blocks` C (14), `_configuration_keys` C (11), `StaleResult.from_procedure` C (11), `_is_non_python_name` B (10), `_check_line_refs` B (10); `uv run vulture tools/detect_stale_references.py --min-confidence 80` reports nothing (exit 0); `uv run bandit -q tools/detect_stale_references.py` reports no issues. The change touches no `scripts/` Python file, so the diff-cover baseline is `N/A: no scripts/ change` (`rules/toolchain.md` section 7: coverage is measured only for `scripts/`, and the gate is skipped when no `scripts/` file changed); the 90% threshold has nothing to measure for this Plan.

## Risks
- **Risk**: the wording edit grows `tools/detect_stale_references.py` past its 43077 B ceiling and fails the `check-module-size-tools` hook → **Mitigation**: the comment rewrite is planned to shrink about 110 B against a about 82 B docstring growth (measured in Step 3), and AC-3 requires measuring `wc -c` before and after; if the measured size exceeds the ceiling, revert the edit and shorten the docstring sentence, the route the Issue's own Constraint names.
- **Risk**: the three places drift apart again after this fix → **Mitigation**: all three use the canonical sentence recorded in Design; the `rg` wording sweep is part of the validation plan (AC-1), and `tests/tools/test_detect_stale_references.py:281` keeps the behavior pinned so a future wording change must match it.
- **Risk**: rewording the tool-description bullet breaks a test that pins its text → **Mitigation**: Step 3 found no test asserting the bullet's text or the section's bullet count (the two `tests/` files that name the document use a temporary fixture or a file-naming case), and AC-4 runs `tools/check_tool_descriptions_sync.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the detector docstring sentence and the `_IMPORT_RE` comment within the 43077 B ceiling | Completed | — | 20261219-143512 | procedure 20261219-113912_01 steps 1-2: `tools/detect_stale_references.py` 43077 -> 43072 B; the docstring sentence and the `_IMPORT_RE` comment reworded, `_IMPORT_RE` itself and the line 211 comment untouched; `check_skill_size.py` exits 0 under the 43077 B row, ruff and mypy clean, filtered full suite (--testmon) 20160 passed 1 skipped |
| 2 | Reword the `Import references` bullet of `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261219-143512 | procedure 20261219-113912_02 steps 1-2: the `Import references` bullet of `tools/TOOL_DESCRIPTIONS.md` rewritten in place (line 448), the prose-out-of-scope sentence kept verbatim; `check_tool_descriptions_sync.py` and `check_skills_references.py` Pass |
| 3 | Run the validation plan commands and confirm the diff scope | Completed | 20261219-143254 | 20261219-153155 | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005` validation run complete: `pytest tests/tools/test_detect_stale_references.py -q` 146 passed (no file under `tests/` is touched, so the collected count is unchanged); `check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exit 0 with the 43077 B row now 43072 B; ruff format/check and mypy clean; `check_tool_descriptions_sync.py` and `check_skills_references.py` report `No issues found.`; the wording sweep leaves one hit, `tools/detect_stale_references.py` line 211, the symbol-rule comment describing an assignment at the start of a line, which states no line-leading-only import-reference claim; batch end-of-run: 10 consecutive filtered full parallel runs each 20160 passed 1 skipped, and `diff-cover coverage.xml --compare-branch=master --fail-under=90` reports no lines with coverage information (exit 0) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-113912_01_tools_detect_stale_references.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261219-113912_02_tools_TOOL_DESCRIPTIONS.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261218-102245_stale002_import-coverage-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-081239
- **Evidence revision**: 988211d88ce78e311d5b574eb6c16e4b62701f89
- **Related target files**: `tools/detect_stale_references.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Implementation Intent` and `Required Changes`; the docstring sentence at tools/detect_stale_references.py:14-16 | `tools/detect_stale_references.py` | 1, 3 | AC-1, AC-2, AC-3, AC-6 | `rg` wording sweep; `uv run ruff format --check`, `ruff check`, and `mypy` on the detector | Explicit in issue |
| REQ-002 | Issue `Implementation Intent`; the comment at tools/detect_stale_references.py:77-81 | `tools/detect_stale_references.py` | 1, 3 | AC-1, AC-2, AC-3, AC-6 | `rg` wording sweep; `uv run ruff format --check`, `ruff check`, and `mypy` on the detector | Explicit in issue |
| REQ-004 | Issue `Constraints` and `Acceptance Criteria`; the pinned test at tests/tools/test_detect_stale_references.py:281 | `tools/detect_stale_references.py` | 1, 3 | AC-1, AC-2, AC-3, AC-6 | `uv run pytest tests/tools/test_detect_stale_references.py -q`; `git diff --name-only` | Confirmed by repository evidence |
| REQ-005 | Issue `Constraints`; `wc -c` reports 43077 B against tools/check_module_size_tools_baseline.txt line 6 | `tools/detect_stale_references.py` | 1, 3 | AC-1, AC-2, AC-3, AC-6 | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | Derived from confirmed evidence |
| REQ-003 | Issue `Target Files or Areas`; the bullet at tools/TOOL_DESCRIPTIONS.md:448 | `tools/TOOL_DESCRIPTIONS.md` | 2, 3 | AC-1, AC-4 | `uv run python tools/check_tool_descriptions_sync.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-113912 -->
