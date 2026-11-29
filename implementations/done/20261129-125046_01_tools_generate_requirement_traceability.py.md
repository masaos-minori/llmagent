## Goal
- Create `tools/generate_requirement_traceability.py`: a read-only generator of the mechanical columns of a Plan's Requirement Traceability table, with `--insert` and `--dry-run` (`REQ-001` to `REQ-005`), and its tests (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/generate_requirement_traceability.py` and its companion test file.

## Assumptions
- Standard library plus `tools/_atomic_write.py` (`add_dry_run_argument`, `atomic_write_text`, `print_dry_run`) after the guarded bootstrap of `tools/rename_doc.py:36-39`.
- The acceptance-criterion fallback follows `tools/amend_plan.py:161-171` (`_acceptance_criteria_for`): a bullet `- AC-n ...` of `## Acceptance Criteria` that names the requirement id; the code is copied, not imported, because that function is private to a script.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 13 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- Read-only by default; the rows go to standard output and the `unmapped:` lines to standard error.
- Status and the source column are always empty.

## Alternatives considered
Import `parse_target_rows` and `parse_phase_citations` from `tools/append_plan_work_items.py`, rejected: that module is a script with a repository-root constant and no stable library surface.

## Implementation
### Target file
`tools/generate_requirement_traceability.py` (new)

### Procedure
Create the tool, then its tests; the Details give the structure.

### Method
Create the file with the module docstring (purpose, usage, exit codes 0, 1, 2), then the functions below; every function has a type-annotated signature and a one-line docstring.

### Details
1. `class Refusal(Exception)` (new): a refusal reason.
2. `section_bounds(lines: list[str], heading: str) -> tuple[int, int]` (new): `[start, end)` from the heading line to the next heading of the same or a higher level; `Refusal` when absent.
3. `expand_ids(cell: str, prefix: str) -> list[str]` (new): the ordered, de-duplicated ids `PREFIX-n` of the cell, with ranges expanded inclusively and the zero padding of the first number kept: `REQ-001..REQ-003`, `REQ-001 to REQ-003`, `REQ-001–REQ-003`, and `AC-1 to AC-3` (the second id may omit the prefix).
4. `parse_target_rows(lines: list[str]) -> list[tuple[str, str, str]]` (new): `(path without backticks, requirement cell, Related Tests cell)` for each row of `## Implementation Target Files`.
5. `phase_citations(lines: list[str]) -> dict[str, list[int]]` (new): for each numbered phase of `## Implementation steps` (`^ ?(\d+)\. \*\*Phase`), the phase numbers that cite each backticked path containing `/`.
6. `acceptance_for(lines: list[str], requirement: str) -> list[str]` (new): the `AC-n` ids of the bullets of `## Acceptance Criteria` that name the requirement (the rule of `amend_plan.py:161-171`).
7. `build_rows(lines: list[str]) -> tuple[list[str], list[str]]` (new): one row per requirement and target file in the form `| REQ-001 |  | `path` | 1, 2 | AC-1 | `tests/x.py` |  |`: the AC ids of the cell, else `acceptance_for` (new), else `—`; the test paths of the `Related Tests` cell (`tests/` paths), else `N/A`; the phase numbers, else `—`. The second list holds `unmapped: ...` lines: a row whose cell has no `REQ` id (`row {n} {path}: no REQ id in the requirement cell`), a file no phase cites (`{req} {path}: no Implementation step cites the file`), and a requirement no criterion names (`{req} {path}: no acceptance criterion names the requirement`).
8. `insert_rows(text: str, rows: list[str]) -> str` (new): replace the placeholder-only table of `### Requirement Traceability` (the row whose first cell is `REQ-001` and whose other cells are empty) with the rows; `Refusal` when the section is missing or the table holds any other row.
9. `main(argv: list[str] | None = None) -> int`: positional plan path, `--insert`, `add_dry_run_argument`; print the rows, print the unmapped lines to standard error prefixed `unmapped: `; with `--insert` build the new text and either `print_dry_run` (with `--dry-run`) or `atomic_write_text`; a `Refusal` prints `refused: {reason}` to standard error and returns 1; usage errors exit 2 (argparse); the default run writes nothing.

### Companion test files
- `tests/tools/test_generate_requirement_traceability.py` (new)
  - Procedure: create unit tests on a synthetic Plan text written to `tmp_path`: rows and phase citations are read as written; the three range forms and `AC-1 to AC-3` expand; the AC fallback reads the `## Acceptance Criteria` bullets; a `—` cell and a file no phase cites give `unmapped:` lines; the default run writes nothing; `--insert` fills a placeholder-only table and refuses a table with another row; `--dry-run` writes nothing and prints a diff; a missing `### Requirement Traceability` section exits 1; a usage error exits 2.
  - Validation: `uv run pytest tests/tools/test_generate_requirement_traceability.py`.

## Compatibility considerations
N/A: a new tool with no importer; the command line is the only interface.

## Security considerations
N/A: reads one Plan and, only with `--insert`, writes it through `_atomic_write`.

## Rollback considerations
N/A: delete the new files (revert the commit).

## Validation plan
- `uv run pytest tests/tools/test_generate_requirement_traceability.py`.
- `uv run ruff format`, `ruff check`, `mypy`, `bandit` on both files; `uv run radon cc tools/generate_requirement_traceability.py -s`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.
- Comparison (`routing.md` "Adding a new tool" item 4): run the tool on two archived Plans and on the last 80 archived Plans by script; every (requirement, file) pair of a hand-written table that is derivable from the target rows appears in the output; list the non-derivable pairs by category (reference-file rows, requirements not named in the cell). Expected from Step 2: 1112 of 1242 pairs (90%).

## Completion criteria
The tool and its tests exist, every check passes, the comparison reproduces every derivable pair, and the file is below the size gate.

## Out of Scope
- Judging a Requirement's evidence status; `amend_plan.py`; `tools/TOOL_DESCRIPTIONS.md` (row 3); `skills/issue-to-plan/workflow.md` (row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tools/generate_requirement_traceability.py` from the Details | Completed | 20261129-130500 | 20261129-130500 | Created tools/generate_requirement_traceability.py (8591 B); stale check clean |
| 2 | Create `tests/tools/test_generate_requirement_traceability.py` (companion) | Completed | 20261129-130500 | 20261129-130500 | Created tests/tools/test_generate_requirement_traceability.py (companion); 14 pass |
| 3 | Run ruff, mypy, bandit, radon, pytest, the size gate, and the archived-Plan comparison | Completed | 20261129-130500 | 20261129-130500 | ruff, mypy, bandit pass; build_rows complexity C(12); size gate ok; comparison over the last 80 archived Plans: 1070 of 1197 hand-written pairs present, all 127 absent ones are non-derivable (59 reference-file or non-target rows, 68 requirements not named in the cell); full suite 16528 passed |
| 4 | Docs owned by rows 3 and 4 (`N/A`) | Completed | 20261129-130500 | 20261129-130500 | N/A: rows 3 and 4 own the docs |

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
- **Requirement ID**: `REQ-001` to `REQ-005` (the tool), `REQ-006` (companion tests)
- **Source issue**: issues/20261127-120107_flowopt009_traceability-table-generator.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-122749_flowopt009_traceability-table-generator.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-125046
- **Related target files**: `tools/generate_requirement_traceability.py`, `tests/tools/test_generate_requirement_traceability.py`
