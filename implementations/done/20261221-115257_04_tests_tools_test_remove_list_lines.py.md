## Goal

- Create `tests/tools/test_remove_list_lines.py` pinning the documented behavior of `tools/remove_list_lines.py` so the kept tool has a companion test (Plan REQ-002, AC-002).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Verified at HEAD `d4342e9ef`: the companion does not exist yet; the tool is 2690 B with its documented shapes in the docstring at `tools/remove_list_lines.py:13-23` (exact `- NAME` / `NAME` matching, unmatched names reported with exit 1 while found removals are still written, order-preserving rewrite with a single trailing newline, exit 2 from argparse usage).
- The tests pin existing behavior, so they pass before and after the docstring-only edit of the tool row document; there is no behavior to fail first on (Plan Tests).
- The overlap report for this Plan (Step 2 run) shows no shared target file for this row.

## Design decisions

- Call `tools.remove_list_lines.main(argv)` directly with a list argv and assert on the returned exit code plus the rewritten file text, following the companion idiom of this test directory (import the tool module and drive its entry function), with every fixture list file created under `tmp_path` (Plan Tests: unit, tmp files).
- One test per documented shape rather than a combined matrix, so a regression names its shape.

## Alternatives considered

- Driving the CLI through subprocess: rejected — the module exposes `main(argv) -> int` designed for direct calls (the existing tools' tests in `tests/tools/` use this idiom), and subprocess adds interpreter noise without testing more behavior.

## Implementation
### Target file
`tests/tools/test_remove_list_lines.py` (new)

### Procedure
1. Write tests for the four Plan Test shapes (REQ-002, AC-002):
   - exact removal: a list file containing `- <name>` lines and a bare `<name>` line loses exactly the lines whose stripped text equals `- NAME` or `NAME`; a similar-but-different name is untouched (the exact-match rule, no substring matching).
   - unmatched name: requesting a name that matches no line returns exit 1, prints the not-found report, and the file is still rewritten with the lines that were found removed (other requested names still removed).
   - order and content: unrelated lines (prose, headings, other entries) keep their order and content byte-for-byte across a successful removal run that returns exit 0.
   - trailing newline: a fixture file written without a trailing newline, or with more than one, ends with exactly one newline after a removal run.
2. Run `uv run pytest tests/tools/test_remove_list_lines.py` against the unchanged tool (they must pass pre-edit, pinning current behavior), and run it again after the tool row document's docstring edit (AC-002).
3. Run `uv run ruff format`, `uv run ruff check`, and `uv run mypy tests/tools/test_remove_list_lines.py` (Plan Tests static checks).

### Method
- Fixtures are plain Markdown text written with `tmp_path` file writes; assertions compare the full resulting file text, not line counts, so content drift is caught.
- The not-found report is asserted through captured stderr (the `capsys` fixture), matching the tool's `print(..., file=sys.stderr)` shape.

### Details
- No test may write into the repository tree; `memo3.md` at the repository root is never used as a fixture (it is an untracked owner file).
- The exit-code-2 usage shape stays pinned by argparse itself (missing NAME raises SystemExit before `main` body runs); no test needs to assert it beyond it being documented.

## Compatibility considerations

- The tests import the module through the package path `tools.remove_list_lines`, matching how the file's sibling tests import their tool modules.
- pytest marker policy: unit tests under `tests/tools/` run in the default selection; no network or production-path access is used.
- Deviation recorded at implementation: the test annotations use the sibling idiom `tmp_path: Path` (`from pathlib import Path`) rather than `pytest.TempPathFactory`, because mypy rejects the `/` operator on the stub type (`Unsupported left operand type`); the static-check row of the Validation plan then passes.
- Deviation recorded at implementation: the "or with more than one" half of the trailing-newline shape does not hold against the implementation — `splitlines` keeps the blank lines a multi-newline tail creates and `"\n".join(lines) + "\n"` restores them, so the tool appends one newline rather than collapsing existing blank lines. The tests pin the actual behavior: a missing trailing newline gains exactly one (`test_missing_trailing_newline_gains_exactly_one`), and tail blank lines survive a removal run as preserved content (`test_blank_lines_are_preserved_content`). No tool code path changes, per the Plan wording-only decision.

## Security considerations

- N/A: unit tests over tmp files.

## Rollback considerations

- `git revert` of the implementing commit removes the new test file.

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tests/tools/test_remove_list_lines.py` | Unit | `uv run pytest tests/tools/test_remove_list_lines.py` | All tests pass (AC-002), both pre- and post-docstring-edit |

## Completion criteria

- The four documented shapes each have a passing test, the suite passes before and after the tool docstring edit, and static checks are clean (Plan AC-002 for the test half).

## Out of Scope

- The docstring edit itself (the tool row document). The `Tool lifecycle` paragraph (the descriptions-file row document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — |  |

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
- **Requirement ID**: REQ-002 (companion tests pin the kept tool's documented behavior)
- **Source issue**: issues/20261220-122355_procaid001_procedure-aid-overlap.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-080115_procaid001_procedure-aid-overlap.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-115257
- **Related target files**: `tests/tools/test_remove_list_lines.py`
