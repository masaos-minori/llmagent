## Goal
Add unit tests for the index and references module (`REQ-002`: the index parse, the matching, and the references are pinned; `REQ-008`: each new module has unit tests).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test module covering the module created by seq 03.

## Assumptions
- The names and contracts are those of seq 03 (`IndexRow`, `load_index`, `match_file` (new), `match_task` (new), `DocRefs`, `build_references` (new)) and seq 01 (`read_doc`); they exist when this procedure runs.
- The index and documents are small fixtures written under `tmp_path`; the module is imported as `from tools import _docs_index as di`.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- One fixture `docs/00_index.md` with two group headings and every row shape of the live index; separate fixtures for the references.

## Alternatives considered
N/A: tests of a new module.

## Implementation
### Target file
`tests/tools/test_docs_index.py` (new)

### Procedure
1. Create the module with a docstring naming the module under test.
2. Add the tests listed under Method.

### Method
- `load_index`: rows with their group heading; a `+`-joined reference cell gives several `docs`; a parenthetical note is split into `note`; a non-docs path goes to `others`; the header row, the separator row, and a row with no path are skipped; a table outside the `Document References by Task` section is ignored; a missing file and a missing heading give an empty list.
- `match_file` (new): the base name matches as a whole word (`crawler.py` matches the row naming `crawler.py` and not the row naming `web_crawler.py`); the directory part of the given path is ignored; a file named in no row gives an empty list.
- `match_task` (new): a case-insensitive substring of the scope; an empty result when nothing matches.
- `build_references` (new): a document named in another's `related:` shows under `related_in` of the first and `related_out` of the second; an inline link resolved against the linking document's directory gives `links_in` and `links_out`; a link with an anchor resolves to the document; an external link and a link to a non-document are not references; a backticked file name, and a backticked path ending in that file name, give `mentions_in`; a `related:` entry or link naming no document is `unresolved`; a document is not listed as referring to itself.

### Details
- Build `Doc` objects through `read_doc` on files under `tmp_path` so the Front Matter parse is exercised too.

## Compatibility considerations
N/A: new test module.

## Security considerations
N/A: tests write only under `tmp_path`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format tests/tools/test_docs_index.py` and `uv run ruff check tests/tools/test_docs_index.py`.
- `uv run pytest tests/tools/test_docs_index.py -v`, in the default randomized order and with `-p no:randomly`.
- `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- Every case under Method has a passing test; ruff and the taxonomy gate pass.

## Out of Scope
- Tests of the parsing module (seq 02) and the viewer (seq 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-130924 | 20261201-131031 | Files: tests/tools/test_docs_index.py 13 tests written |
| 2 | Run the new tests and the test-taxonomy gate per Validation plan | Completed | 20261201-131031 | 20261201-131031 | 13 passed (default and -p no:randomly order); taxonomy gate: no findings |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-131031 | 20261201-133709 | ruff, mypy pass; awaiting end-of-batch full suite End-of-batch full suite (all seven procedures): 17189 passed, 4 skipped, 1 failed (tests/deploy/test_setup_services_eventbus.py::test_setup_services_healthy_start_passes; the module passes whole in isolation, 7 passed in 60 s; it imports no file this change edited); classified an unrelated load-dependent failure (the run took 702 s), recorded and continued; diff-cover: no lines with coverage information (no scripts/ change), N/A |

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
- **Requirement ID**: `REQ-002` (index and references pinned), `REQ-008` (unit tests)
- **Source issue**: issues/20261201-121205_docstool001_docs-viewer-tool.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-123253_docstool001_docs-viewer-tool.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-123956
- **Related target files**: `tests/tools/test_docs_index.py`
