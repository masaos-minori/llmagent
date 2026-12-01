## Goal
Add unit tests for the index cache helper (`REQ-001`: tolerant load and atomic save are pinned; `REQ-005`: the helper cases are tested).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test module covering the module created by seq 01.
- The viewer's cache behavior is tested by seq 04.

## Assumptions
- The helper names and contracts are those of seq 01 (`Entries`, `cache_file`, `schema_key`, `load_entries`, `save_entries`); they are new in seq 01 and exist when this procedure runs.
- Files are built under `tmp_path`; the module is imported as `from tools import _workitem_index_cache as index_cache`.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Test the pure behavior directly with small dictionaries; use `tmp_path` for files; one test per rule so a failure names the rule.

## Alternatives considered
N/A: tests of a new helper; no realistic alternative beyond testing it only through the viewer, which would leave the failure paths unpinned.

## Implementation
### Target file
`tests/tools/test_workitem_index_cache.py` (new)

### Procedure
1. Create the module with a docstring naming the module under test.
2. Add the tests listed under Method.

### Method
- `cache_file`: returns `<root>/.cache/workitem_index.json`.
- Round trip: `save_entries` then `load_entries` with the same schema returns equal entries; the file content is valid JSON with the keys `schema` and `entries`.
- Missing file, an empty file, invalid JSON, JSON that is not an object, an object without `entries`, an `entries` value that is not a dictionary, and an entry lacking `mtime_ns`, `size`, or a dictionary `item`: each gives `{}` and raises nothing.
- Other schema: entries saved under one schema string give `{}` under another.
- Unwritable location: a cache file whose parent path is an existing regular file makes `save_entries` return without raising and writes nothing.
- Atomic write: after `save_entries` no temporary file remains in the cache directory.
- `scan_items` (added with the seq 01 correction): a first scan parses every file and returns entries; an unchanged tree parses nothing and returns no entries to save; a changed file is parsed again and nothing else; an added file is parsed; a removed or archived file leaves the entries; a scan of one folder keeps the other folder's entries; an entry the loader rejects is parsed again; a missing folder scans as empty and drops its entries.
- `schema_key`: the same fields and files give the same string; a changed field name, a changed parser file size, a changed parser file modification time (`os.utime`), and a missing parser file each give a different string.

### Details
- Use `pytest.mark.parametrize` for the malformed-content cases, one id per case.
- The expected shape of a valid file is the dictionary written by `save_entries`; build malformed variants from it by editing one key.

## Compatibility considerations
N/A: new test module; no existing test is edited.

## Security considerations
N/A: tests write only under `tmp_path`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format tests/tools/test_workitem_index_cache.py` and `uv run ruff check tests/tools/test_workitem_index_cache.py`.
- `uv run pytest tests/tools/test_workitem_index_cache.py -v`, once in the default randomized order and once with `-p no:randomly`.
- `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- Every case under Method has a passing test, and the module passes ruff and the taxonomy gate.

## Out of Scope
- `tests/tools/test_view_workitem.py` (seq 04) and the viewer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-115022 | 20261201-115102 | Files: tests/tools/test_workitem_index_cache.py 22 tests written |
| 2 | Run the new tests and the test-taxonomy gate per Validation plan | Completed | 20261201-115102 | 20261201-115102 | 22 passed (default and -p no:randomly order); taxonomy gate: no findings |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-115102 | 20261201-120042 | ruff, mypy pass; awaiting end-of-batch full suite End-of-batch full suite (all five procedures): 17127 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected, 276 s); diff-cover: no lines with coverage information (no scripts/ change), N/A |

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
- **Requirement ID**: `REQ-001` (helper behavior pinned), `REQ-005` (helper cases tested)
- **Source issue**: issues/20261201-090708_wkitem001_workitem-index-cache.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-113822_wkitem001_workitem-index-cache.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-114143
- **Related target files**: `tests/tools/test_workitem_index_cache.py`
