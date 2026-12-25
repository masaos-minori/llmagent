## Goal
- Make `tools/scan_legacy_test_references.py` classify every line of a file's module docstring as prose by its source line range, so a docstring line is never counted as an executable reference, and pin the shapes that failed.

## Priority
Low

## Scope
- **In-Scope**: replace the docstring detection in `classify` with a line range taken from the parsed module docstring; keep comment-line detection; add pins for the failing docstring shapes; local mutation check.
- **Out-of-Scope**: docstrings other than the module docstring (function and class docstrings keep counting as executable, as today); the output format, exit codes and the `IMPORT_RE`/`PATCH_RE` import counting; `tools/TOOL_DESCRIPTIONS.md` (its row names no docstring rule).
- **Dependencies**: N/A: none

## Background
The tool is a read-only aid for the `issue-to-plan` Step 3 consumer scan: it counts import, patch and name hits per test file and separates prose hits so a homonym is not mistaken for a dependency. It was found while writing its companion (`plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md`), whose fixtures use a quote-only opening line and so do not pin the defect. At HEAD `eadadb91c` `classify` is at `tools/scan_legacy_test_references.py:53-70`; the docstring is taken as `text.split('"""', 2)[1]` and a line is prose when it equals a line of that body or starts with `#` (checked in Step 2).

## Problem
Measured in Step 2 with `classify` on four fixtures, each holding one `widget_probe` mention in the docstring and one executable call: a docstring whose text shares the line with the opening quotes gives `(0, 2, 0)` (expected `(0, 1, 1)`); a one-line docstring `"""widget_probe only."""` gives `(0, 2, 0)`; a docstring whose last line carries the closing quotes gives `(0, 2, 0)`; a quote-only opening line gives the correct `(0, 1, 1)`. The Issue named only the first shape. A second flaw shares the cause: membership is by line text, so an executable line identical to a docstring line is counted as prose (not exercised in Step 2, derived from `line in doc_lines`).

## Reason for Change
The scan decides whether a retired name still has a real dependency; a spurious executable hit makes a prose-only file look like a consumer, and an identical-text line can hide a real one.

## Implementation Intent
Parse the file with `ast`, take the line range of the module docstring (`body[0]` as a string expression: `lineno` to `end_lineno`), and treat every line inside that range as prose; a file that does not parse keeps the comment-only rule. Add pins for the shapes above. Direct route: two files, no open design decision.

## Requirements
- `REQ-001`: `classify` counts every line within the module docstring's source range as prose, whether the text shares a line with the opening quotes, the closing quotes, or both.
- `REQ-002`: A line outside the docstring that has the same text as a docstring line is counted as executable.
- `REQ-003`: A file that fails to parse is still scanned: comment lines are prose, all other name hits are executable, and imports are counted as before.
- `REQ-004`: The output format, exit codes (0, 1) and the import/patch counting are unchanged; the existing pins pass unchanged.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/scan_legacy_test_references.py` | Replace the `split('"""')` docstring body and `doc_lines` set in `classify` (`:58-59,66`) with an `ast`-derived line range. | The text-equality test misclassifies three docstring shapes and an identical-text executable line. | REQ-001 to REQ-004; AC-1, AC-2, AC-4 | itself (checked in Step 2) | `tests/tools/test_scan_legacy_test_references.py` | Verified |
| `tests/tools/test_scan_legacy_test_references.py` | Add pins for the same-line opening, the one-line docstring, the closing-quote line, the identical-text executable line and the unparseable file to `TestClassify`. | The module pins only the quote-only opening line, so the defect is unpinned. | REQ-001 to REQ-003; AC-1, AC-3 | `tests/tools/test_scan_legacy_test_references.py:31-57` (checked in Step 2) | itself | Verified |

### Direct route details
- `tools/scan_legacy_test_references.py`: location: `classify`; method: `tree = ast.parse(text)` in a `try/except SyntaxError`, `body[0]` an `ast.Expr` whose value is a `str` `ast.Constant` gives `doc_range = range(node.lineno, node.end_lineno + 1)`; iterate `enumerate(text.splitlines(), 1)` and treat a line as prose when its number is in `doc_range` or it starts with `#`; validation: the mutations in `AC-3` and `uv run pytest tests/tools/test_scan_legacy_test_references.py -q`.
- `tests/tools/test_scan_legacy_test_references.py`: location: `TestClassify`; method: one def per shape with the expected `(imports, executable, prose)` triple from the Problem table; validation: the `AC-3` mutations and `uv run pytest tests/tools/test_scan_legacy_test_references.py -q`.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Read-only: the tool's row, to confirm it names no docstring rule. | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): the four Step 2 fixtures give `(0, 1, 1)` and the identical-text fixture gives executable 1 and prose 1 (baseline: three of the four give `(0, 2, 0)`).
- `AC-2` (REQ-003, REQ-004): an unparseable file and every existing pin behave as before; `uv run pytest tests/tools/test_scan_legacy_test_references.py -q` passes (baseline 7 passed).
- `AC-3` (REQ-001, REQ-002): the new pins fail when `classify` goes back to the text-equality rule, and pass unchanged.
- `AC-4` (REQ-004): the diff touches only the two target files and no retired-name literal is added to either (the module takes names as arguments).

## Tests
- `test_docstring_text_on_the_opening_quote_line_is_prose` (`REQ-001`): `(0, 1, 1)`.
- `test_one_line_docstring_is_prose` (`REQ-001`): `(0, 1, 1)`.
- `test_docstring_closing_quote_line_is_prose` (`REQ-001`): `(0, 1, 1)`.
- `test_executable_line_equal_to_a_docstring_line_is_executable` (`REQ-002`).
- `test_unparseable_file_still_counts_name_hits` (`REQ-003`): a fixture with a syntax error.

## Documentation Impact
N/A: no `docs/` change; the tool's registry row names no docstring rule.

## Assumptions
- Only the module docstring is treated as prose, as today (the current code takes the first triple-quoted block of the file); the Issue's scope did not ask for function or class docstrings.
- Test files are parseable Python; the unparseable path is a fallback, not the normal case.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether function and class docstrings should also count as prose. | The Issue names the opening line only; no maintainer statement. | Recommended and adopted: keep the module docstring only (smallest change, matches current intent); a later Issue can widen it. Not blocking. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/scan_legacy_test_references.py` | Modify | Low: manual aid; consumers are the `issue-to-plan` consumer scan and the audit report text (`rg -l` outside plans, issues and tests) | N/A | N/A | none: `tools/` is not deployed |
| `tests/tools/test_scan_legacy_test_references.py` | Modify | Low: its own pins only | N/A | N/A | none |

## Design
1. `ast` gives exact source ranges, so same-line opening, closing and one-line docstrings are one rule; no string splitting is needed.
2. A line-number test replaces text equality, which also removes the identical-text misclassification.
3. The fallback for a `SyntaxError` keeps the tool usable on any file it is pointed at; it cannot raise where it did not before.
4. Compatibility: the printed triple changes only for files whose docstring shapes were misclassified; the output format is unchanged.
5. Step 2 corrections to the Issue: three failing shapes, not one, and a second flaw with the same cause. No other open Plan or Issue targets these two files (`check_plan_target_overlaps.py` reports none).

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] No preparation needed: the companion module and its `_write` helper exist (REQ-004; `tests/tools/test_scan_legacy_test_references.py`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Replace the docstring detection in `classify` with the `ast` line range (REQ-001, REQ-002, REQ-003; `tools/scan_legacy_test_references.py`)
   - [ ] Add the five pins and run the `AC-3` mutation (REQ-001, REQ-002, REQ-003; `tests/tools/test_scan_legacy_test_references.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run `uv run pytest tests/tools -q`, the `AC-1` fixtures, and the standard validation gates (`run_validation_gates.py`); no deploy: `tools/` is not deployed (REQ-001, REQ-002, REQ-003, REQ-004; both target files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/tools/test_scan_legacy_test_references.py` | Unit | `uv run pytest tests/tools/test_scan_legacy_test_references.py -q` | 12 passed (7 + 5 new) | 7 passed (2026-12-25) |
| `tools/scan_legacy_test_references.py` | Mutation | restore the `split` and text-equality rule locally, re-run the pins | the new pins fail; repo restored | 7 pins pass |
| `classify` | Detector | the four fixtures of the Problem section | `(0, 1, 1)` for each docstring shape | `(0, 2, 0)` for three of four |
| `tools/` | Suite | `uv run pytest tests/tools -q` | all pass | 3942 passed |
| diff-cover baseline (Step 5 record) | N/A: no `scripts/` Python target | `rules/toolchain.md` section 7 applies to `scripts/` rows | N/A | N/A: no scripts/ Python target |

## Risks
- **Risk**: a file whose first statement is a string that is not a docstring in intent is treated as prose → **Mitigation**: this equals the Python definition of a module docstring, and the previous rule also took the first triple-quoted block; pinned by the new tests
- **Risk**: `ast.parse` on a very large test file costs time → **Mitigation**: the scan already reads every file in full; parsing is linear and the tool is a manual aid

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the docstring detection in `classify` (`tools/scan_legacy_test_references.py`) | Completed | — | — |  |
| 2 | Add the pins and run the mutation (`tests/tools/test_scan_legacy_test_references.py`) | Completed | — | — |  |
| 3 | Run the suites, the fixtures, and the gates (both target files) | Completed | — | — | tests/tools 3948 passed; old rule fails 4 new pins |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164931_scanleg001_scan-legacy-docstring-opening.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25
- **Evidence revision**: eadadb91c1fd67a40353a5af16f3cdc8453f2eed
- **Related target files**: `tools/scan_legacy_test_references.py`, `tests/tools/test_scan_legacy_test_references.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem; `tools/scan_legacy_test_references.py:58-59,66` | `tools/scan_legacy_test_references.py` | Phase 2 step 1 | AC-1, AC-3 | Validation plan rows 1, 2, 3 | Explicit in issue |
| REQ-002 | Step 2 verification of `line in doc_lines` | `tools/scan_legacy_test_references.py` | Phase 2 step 1 | AC-1, AC-3 | Validation plan rows 1, 2 | Derived from confirmed evidence |
| REQ-003 | Design item 3 | `tools/scan_legacy_test_references.py` | Phase 2 step 1 | AC-2 | Validation plan row 1 | Derived from confirmed evidence |
| REQ-004 | Issue Constraints | `tests/tools/test_scan_legacy_test_references.py` | Phase 1, Phase 2 step 2 | AC-2, AC-4 | Validation plan rows 1, 4 | Explicit in issue |
