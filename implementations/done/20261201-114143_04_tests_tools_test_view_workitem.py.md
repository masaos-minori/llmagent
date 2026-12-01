## Goal
Test the viewer's cache and `--no-cache`, and make the two read-only-tree tests ignore the cache directory (`REQ-002`, `REQ-003`: the cache and the flag are tested; `REQ-005`: the viewer cases are tested; `REQ-008`: the read-only guarantee is kept with the cache file as the only write).

## Scope
**Release unit**: cache-in-viewer

- In scope: `tests/tools/test_view_workitem.py` only.
- Depends on the seq 03 behavior and the seq 01 helper names; the tests are written against the contracts in those procedures.

## Assumptions
- `_snapshot` hashes every file under the tree root, so after seq 03 the two tests that use it (`test_the_viewer_never_modifies_the_tree`, `test_the_new_commands_never_modify_the_tree`) see the new `.cache/workitem_index.json` and fail; the change is to make `_snapshot` skip the `.cache` directory (verified in Step 3a), which keeps the work item files fully checked.
- The fixtures `repo` and `order_repo` and the helpers `_write`, `_run`, `_paths` exist and are reused; new tests write their own extra files with `_write`.
- `vw._cache_schema` (new in seq 03) gives the schema string a test needs to forge or poison a cache file.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- One extra test asserts that the only new file under the root after `list` is `.cache/workitem_index.json`, so ignoring `.cache` in `_snapshot` does not hide other writes.

## Alternatives considered
N/A: extends the module that already tests the viewer.

## Implementation
### Target file
`tests/tools/test_view_workitem.py`

### Procedure
1. Change `_snapshot` to skip files whose relative path starts with `.cache`.
2. Add the tests listed under Method.
3. Keep every other existing test unchanged.

### Method
- Equality: `list --dir all --format json` output is equal for a cold cached call, a warm cached call, and a `--no-cache` call; the same for `trace` of an issue, a plan, and a procedure of the `repo` fixture.
- Warm parses nothing: after one call, a second call with `vw.read_item` replaced by a counting wrapper (`monkeypatch`) makes zero calls.
- Modified file: change a file's content (and size) and a later call re-parses exactly that file and shows the new title.
- Added file: a new file appears in the next call; removed file: a deleted file disappears; archived file: a file moved from `issues/` to `issues/done/` appears once, under its new path.
- Partial scan keeps entries: after `list --dir all`, a call with `--dir open` leaves the `done/` entries in the cache file, and a following `list --dir all` parses nothing.
- Corrupt cache: a cache file with invalid JSON is rebuilt and the output is correct; a cache written under another schema string is rebuilt.
- `--no-cache`: with a poisoned entry (valid schema, a forged title for a real file) the output shows the real title, and the cache file is not created when absent and not modified when present.
- Only write: after `list` on a fresh `repo` tree, the set of new files under the root is exactly `{".cache/workitem_index.json"}`, and `.gitignore`-style ignoring is not assumed (the file is under the root of the test tree).
- Read-only guarantee: the two existing tests, with `_snapshot` ignoring `.cache`, still pass.

### Details
- Use `capsys` and the `_run` helper; compare parsed JSON, not raw strings, where order is not significant.
- Name tests for the behavior (`test_cache_...`, `test_no_cache_...`).

## Compatibility considerations
N/A: test-only change; the `_snapshot` edit narrows what two tests inspect to exclude one ignored directory.

## Security considerations
N/A: tests write only under `tmp_path`.

## Rollback considerations
Revert the commit, together with seq 03 (the same unit).

## Validation plan
- `uv run ruff format tests/tools/test_view_workitem.py` and `uv run ruff check tests/tools/test_view_workitem.py`.
- `uv run pytest tests/tools/test_view_workitem.py -v`, in the default randomized order and with `-p no:randomly`.
- `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- Every case under Method has a passing test; the existing tests pass, with `_snapshot` the only edited helper.
- The module passes ruff and the taxonomy gate.

## Out of Scope
- The helper tests (seq 02) and any change to the viewer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-115433 | 20261201-115519 | Files: tests/tools/test_view_workitem.py _snapshot ignores .cache; 12 cache tests added (59 tests in the module) |
| 2 | Run the updated test module and the test-taxonomy gate per Validation plan | Completed | 20261201-115519 | 20261201-115519 | 59 passed (default and -p no:randomly order); taxonomy gate: no findings; the two read-only-tree tests pass again |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-115519 | 20261201-120042 | ruff, mypy pass; awaiting end-of-batch full suite End-of-batch full suite (all five procedures): 17127 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected, 276 s); diff-cover: no lines with coverage information (no scripts/ change), N/A |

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
- **Requirement ID**: `REQ-002` (cache tested), `REQ-003` (`--no-cache` tested), `REQ-005` (viewer cases tested), `REQ-008` (read-only guarantee kept)
- **Source issue**: issues/20261201-090708_wkitem001_workitem-index-cache.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-113822_wkitem001_workitem-index-cache.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-114143
- **Related target files**: `tests/tools/test_view_workitem.py`
