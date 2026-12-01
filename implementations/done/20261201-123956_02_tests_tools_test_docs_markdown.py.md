## Goal
Add unit tests for the docs parsing module (`REQ-001`: the parsing behavior is pinned; `REQ-008`: each new module has unit tests).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test module covering the module created by seq 01.

## Assumptions
- The names and contracts are those of seq 01 (`discover_docs` (new), `read_doc` (new), `split_front_matter`, `find_headings` (new), `section_range` (new), `find_links` (new), the statuses, `Heading`, `Link`, `Doc`); they are new in seq 01 and exist when this procedure runs.
- Documents are built as strings or files under `tmp_path`; the module is imported as `from tools import _docs_markdown as dm`.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Test pure functions on lists of lines; use `tmp_path` only for discovery and `read_doc` (new); one test per rule.

## Alternatives considered
N/A: tests of a new module.

## Implementation
### Target file
`tests/tools/test_docs_markdown.py` (new)

### Procedure
1. Create the module with a docstring naming the module under test.
2. Add the tests listed under Method.

### Method
- `discover_docs` (new): a tree with `docs/b/x.md`, `docs/a/y.md`, and `docs/a/z.txt` gives the two Markdown paths sorted; no `docs` directory gives an empty list.
- `split_front_matter`: a valid block gives status `ok`, the mapping, and the index of the first body line; no block gives `none`; an unclosed block gives `error` with body start 0; invalid YAML gives `error`; a block whose YAML is a list gives `error`.
- `find_headings` (new): levels 1 to 6 and titles with line numbers; a `# not a heading` line inside a backtick fence and inside a tilde fence is ignored; a fence of tildes is not closed by a backtick line; a line of `#` without a space is not a heading; a heading after a closed fence is found.
- `section_range` (new): a section runs to the next heading of the same or a higher level and not to a deeper one; the last section runs to the end of the file; the match ignores case and level; the first of two equal titles wins; an absent title gives `None`.
- `find_links` (new): a link with and without an anchor, an anchor-only link, an external link (marked), two links on one line, and a link inside a fence (ignored).
- `read_doc` (new): builds `rel`, `lines`, the front mapping, the status, and the headings from a file.

### Details
- Use `pytest.mark.parametrize` for the Front Matter cases, one id per case.

## Compatibility considerations
N/A: new test module.

## Security considerations
N/A: tests write only under `tmp_path`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format tests/tools/test_docs_markdown.py` and `uv run ruff check tests/tools/test_docs_markdown.py`.
- `uv run pytest tests/tools/test_docs_markdown.py -v`, in the default randomized order and with `-p no:randomly`.
- `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- Every case under Method has a passing test; ruff and the taxonomy gate pass.

## Out of Scope
- Tests of the index module (seq 04) and the viewer (seq 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-130625 | 20261201-130728 | Files: tests/tools/test_docs_markdown.py 25 tests written |
| 2 | Run the new tests and the test-taxonomy gate per Validation plan | Completed | 20261201-130728 | 20261201-130728 | 25 passed (default and -p no:randomly order); taxonomy gate: no findings |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-130728 | 20261201-133709 | ruff, mypy pass; awaiting end-of-batch full suite End-of-batch full suite (all seven procedures): 17189 passed, 4 skipped, 1 failed (tests/deploy/test_setup_services_eventbus.py::test_setup_services_healthy_start_passes; the module passes whole in isolation, 7 passed in 60 s; it imports no file this change edited); classified an unrelated load-dependent failure (the run took 702 s), recorded and continued; diff-cover: no lines with coverage information (no scripts/ change), N/A |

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
- **Requirement ID**: `REQ-001` (parsing behavior pinned), `REQ-008` (unit tests)
- **Source issue**: issues/20261201-121205_docstool001_docs-viewer-tool.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-123253_docstool001_docs-viewer-tool.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-123956
- **Related target files**: `tests/tools/test_docs_markdown.py`
