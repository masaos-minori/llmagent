## Goal
- Create `tools/move_markdown_section.py`, a verified Markdown region move with exact unique anchors, a whitespace-normalized equality proof, a staged two-file write, and a dry run (`REQ-001` to `REQ-005`), with its tests (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/move_markdown_section.py` and its companion test file.

## Assumptions
- Standard library plus `tools/_atomic_write.py` (`stage_write`, `render_diff`, `print_dry_run`, `add_dry_run_argument`), imported after the guarded bootstrap `if __package__ in (None, ""): sys.path.insert(0, str(Path(__file__).resolve().parent.parent))` used by `tools/rename_doc.py:36-39`.
- The file stays well below the 24576 B tools size gate.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 11 unchanged, 0 changed); the helper names and the two description tables of `tools/TOOL_DESCRIPTIONS.md` were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- A region is an inclusive text range between exact unique anchors; the end of the section is the default end.
- Equality is `" ".join(text.split())` on the region against the new destination (and the new source when nothing replaces the region); the moved text is never edited.
- A refusal is an exception `Refusal` caught in `main`, printed to standard error, exit 1.

## Alternatives considered
Select by heading only, rejected: it cannot move a single paragraph, the case seen in the repository history.

## Implementation
### Target file
`tools/move_markdown_section.py` (new)

### Procedure
Create the tool file, then its test file; the Details give the structure.

### Method
Create the file with the module docstring (purpose, usage, exit codes 0, 1, 2), then the functions below; every function has a type-annotated signature and a one-line docstring.

### Details
1. `class Refusal(Exception)` (new): a refusal reason.
2. `normalize(text: str) -> str` (new): `" ".join(text.split())`.
3. `parse_headings(text: str) -> list[tuple[int, int, str]]` (new): `(offset, level, line)` for each ATX heading line (`^#{1,6} `) outside fenced code (a line starting with three backticks or tildes toggles the fence).
4. `find_unique(text: str, anchor: str, what: str) -> int` (new): the offset of `anchor`; `Refusal` when it occurs 0 times (`not found`) or more than once (`occurs N times`); an empty anchor is a `Refusal`.
5. `select_region(text: str, start: str, end: str | None) -> tuple[int, int]` (new): the start offset is `find_unique(start)`; with `end`, the end offset is `find_unique(end)` plus its length and must not precede the start (`Refusal` otherwise); without `end`, the end is the offset of the next heading whose level is at most the level of the last heading before the start (any heading when none precedes it, end of text when none follows), with trailing whitespace of the region excluded.
6. `remove_or_replace(text: str, span: tuple[int, int], replacement: str | None) -> str` (new): with a replacement, the span is replaced by it; without, the span is removed and the blank lines around it are collapsed to one.
7. `place(dest: str, heading: str, region: str, *, create: bool) -> str` (new): for `create`, append `

{heading}

{region}
` to the stripped destination; otherwise find the destination line equal to `heading` outside fenced code (`Refusal` when 0 or more than 1), take the end of its section (the next heading of the same or higher level, or the end), and insert the region there with one blank line before and after.
8. `verify(region: str, new_source: str, new_dest: str, *, replaced: bool) -> None` (new): `Refusal("equality check failed")` unless `normalize(region)` occurs in `normalize(new_dest)` and, when not `replaced`, does not occur in `normalize(new_source)`.
9. `main(argv: list[str] | None = None) -> int`: arguments `--source`, `--start`, `--end`, `--dest`, a required mutually exclusive `--after-heading` or `--create-heading`, `--replace-with`, and `add_dry_run_argument`; refuse the same source and destination, a missing file, and any failure above; compute both new texts, call `verify`, print `source: {before} -> {after} bytes`, `dest: {before} -> {after} bytes`, and `equality: ok`; with `--dry-run` print both diffs through `print_dry_run` and return 0 without writing; otherwise `stage_write` both, commit the destination first, then the source, discard both staged files on any exception, and return 0. Usage errors exit 2 (argparse); a `Refusal` prints `refused: {reason}` to standard error and returns 1.

### Companion test files
- `tests/tools/test_move_markdown_section.py` (new)
  - Procedure: create unit tests on `tmp_path` files calling `main([...])`: identical text moved across a re-indentation (equality ok, sizes printed); an ambiguous anchor and a missing anchor (exit 1, both files unchanged); end-of-section default; `--after-heading` and `--create-heading`; a missing destination heading; `--replace-with`; same source and destination; a forced equality failure (monkeypatch `verify` to raise `Refusal`) leaves both files unchanged; `--dry-run` writes nothing and prints a diff; a usage error exits 2 (`pytest.raises(SystemExit)`).
  - Validation: `uv run pytest tests/tools/test_move_markdown_section.py`.

## Compatibility considerations
N/A: a new tool with no importer; the command line is the only interface.

## Security considerations
N/A: reads and writes only the two named repository files through `_atomic_write`; no new input channel, and the staged files are in the target's directory.

## Rollback considerations
N/A: delete the new files (revert the commit).

## Validation plan
- `uv run pytest tests/tools/test_move_markdown_section.py`.
- `uv run ruff format`, `ruff check`, `mypy`, `bandit` on both files; `uv run radon cc tools/move_markdown_section.py -s`.
- Smoke (`routing.md` "Adding a new tool" item 4): `uv run python tools/move_markdown_section.py --dry-run` between two real skill files with a real anchor pair; record the diff and the equality line in the report, apply nothing.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.

## Completion criteria
The tool and its tests exist, every check above passes, the smoke dry-run prints both diffs and `equality: ok` and changes no file, and the file is below the size gate.

## Out of Scope
- Python moves; detecting what to move; a heading-cycle check; `tools/TOOL_DESCRIPTIONS.md` (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `tools/move_markdown_section.py` from the Details | Completed | 20261129-121500 | 20261129-121500 | Created tools/move_markdown_section.py (8318 B); stale check clean |
| 2 | Create `tests/tools/test_move_markdown_section.py` (companion) | Completed | 20261129-121500 | 20261129-121500 | Created tests/tools/test_move_markdown_section.py (companion); 12 pass |
| 3 | Run ruff, mypy, bandit, radon, pytest, the smoke dry-run, and the size gate | Completed | 20261129-121500 | 20261129-121500 | ruff, mypy, bandit pass; main complexity B(6); module size gate ok; smoke --dry-run between two skill files printed both diffs and equality: ok and changed no file; full suite 16513 passed |
| 4 | Docs owned by row 3 (`N/A`) | Completed | 20261129-121500 | 20261129-121500 | N/A: row 3 owns the docs |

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
- **Source issue**: issues/20261127-120106_flowopt008_markdown-section-move-tool.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-114011_flowopt008_markdown-section-move-tool.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-115031
- **Related target files**: `tools/move_markdown_section.py`, `tests/tools/test_move_markdown_section.py`
