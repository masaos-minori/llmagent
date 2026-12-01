## Goal
Apply the index cache inside `collect()` of `tools/view_workitem.py` and add `--no-cache` to `list` and `trace`, with output identical to an uncached run (`REQ-002`: cache use in `collect()`; `REQ-003`: `--no-cache`; `REQ-004`: the schema string; `REQ-008`: existing output, exit codes, read-only behavior, and module size unchanged).

## Scope
**Release unit**: cache-in-viewer

- In scope: `collect()`, a schema helper, the `Item` to and from entry conversion, the `--no-cache` option of `list` and `trace`, and their use in `cmd_list` and `cmd_trace`.
- Depends on the seq 01 module (`tools/_workitem_index_cache.py`), which must exist first.
- The two read-only-tree tests of `tests/tools/test_view_workitem.py` fail until seq 04 makes them ignore the `.cache` directory (same unit).
- Out of scope: `order` and `show` (they do not call `collect()`), any other viewer behavior.

## Assumptions
- `collect()` is called only by `cmd_list` and `cmd_trace`, and no other module or test calls it (`scan_change_consumers.py --seed collect`, checked in Step 3a).
- `Item` is a frozen dataclass of twelve fields with a tuple `targets`; its dictionary form (`asdict` with `targets` as a list) rebuilds an equal `Item` (verified by an in-process round trip over all 16239 items in the Plan cycle).
- The parser files are all in `tools/` next to this module, so their paths can be built from `__file__`.
- The module is 22774 B against the 24576 B gate and the wiring is estimated at under 1 KB (Plan UNK-01). If the file would pass the gate, stop and report: moving the conversion into a further helper is a new target file and needs a Plan amendment (Fallout class), not a silent extra file.
- Correction found while implementing (Step 3b, Plan UNK-01 materialized): the first wiring inside this file measured 25739 B, over the gate. The scan-and-reuse logic moved into the seq 01 helper as `scan_items`, which is an existing target row and needs no Plan amendment; this file now measures 24171 B.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- The cache entry holds the full item dictionary, so a hit costs no read and no parse. A file is reused only when its relative path, `mtime_ns`, and size equal the entry's.
- The schema string comes from `schema_key` (new, seq 01) over the `Item` field names and the four parser files, computed once per call.
- `collect()` gains a keyword `use_cache` (new) (default true); `--no-cache` passes false, which neither reads nor writes the cache.

## Alternatives considered
- Caching in `cmd_list` and `cmd_trace` separately: rejected, `collect()` is the single point where every item is parsed.
- Skipping `stat` and trusting directory modification time: rejected, a changed file does not always change its directory's modification time.

## Implementation
### Target file
`tools/view_workitem.py`

### Procedure
1. Import `Entries`, `cache_file`, `load_entries`, `save_entries`, and `schema_key` from `tools._workitem_index_cache`, and `fields` from `dataclasses`.
2. Add `_PARSER_FILES` (new) and `_item_from_dict` (new) next to `collect()`; the entry building and reuse are done by `scan_items` in the helper.
3. Rewrite `collect()` as described under Method.
4. Add `--no-cache` to the `list` and `trace` subparsers; pass `use_cache=not args.no_cache` from `cmd_list` and `cmd_trace`.

### Method
- `_PARSER_FILES` (new): the paths of `view_workitem.py`, `_workitem_markdown.py`, `_workitem_fields.py`, and `_workitem_status_table.py` in the directory of this file, in that order.
- `_item_from_dict(raw)` (new): rebuild `Item` with `targets` as a tuple; a missing key or wrong type returns `None`, which `scan_items` treats as a miss. The stored dictionary is the existing `_node(item)`.
- The schema string is `schema_key([each.name for each in fields(Item)], _PARSER_FILES)`, computed inside `collect()`.
- `collect(root, kinds, directories, *, use_cache=True)`:
  1. Load the cached entries for the schema when `use_cache` (new), else start empty.
  2. Build the `(folder, kind, directory)` list in the existing order and call `scan_items` with `read_item` as the parse function, `_node` as the dump function, and `_item_from_dict` as the load function.
  3. When `use_cache` (new) and `scan_items` returned entries to save, call `save_entries`.
  4. Return the items sorted by path as before.

### Details
- Keep every function at radon grade B or better; `collect()` may split a small helper for the entry check.
- Do not change `read_item`, `Item`, or any output renderer.
- After the edit measure the size with `wc -c tools/view_workitem.py`.

## Compatibility considerations
Existing `list` and `trace` output and exit codes are unchanged; `order` and `show` are untouched. The only new side effect is the ignored cache file. A cache written by an older schema is rebuilt silently.

## Security considerations
N/A: reads local files and an ignored cache; the cache content is validated by the helper and rebuilt through `Item`, never executed.

## Rollback considerations
Revert the commit, together with seq 04 (the same unit). Deleting the ignored `.cache` file is safe at any time.

## Validation plan
- `uv run ruff format tools/view_workitem.py`, `uv run ruff check tools/view_workitem.py --fix`, `uv run mypy tools/view_workitem.py`, `uv run bandit tools/view_workitem.py`, `uv run radon cc tools/view_workitem.py -s -n C`.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` (the file stays under the gate).
- `uv run pytest tests/tools/test_view_workitem.py -v` (after seq 04).
- Live tree (Plan `REQ-007`): delete `.cache/workitem_index.json`, time `list --dir all --format json` cold, then warm; record both; require warm at least three times faster. Compare the output with `--no-cache` for `list --dir all --format json` and for `trace` of one issue, one plan, and one procedure (use `cmp`). `git status --short` shows no cache file.

## Completion criteria
- `collect()` reuses entries on an equal key, parses missing or changed files, keeps entries of unscanned folders, drops vanished ones, and saves only on change; `--no-cache` neither reads nor writes.
- Cached and uncached output are identical on the live tree; the warm run is at least three times faster, with both timings recorded.
- ruff, mypy, bandit, and the module size gate pass; no function worse than grade B is added.

## Out of Scope
- The tests (seq 04), the documentation (seq 05), and any other command or file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-115102 | 20261201-115433 | Files: tools/view_workitem.py collect() delegates to scan_items in the helper; --no-cache on list and trace; view_workitem.py 24171 B (gate 24576 B); procedure corrected for the helper-side scan_items |
| 2 | Add or update tests per Validation plan | N/A | — | 20261201-115433 | Tests are the next procedure (seq 04) N/A: tests are procedure seq 04 |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the live-tree measurement | Completed | 20261201-115433 | 20261201-120042 | ruff, mypy, bandit, module size pass; live tree: cold 6.77 s, warm 1.34 s and 1.39 s (about 5x), --no-cache 6.82 s; list --dir all --format json and trace of an issue, a plan, and a procedure are byte-identical with and without the cache; awaiting end-of-batch full suite End-of-batch full suite (all five procedures): 17127 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected, 276 s); diff-cover: no lines with coverage information (no scripts/ change), N/A |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | 20261201-115433 | Documentation is a later procedure (seq 05) N/A: tool docs are procedure seq 05 |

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
- **Requirement ID**: `REQ-002` (cache in `collect()`), `REQ-003` (`--no-cache`), `REQ-004` (schema string), `REQ-007` (timings and equality), `REQ-008` (existing behavior unchanged)
- **Source issue**: issues/20261201-090708_wkitem001_workitem-index-cache.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-113822_wkitem001_workitem-index-cache.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-114143
- **Related target files**: `tools/view_workitem.py`
