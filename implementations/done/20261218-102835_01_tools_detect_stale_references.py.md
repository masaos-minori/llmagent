## Goal
- `REQ-003` (one hint line per distinct finding kind) and `REQ-004` (tests): make the summary of a stale result name the fix for each kind of finding, so a generator author learns a rule from the first run and not from one finding at a time.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the hint table, the hint lines in `StaleResult.summary`, the module docstring, and the companion test file below. The size ceiling row is a separate document (seq 03).
- Not in scope: what the detector detects, exit codes, `mismatches`, `to_dict`, `from_dict`, any mismatch detail, the summary of a clean result.

## Assumptions
- Hints go into `StaleResult.summary` only. `finalize_procedures.parse_missing_symbols` matches the name regex on mismatch lines and `mark_procedure_new_symbols` matches its own regex; a line that starts with `hint (` and does not contain `not found in source` is ignored by both (their test modules run unchanged).
- The detector is at its module-size ceiling (40812 B); any added byte needs the seq 03 baseline row. Implement this document first, then measure.
- Compatible with the sibling Plans that edit other rows of `tools/TOOL_DESCRIPTIONS.md`; the import rule that the `import_missing` hint states is the real one (see the Plan's UNK-01).

## Design decisions
- A module-level table `_FIX_HINTS` (new) maps each of the eight kinds to one sentence; a kind that is not in the table prints no hint.
- A private helper `_hint_lines` (new) of `StaleResult` returns the hint lines in first-seen kind order, one per distinct kind, so `summary` keeps its complexity at B or below.
- Line format: `  hint ({kind}): {text}`, appended after the mismatch lines of a stale result only.

## Alternatives considered
- Appending the hint to each mismatch `detail` changes the pinned records and the regex readers; one hint per finding repeats the sentence; a new module for the table adds a file outside the Plan.

## Implementation
### Target file
`tools/detect_stale_references.py`

### Procedure
1. Add `_FIX_HINTS` (new) near the other module-level constants, with the eight entries below.
2. Add the `_hint_lines` (new) helper to `StaleResult` and call it at the end of the stale branch of `StaleResult.summary`.
3. Add two sentences to the module docstring: a stale result's summary ends with one hint line per distinct finding kind; the hint lines do not change the exit code or the records.

### Method
- `_hint_lines` (new): iterate `self.mismatches`, collect each distinct `type` in first-seen order, and for each type present in `_FIX_HINTS` (new) produce `f"  hint ({kind}): {text}"`.
- Hint texts (the wording may be tightened, the content is fixed):
  - `file_not_found`: pass the path of an existing procedure document.
  - `source_missing`: if this document creates the file, write (new) right after its path in ### Target file (after a companion's path for a companion), otherwise correct the path.
  - `new_target_dir_missing`: (new) needs an existing directory; create it first or correct the path.
  - `new_target_exists`: the file already exists; remove (new) or correct the path.
  - `line_out_of_bounds`: cite a line that exists in the file now (a backticked path earlier in the same paragraph or list item scopes the citation), or drop the number; a file this document creates has no lines.
  - `symbol_missing`: mark a name this document creates with `uv run python tools/mark_procedure_new_symbols.py mark <document> --symbols <names>`; write a name that only another Plan's procedure creates, or a placeholder, in plain words without backticks.
  - `import_missing`: write (new) after an import statement this document creates, and do not write a placeholder as a statement that starts a line (the marker tool does not mark imports).
  - `before_block_missing`: copy the # Before: block from the current source exactly, or drop it when the code does not exist yet.

### Details
- No text of a hint starts with `- ` or contains `not found in source`.
- Keep `summary` at complexity B (6) or lower (`uv run radon cc tools/detect_stale_references.py -s`).
- Run the tests of `tools/finalize_procedures.py` and `tools/mark_procedure_new_symbols.py` unchanged to prove that their parsers ignore the hint lines.

### Companion test files
- `tests/tools/test_detect_stale_references.py`
  - Procedure: add tests first and confirm they fail on the current code: exact hint text after the mismatch line for a missing target file, a missing symbol, and an import statement at the end of the text; one hint for every one of the eight kinds through `StaleResult.with_mismatches`; one `symbol_missing` hint for a document with three missing symbols; no hint for a clean result (the pinned clean summary stays); a kind outside the table prints no hint; `mismatches` and `to_dict()` of a stale result contain no hint. Do not edit any existing assertion.
  - Validation: `uv run pytest tests/tools/test_detect_stale_references.py tests/tools/test_finalize_procedures.py tests/tools/test_mark_procedure_new_symbols.py tests/tools/test_procedure_checks.py tests/tools/test_inprocess_checks.py -v`.

## Compatibility considerations
- The CLI output of a stale result gains lines after the mismatch list; exit code, records, and the clean output are unchanged. Behavior on live data is checked by running the old and the new tool over the existing procedures and comparing the output with the hint lines removed.

## Security considerations
- N/A: fixed strings, no new input.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- The pytest command above; `uv run ruff format` and `uv run ruff check` on both files; `uv run mypy tools/detect_stale_references.py`; `uv run bandit tools/detect_stale_references.py`; `uv run radon cc tools/detect_stale_references.py -s`.
- Behavior unchanged on live data: copy the detector as of `git show HEAD:tools/detect_stale_references.py` to a scratch directory, run old and new over every `implementations/*.md` and a sample of `implementations/done/*.md`, compare exit codes and output with the `hint (` lines removed: identical.

## Completion criteria
- `AC-3`, `AC-4`, `AC-5` of the Plan hold; the new tests fail when `_FIX_HINTS` (new) is emptied; every existing test passes without edits to its assertions.

## Out of Scope
- Detection rules including the import coverage, exit codes, records, and any other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the hint tests and confirm they fail | Completed | 20261218-104023 | 20261218-113720 | 5 hint tests failed before the change |
| 2 | Add the hint table, the helper, and the docstring text | Completed | 20261218-113720 | 20261218-113720 | Files: tools/detect_stale_references.py, tests/tools/test_detect_stale_references.py; summary B (6), _hint_lines A (4) |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the live-data comparison | Completed | 20261218-113720 | 20261218-113720 | ruff, mypy, bandit clean; 234 targeted tests pass; old vs new over 53 procedures: 0 diffs once hint lines removed (12 stale, 12 hint lines); full suite shared (see finalize_procedures procedure) |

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
- **Requirement ID**: `REQ-003`, `REQ-004`
- **Source issue**: issues/20261217-195114_wfimp003_new-marker-guidance.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-101325_wfimp003_new-marker-guidance.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-102835
- **Related target files**: `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py`
