## Goal
Add tests of `DocFile` and `discover_md_files` (`REQ-001`: the shared record and discovery are pinned before the copies are removed).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: additions to the existing test module, covering seq 01.

## Assumptions
- The names exist from seq 01 (`DocFile`, `discover_md_files`); the module already imports `from tools import _docs_markdown as dm`.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Tests use `tmp_path`; one test per rule.

## Alternatives considered
N/A: additions to an existing module.

## Implementation
### Target file
`tests/tools/test_docs_markdown.py`

### Procedure
1. Append the tests listed under Method.

### Method
- `DocFile` is frozen (assignment raises `FrozenInstanceError`) and `lines` defaults to an empty list that is not shared between instances.
- `discover_md_files` returns the sorted recursive `*.md` files of a directory as `DocFile` records with `rel_path` relative to the given directory, `lines` equal to `splitlines()` of the text, and an empty list for a directory without matches.
- The `prefix` keyword keeps only names that start with it, at any depth (`01_` keeps `a/01_x.md` and drops `a/02_y.md`).
- A file with an invalid UTF-8 byte raises `UnicodeDecodeError` (the strict read).
- A non-Markdown file and a directory named `x.md` are not returned as documents.

### Details
- Use `pytest.mark.parametrize` only where two cases differ in one value.

## Compatibility considerations
N/A: test-only change.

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
- Any change to the existing tests of the module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-145505 | 20261201-145532 | Files: tests/tools/test_docs_markdown.py 6 tests added (31 in the module) |
| 2 | Run the module's tests and the test-taxonomy gate per Validation plan | Completed | — | 20261201-145532 | 31 passed (default and -p no:randomly order); taxonomy gate: no findings |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-145532 | 20261201-165212 | ruff, mypy pass; awaiting end-of-batch full suite validation sequence and unit gates pass |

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
- **Requirement ID**: `REQ-001` (behavior pinned)
- **Source issue**: issues/20261201-121206_docstool002_docs-markdown-library.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-143137_docstool002_docs-markdown-library.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-144436
- **Related target files**: `tests/tools/test_docs_markdown.py`
