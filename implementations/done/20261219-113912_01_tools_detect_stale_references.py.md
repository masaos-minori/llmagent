## Goal
State the stale detector's real import-coverage rule in the module docstring sentence (lines 14-16) and in the comment above `_IMPORT_RE` (lines 77-81), so both match the regex behavior and the pinned test. Detection behavior does not change (`REQ-001` docstring wording, `REQ-002` comment wording).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The file is at its recorded ceiling: `wc -c` reports 43077 B, equal to its baseline row in `tools/check_module_size_tools_baseline.txt` line 6, so the edit has 0 B headroom and must be byte-neutral or shrinking (`REQ-005`).
- The Plan measured the rewrites at about +82 B (docstring sentence) and about -110 B (comment compression); a shrinking baselined file is reported as an advisory `IMPROVED BASELINE ENTRIES` line and exits 0, which four entries already do at HEAD.
- New prose lines stay at most 88 characters, matching `line-length = 88` in `pyproject.toml:103`; `E501` is ignored for prose (`pyproject.toml:117`), and `ruff format` does not reflow docstring or comment prose.

## Design decisions
- The canonical rule is stated in full once, in the module docstring; the comment above `_IMPORT_RE` points to the docstring for the rule while keeping its example and capture-group notes. The Plan records that restating the rule in both places is what drifted, so duplication is rejected.
- Canonical sentence (from the Plan's Design, verified against `_IMPORT_RE` lines 82-87 and the placeholder rule in `templates/implementation-procedure.md:180-183`): "A line-leading import statement is checked as an import citation when the text ends after it (blank lines allowed), a `#` comment follows, or the next line starts a `#` heading; a statement followed by ordinary text, by another list item, or by a closing code fence is not checked."

## Alternatives considered
N/A: the Plan already rejected raising the 43077 B ceiling row, restating the rule in both places, and a byte-exact neutral edit.

## Implementation
### Target file
`tools/detect_stale_references.py`

### Procedure
1. Measure `wc -c tools/detect_stale_references.py` (baseline for the size check).
2. Replace the import-coverage sentence spanning lines 14-16 ("An import is recognized only as a statement at the start of a line (after an optional list marker and backtick); a sentence that merely mentions an import is not a citation.") with the canonical sentence, keeping a clause that a sentence which merely mentions an import is not a citation.
3. Rewrite the comment block above `_IMPORT_RE` (lines 77-81): keep the opening "Import path references:" line, the example statement, and the capture-group notes; replace the coverage claim with a pointer to the module docstring for the rule.
4. Re-measure `wc -c` and confirm the file is at most 43077 B; if it grew, shorten the docstring sentence and re-measure.

### Method
Wording replacement inside the module docstring and one comment block. `_IMPORT_RE` (lines 82-87) and every other executable line stay byte-identical (`REQ-004`, AC-2 of the Plan).

### Details
- The comment keeps the example on the second line in its current quoted form and the final "Groups:" note (module, imported names without a closing backtick, and an optional " (new)" marker); only the middle claim that coverage is limited to statements that start a line is replaced by the pointer to the docstring.
- The docstring keeps the surrounding sentences about symbols and the `(new)` marker; only the import-coverage sentence changes.

## Compatibility considerations
N/A: no executable line, public contract, or persisted format changes; the pinned test file stays untouched (`REQ-004`).

## Security considerations
N/A: documentation wording only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `wc -c tools/detect_stale_references.py` at most 43077 B, then `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` exits 0 with no `BASELINE REGRESSIONS` line (AC-3).
- `uv run pytest tests/tools/test_detect_stale_references.py -q` passes with the same collected count (AC-5).
- `uv run ruff format --check tools/detect_stale_references.py`, `uv run ruff check tools/detect_stale_references.py`, and `uv run mypy tools/detect_stale_references.py` report no findings (AC-6).
- `rg -n "start of a line|beginning of a line" tools/detect_stale_references.py tools/TOOL_DESCRIPTIONS.md`: no import-rule line-leading-only claim survives; the line 211 hit states the symbol-reference rule and stays unchanged (AC-1).
- `git diff --name-only` lists only `tools/detect_stale_references.py` and `tools/TOOL_DESCRIPTIONS.md` (AC-2).

## Completion criteria
The docstring and the comment state the same rule as `_IMPORT_RE` behavior and the pinned test; the file size is at or below 43077 B; every validation command passes; no executable line of the file changed.

## Out of Scope
`_IMPORT_RE` and all other executable lines; every file under `tests/`; the baseline row in `tools/check_module_size_tools_baseline.txt`; the comment at line 211 (symbol-reference rule); `tools/TOOL_DESCRIPTIONS.md` (covered by `implementations/20261219-113912_02_tools_TOOL_DESCRIPTIONS.md.md`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-122009 | 20261219-122442 | `REQ-001`, `REQ-002`, `REQ-004`, `REQ-005` Files: tools/detect_stale_references.py |
| 2 | Run the validation plan commands (tests, size gate, static checks, wording sweep) | Completed | 20261219-122009 | 20261219-152740 | No test is added or modified (`REQ-004`) Steps 3e-4: size gate, ruff, mypy, run_validation_gates Pass; targeted run (freshness: filtered full suite --testmon) 20160 passed 1 skipped. Step 5-6: N/A matched tools/ task-scope row whose Reference doc is tools/TOOL_DESCRIPTIONS.md (member 02 target, out of this document's scope) Batch end-of-run validation: filtered full parallel suite 10 consecutive runs each 20160 passed 1 skipped; tests/tools/test_detect_stale_references.py 146 passed; check_module_size exit 0 (43077 -> 43072 B row); diff-cover exits 0 with no covered diff lines |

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
- **Requirement ID**: `REQ-001` (docstring wording), `REQ-002` (comment wording), `REQ-004` (pinned test and executable lines unchanged), `REQ-005` (0 B size headroom)
- **Source issue**: issues/20261218-102245_stale002_import-coverage-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-081239_stale002_import-coverage-wording.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-113912
- **Related target files**: `tools/detect_stale_references.py`
