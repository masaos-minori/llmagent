## Goal
- `REQ-001` to `REQ-004` (drift mode): add `--drift` and `--near` to `tools/check_plan_citations.py` so that each distinct `path:LINE` citation with a backticked symbol in its table cell or line is reported as `at`, `near`, `far`, `absent`, or `unchecked`, with an exit status that tells whether any citation drifted, and the default mode stays byte-identical.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new options, the context and symbol rules, the classification, the drift report, moving the existing citation loop into a function without changing it, the module docstring, and the companion tests. Not in scope: `tools/verify_plan_symbol_counts.py`, the default output and exit codes, and any Plan rewrite.

## Assumptions
- `drifted` is the union of `near`, `far`, and `absent`; `at` is "the symbol is inside the cited range". `unchecked` (no symbol in the context) is not drift.
- A citation takes the best result among the symbols of its context (`at` over `near` over `far` over `absent`); the report line names the symbol used, so the author can see which one decided. A cell that cites several locations of one file with different symbols can hide one drift behind a matching symbol; this is accepted and documented in the docstring.
- The default window is 25 lines (the largest observed shift is ten) and is the `--near` option, not a constant of the rule.
- `issue-creator` Step 9c runs the default mode on every Issue and expects exit 0 without findings, so the default mode must not change.
- Overlap judgment: the Plans for wfimp005, wfimp006, and wfimp008 touch other tools and rows; wfimp005 and wfimp006 also edit Step 4 and the baseline row of the workflow file that rows 04 and 05 of this Plan touch (Step 3a). Compatible; each sets the baseline from the live size.
- Step 3a verification at generation time: `check_evidence_freshness.py check` reported nothing changed; the cited anchors were read and match: `CITE` at lines 30-32 (a whole backticked `path:LINE` only), `main` at line 51 with complexity C (11), the exit codes 0, 1, 2, the default-mode use at `skills/issue-creator/workflow.md` Step 9c, the Step 3a sentence in the workflow file, and the Repository Evidence note at the end of the template.

## Design decisions
- Move the body of `main` after the Plan is read (the `seen` set, the loop, and its returns) unchanged into `_print_citations(text, root) -> int`; `main` parses arguments, reads the Plan (exit 2 on an `OSError`, as now), and returns `_drift_report(text, root, near)` when `--drift` is set, else `_print_citations(text, root)`. No function exceeds today's C (11), and `main` falls to A or B.
- New functions: `_context(text, start)` (the pipe-delimited cell when the citation is inside a table row, else the line), `_symbols(context)`, `_occurrences(lines, symbol)`, `_classify(lines, first, last, symbols, near)` (returns status, symbol, offset), `_drift_report(text, root, near)`.

## Alternatives considered
- Changing the default output to carry the status was not chosen: it would change the exit status and the output that `issue-creator` reads. A separate tool was not chosen: citation extraction, `--root`, and findings are shared. Comparing only the first symbol of a cell was not chosen: a cell holds several and the first is often unrelated to this citation.

## Implementation
### Target file
`tools/check_plan_citations.py`

### Procedure
1. Add `--drift` (store true) and `--near N` (int, default 25) to `build_parser`; `--near` without `--drift` is a usage error (`parser.error`, exit 2).
2. Move the existing loop into `_print_citations` (new) without editing its statements; keep `CITE` and every printed string.
3. Add the drift functions and call `_drift_report` (new) from `main` when `--drift` is given.
4. Update the module docstring: the `--drift` statuses, the symbol rule, the best-result rule and its limit, the window, and the exit codes (0 no drift and no finding, 1 drift or a missing file or out-of-range line, 2 usage or environment error).

### Method
- `_context`: take the line containing `start`; if its stripped text starts with `|`, split on unescaped `|` keeping offsets and return the cell holding the match, else return the line.
- `_symbols(context)`: the backticked tokens (`` `([^`]+)` ``) of the context that are not citations or paths (no `/`, no `:` followed by digits, no file extension from the `CITE` list) and match `^[A-Za-z_][A-Za-z0-9_.]*(\(\))?$`; drop a trailing `()`; for a dotted name take the last component; drop `None`, `True`, `False`, `self`, `cls`, `N`, and names shorter than 3 characters; keep order, remove duplicates.
- `_occurrences` (new): the 1-indexed lines where the symbol occurs as a whole word (`(?<![A-Za-z0-9_])name(?![A-Za-z0-9_])`).
- `_classify`: per symbol, `at` when an occurrence is inside `[first, last]`; else the nearest occurrence gives the signed offset (occurrence minus `first` when above the range, minus `last` when below it); `near` when `abs(offset) <= near`, `far` beyond it; `absent` when none. Return the best by rank `at`, `near`, `far`, `absent`, ties by smaller `abs(offset)` then first symbol.
- `_drift_report` (new): for each distinct (citation, symbols) pair: a missing file prints `MISSING FILE: {path}` and an out-of-range or past-end citation prints the same `OUT OF RANGE:`/`PAST END:` lines as the default mode (counted as findings); otherwise print `{status} {path}:{first}-{last} symbol={name} offset={+N}` (omit `symbol` and `offset` for `unchecked`, omit `offset` for `at`/`absent`). Finish with `summary: {n} citations, at {a}, near {b}, far {c}, absent {d}, unchecked {e}`. Exit 1 when `b + c + d` or a finding is nonzero, 0 otherwise.

### Details
- Read-only; no file is written. Resolve cited paths against `--root` as now.
- Keep the default mode's statements and strings untouched so the existing tests pass without edits.
- Radon: no function above C (11), `main` lower than before.

### Companion test files
- `tests/tools/test_check_plan_citations.py`
  - Procedure: add tests that use the existing `root` fixture and `_plan` helper plus a source with a function at a known line. Write them first and confirm the classification tests fail against a classifier that always returns `at`.
  - Tests: `at` for a symbol inside the cited range; `near -2` and `near +2` (symbol above and below); `far` beyond `--near`; `--near 5` turns a symbol 8 lines away from `near` into `far`; `absent`; `unchecked` with exit 0 (also for `None`, `True`, `False`, `self`, and `N/A` as backticked tokens); the table-cell context (two cells of one row with different files and symbols do not borrow each other's symbols) and the line context outside a table; a cell with two citations and two symbols; a repeated citation printed once; exit 1 for any drift and for a missing file, exit 0 for only `at` and `unchecked`, exit 2 for an unreadable Plan and for `--near` without `--drift`; a regression test comparing the default-mode output and exit code byte for byte with the pre-change output of a fixed Plan (a literal expected string); no file is written in either mode.
  - Validation: `uv run pytest tests/tools/test_check_plan_citations.py -v`; the existing tests are unchanged and pass.

## Compatibility considerations
- The default invocation is unchanged. `--drift` and `--near` are new options; the exit codes keep their meaning.

## Security considerations
- N/A: reads the Plan and the cited repository files, writes nothing.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_plan_citations.py -v`; `uv run ruff format` and `uv run ruff check` on both files; `uv run mypy tools/check_plan_citations.py`; `uv run bandit tools/check_plan_citations.py`; `uv run radon cc tools/check_plan_citations.py -s`; `uv run vulture tools/check_plan_citations.py --min-confidence 80`.
- Smoke on archived Plans: `uv run python tools/check_plan_citations.py --drift plans/done/20261216-2*flowrev{009,005,002,018,020}*.md` against the current checkout, and with `--root` set to a tree extracted by `git archive` (a) at each Plan's `Evidence revision` (`db23b905449831377cebaae5b075e1ec3c0f16d2` for flowrev009, flowrev005, and flowrev020) and (b) at the commit that added their procedures (`git log --diff-filter=A -- implementations/20261217-*`). Report the counts per status and account for each known drift of the Issue (`near`, `far`, `absent`, or `unchecked`); a `far` or `absent` result for a citation with a symbol in run (a) needs an explanation.

## Completion criteria
- `AC-1` to `AC-5` of the Plan.

## Out of Scope
- The template sentence (03), Step 3a (04), the baseline row (05), the tool rows (06), and the symbol-count verifier.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the tests and confirm the classification tests fail first | Completed | 20261218-124426 | 20261218-124426 |  |
| 2 | Implement the drift mode | Completed | 20261218-124426 | 20261218-124426 | Files: tools/check_plan_citations.py, tests/tools/test_check_plan_citations.py; classify mutation fails 5 tests; smoke on flowrev009/005/002/018/020 current and at evidence revision (009, 005, 020) |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the smoke runs | Completed | 20261218-124426 | 20261218-124426 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-007`
- **Source issue**: issues/20261217-195118_wfimp007_plan-evidence-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-115044_wfimp007_plan-evidence-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120858
- **Related target files**: `tools/check_plan_citations.py`, `tests/tools/test_check_plan_citations.py`
