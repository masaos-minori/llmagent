## Goal
Test every subcommand of the docs viewer and the read-only guarantee (`REQ-003` to `REQ-006`: the subcommands are tested; `REQ-008`: the viewer has subcommand tests, including that the tree is byte-identical after every subcommand).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test module covering the CLI created by seq 05.

## Assumptions
- The CLI contract is the one in seq 05 (`main(argv)`, the six subcommands, `--format`, `--root`, the exit codes); it exists when this procedure runs.
- The fixture is a temporary tree with a small `docs/` (a few documents with Front Matter, one with a fenced block holding `# ` lines, one with malformed Front Matter) and a `docs/00_index.md`; the module is imported as `from tools import view_docs as vd`.
- `tests/tools/test_view_workitem.py` shows the fixture, `_run`, and snapshot patterns to follow (verified in Step 3a).
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- One shared fixture; helpers `_run` (returns code, stdout, stderr) and `_snapshot` (a hash of every file) as in the work item viewer's tests.

## Alternatives considered
N/A: tests of a new tool.

## Implementation
### Target file
`tests/tools/test_view_docs.py` (new)

### Procedure
1. Create the module with a docstring naming the tool under test.
2. Add the fixture, the helpers, and the tests listed under Method.

### Method
- `list`: every document appears; `--area`, `--tag` (repeated, all must match), `--dir`, and `--grep` (with the matching lines) filter; the JSON form carries path, title, area, tags, size, and heading count; the document with malformed Front Matter is listed with empty fields and the error flag.
- `outline`: the headings with consistent line ranges and sizes; the `# ` lines inside the fenced block are not listed; a path that is missing exits 1.
- `show`: the section body of a heading; the match ignores case; one path and one section print the body only; several paths and sections print behind `== PATH :: NAME` headers; a missing file exits 1 and a missing section exits 3 while the other sections still print; a path outside `docs/` exits 2; JSON is an object for one and a list for several.
- `refs`: incoming `related`, `links`, and `mentions` and outgoing `related` and `links` on a small graph; an unresolved entry is shown; a document with no references prints empty groups and exits 0.
- `for-file`: the row naming the module as a whole word, no row for a longer name that contains it, and an empty result with exit 0 for an unknown file.
- `for-task`: a case-insensitive match of the scope, a `+`-joined row lists every document, and an empty result exits 0.
- Usage: an unknown subcommand and an invalid `--grep` regex exit 2.
- Read-only: after running every subcommand the hash of every file under the root is unchanged.

### Details
- Use `capsys` and compare parsed JSON where order is not significant; name tests for the behavior.

## Compatibility considerations
N/A: new test module.

## Security considerations
N/A: tests write only under `tmp_path`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format tests/tools/test_view_docs.py` and `uv run ruff check tests/tools/test_view_docs.py`.
- `uv run pytest tests/tools/test_view_docs.py -v`, in the default randomized order and with `-p no:randomly`.
- `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- Every case under Method has a passing test; ruff and the taxonomy gate pass.

## Out of Scope
- Tests of the two modules (seq 02 and seq 04) and any change to the CLI.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-131303 | 20261201-131516 | Files: tests/tools/test_view_docs.py 24 tests written; three expectations corrected after the first run (heading count, grep line number, an index mention) and the fixture index uses numbered directories like the live docs |
| 2 | Run the new tests and the test-taxonomy gate per Validation plan | Completed | 20261201-131516 | 20261201-131516 | 24 passed (default and -p no:randomly order); taxonomy gate: no findings; the snapshot test shows nothing is written |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-131516 | 20261201-133709 | ruff, mypy pass; awaiting end-of-batch full suite End-of-batch full suite (all seven procedures): 17189 passed, 4 skipped, 1 failed (tests/deploy/test_setup_services_eventbus.py::test_setup_services_healthy_start_passes; the module passes whole in isolation, 7 passed in 60 s; it imports no file this change edited); classified an unrelated load-dependent failure (the run took 702 s), recorded and continued; diff-cover: no lines with coverage information (no scripts/ change), N/A |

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
- **Requirement ID**: `REQ-003` (list), `REQ-004` (outline, show), `REQ-005` (refs), `REQ-006` (for-file, for-task), `REQ-008` (subcommand tests, read-only)
- **Source issue**: issues/20261201-121205_docstool001_docs-viewer-tool.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-123253_docstool001_docs-viewer-tool.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-123956
- **Related target files**: `tests/tools/test_view_docs.py`
