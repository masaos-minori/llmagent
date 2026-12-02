## Goal
Add a low-noise `wrong-file-citation` rule to `tools/check_skills_references.py` that reuses the heading parser of `tools/check_skills_heading_cycles.py`, update the docstring that says the heading match was dropped, and cover the rule with tests (`REQ-004`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new finder function, its wiring in `collect_issues`, the docstring, and the companion test module.
- Not in scope: the existing `dangling-reference` rule's behavior, the `Step N` form, a general heading match, the `--format json` shape.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 28 unchanged, 0 changed), so Step 3a re-verification was skipped.
- `resolve_heading(headings, tail)` and `split_sections(text)` are public functions of `tools/check_skills_heading_cycles.py`; that module does not import `check_skills_references`, so no import cycle arises.
- The tool is 5612 B against the 24576 B module-size gate; the planned growth is about 2.5 KB.
- A prototype of the rule found seven hits at five locations in the current tree, all genuine; the four skill citations and three prompt pointers are fixed by earlier documents of this Plan, so the tree run must end with no issue.
- No baseline is needed: the Plan fixes every current hit before this document runs (row order).

## Design decisions
- Place the rule in this tool, as the Issue states, and import `split_sections` and `resolve_heading` from the sibling tool instead of copying them.
- Report `wrong-file-citation` as ERROR with a message naming the phrase, the cited file, and the file whose heading it is.
- Restrict the rule to the quoted and unquoted heading forms: a phrase resolved against the cited file is fine; a phrase that does not resolve there but resolves to a heading of at least 12 characters in another scanned file, and whose text is absent from the cited file, is reported.

## Alternatives considered
Rejected: reviving the general heading match (the module docstring records about 290 mostly false positives), and copying the parser into this module (duplicate maintenance).

## Implementation
### Target file
`tools/check_skills_references.py`

### Procedure
1. Add `from tools.check_skills_heading_cycles import resolve_heading, split_sections` next to the existing `tools._docs_consistency_lib` import.
2. Add the constants `_MIN_HEADING_CHARS` (new) with value 12 and `_TAIL_CHARS` (new) with value 140, and a regex `_STEP_TAIL_RE` (new) matching a tail that begins with `Step N` or `Phase N` (these forms are skipped).
3. Add the function `find_wrong_file_citations` (new) with the parameters `files: Mapping[str, str]` and `scan: Collection[str]` returning `list[Issue]`: `files` maps repository-relative path to text for every scanned source and every template; `scan` names the paths that are scanned as sources (templates are heading owners only).
4. For each scanned file, call `split_sections(text)`; for each section, find the backticked references with `_REF_PATH_RE` over the section body; for each reference whose target is in `files` and differs from the source file, take the tail (the text up to the next reference in the same body), collapse whitespace with `re.sub(r"\s+", " ", ...)`, and cut it to the `_TAIL_CHARS` (new) length.
5. Skip the reference when the tail matches the `_STEP_TAIL_RE` (new) pattern, or when `resolve_heading(target_headings, tail)` returns a heading (the citation is correct).
6. Otherwise call `resolve_heading` against every other file's headings in sorted path order; accept the first hit whose normalized name is at least `_MIN_HEADING_CHARS` (new) characters and is not a substring of the normalized text of the cited file, and report `Issue(file=source, line_no=<line of the reference>, severity="ERROR", message="wrong-file-citation: '<heading>' is a heading of '<owner>', not of '<target>'")`.
7. In `collect_issues`, read each scanned file once, build the `files` mapping (scanned sources plus `templates/*.md`), keep the existing `check_references` call on the scanned lines, and extend the result with the `find_wrong_file_citations` (new) findings.
8. Replace the docstring paragraph that says the heading match "was prototyped and dropped" with a paragraph describing the narrow rule (what it checks, that `Step N` forms and headings under 12 characters are skipped, and that a general heading match stays out because of its false-positive rate); add `wrong-file-citation (ERROR)` to the `Check:` list.

### Method
- Compute the line number from the section: `sec.line_no + 1 + body[:match.start()].count("\n")` for a headed section, `1 + ...` for the preamble section (heading text `(preamble)`).
- Normalize with `re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", text.lower())).strip()` for the substring test; compute each file's normalized text once and reuse it.
- Keep each function small (the module has complexity A throughout) and type-annotated; no `print`, comments in English, `orjson` already imported.
- Run `uv run ruff format` and `uv run ruff check --fix` on the file, then the validation commands below.

### Details
- Run `uv run python tools/check_skills_references.py` on the tree after the earlier documents of this Plan are implemented: it must print `No issues found.`; any hit is triaged: a genuine wrong-file citation is fixed in its file (and is a Plan fallout amendment if the file is not a target), a false positive gets a negative test and a narrower rule (Plan risk UNK-02).
- Radon baseline before the change: highest complexity A (4); the module must stay at A or B.
- Step 3b correction (tree-run triage while implementing): the first version reported 9 findings on the tree, all false positives, in four classes that the rule now excludes and the tests cover: (1) a heading's own `Step N:` / `Phase N.` prefix is not part of its name (the 12-character minimum applies to the stripped name); (2) the text naming a section ends at a table cell (`|`), a blank line, or a new list item; (3) a phrase that is a heading of the source file itself ("see \"X\" below") is not a citation of the cited file; (4) a phrase that is a heading of the reference that follows it (`Its "X" (` + "`path`" + `)`) belongs to that reference. After these refinements the tree run reports no issue.

### Companion test files
- `tests/tools/test_check_skills_references.py` (new)
  - Procedure: Create the module with a helper that builds the `files` mapping from keyword arguments (pattern of `tests/tools/test_check_skills_heading_cycles.py`) and tests: a true positive (`skills/DESIGN.md` cited for a heading that exists only in `rules/skill-runtime.md`: one ERROR naming both files), the same phrase wrapped across a line break (still flagged), a phrase that is a heading nowhere (no finding), a correct citation (no finding), a same-file citation (no finding), a `Step N` form (skipped), a heading under 12 characters (not flagged), a heading-like line inside a fenced block (not an owner), a dangling path with a phrase (only the existing rule reports), and a run over the real tree expecting `collect_issues()` to be empty.
  - Validation: `uv run pytest tests/tools/test_check_skills_references.py -v` passes.

## Compatibility considerations
N/A: an additional ERROR rule; the exit code stays 1 only when issues exist, and the current tree is clean after the earlier documents land.

## Security considerations
N/A: read-only static check over repository Markdown.

## Rollback considerations
N/A: revert the commit; the rule and its tests are self-contained.

## Validation plan
- `uv run pytest tests/tools/test_check_skills_references.py tests/tools/test_check_skills_heading_cycles.py -v`.
- `uv run ruff format --check tools/check_skills_references.py tests/tools/test_check_skills_references.py`; `uv run ruff check` on the same files; `uv run mypy --no-namespace-packages tools`; `uv run bandit tools/check_skills_references.py -c pyproject.toml`.
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` on the tree (no issue).

## Completion criteria
- The tool reports a wrong-file citation and reports nothing on the corrected tree.
- All listed tests pass; lint, type, and security checks are clean; the docstring describes the rule.

## Out of Scope
- The `Step N` form, a general heading match, other checkers, and any change to `tools/check_skills_heading_cycles.py` (read-only here).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-163750 | 20261202-163750 | Files: tools/check_skills_references.py, tests/tools/test_check_skills_references.py (new). Earlier Blocked (out-of-scope file) was a false positive of the first rule version, fixed by the Step 3b refinements; no file outside scope was changed; the Plan reopen and amendment started for it were reverted |
| 2 | Add or update tests per Validation plan | Completed | 20261202-163750 | 20261202-163750 | tests/tools/test_check_skills_references.py (new): 16 tests pass with test_check_skills_heading_cycles (33 passed); written after the tree-run triage |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-163750 | 20261202-163750 | ruff format/check, mypy tools, bandit, vulture clean; radon highest B(6) (was A(4)); run_validation_gates Pass except detect_stale_references new_target_exists (expected: the (new) companion test now exists); end-of-batch suite 17393 passed, 4 skipped |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-004`, `REQ-005` (wrong-file-citation rule and its tests)
- **Source issue**: issues/20261202-153145_pipeaudit001_skill-citation-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154136_pipeaudit001_skill-citation-integrity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160933
- **Related target files**: `tools/check_skills_references.py`, `tests/tools/test_check_skills_references.py`
