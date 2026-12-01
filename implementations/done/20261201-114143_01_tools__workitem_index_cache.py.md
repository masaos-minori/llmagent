## Goal
Create the storage helper of the work item viewer's index cache: load entries under a schema string, save them atomically, and never fail the caller (`REQ-001`: tolerant load and atomic save, no dependency on `Item` or any tool; `REQ-004`: the schema string).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new module only. Using it from `collect()` is the seq 03 procedure; its tests are seq 02.
- The module must exist before the viewer imports it.

## Assumptions
- The viewer is 22774 B against the 24576 B module size gate, so the storage logic cannot live in it (Plan Background); the helper stays small and generic.
- `atomic_write_text(path, text)` in `tools/_atomic_write.py` is the atomic write to use; it writes a temporary file in the target's directory and replaces the target (verified in Step 3a), and it does not create the parent directory, so the helper creates `.cache` itself.
- `orjson` is the JSON library (`rules/coding.md`): `orjson.dumps(...)` returns bytes, so the text is decoded before it is passed on.
- The helper treats an entry's `item` as opaque JSON; `collect()` owns the `Item` conversion.
- Correction found while implementing seq 03 (Step 3b): with the wiring inside `tools/view_workitem.py` the viewer reached 25739 B, over the 24576 B gate (Plan UNK-01). The scan-and-reuse logic therefore lives in this helper as a generic `scan_items` (new), which needs no new file; the viewer keeps only its schema inputs, the `Item` conversion callbacks, and `collect()`.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Validation on load is all or nothing: a file that is not a JSON object with a string `schema` equal to the expected one and a dictionary `entries` whose every value has integer `mtime_ns` and `size` and a dictionary `item` yields an empty result. A partially valid cache is not trusted.
- The schema string is a short hash over the `Item` field names and the size and modification time of the parser files, so a field change or a parser edit invalidates old caches without a manual version number.
- Every failure degrades to an empty result or a skipped write; the helper raises nothing the caller must handle.

## Alternatives considered
- Pickle or SQLite storage: rejected (`rules/coding.md` prohibits pickle; SQLite adds a dependency for a single table of opaque rows).
- A manual `CACHE_VERSION` (new) constant: rejected, because a forgotten bump after a parser edit would serve stale facts; the derived schema string cannot be forgotten.
- A content hash per file as the key: rejected for the Plan's staleness assumption (size plus `mtime_ns` plus `--no-cache`); it would cost the read the cache is meant to avoid (1.0 s of the 6 s).

## Implementation
### Target file
`tools/_workitem_index_cache.py` (new)

### Procedure
1. Create the module with a docstring stating that it stores the viewer's index cache and knows nothing about work item kinds.
2. Add the four functions and the type alias listed under Method.
3. Import only `hashlib`, `pathlib`, `typing`, `orjson`, and `atomic_write_text` from `tools._atomic_write`.

### Method
- `Entries` (new): `dict[str, dict[str, Any]]`, relative path to `{"mtime_ns": int, "size": int, "item": dict}`.
- `cache_file(root)` (new): `root / ".cache" / "workitem_index.json"`.
- `schema_key(field_names, parser_files)` (new): a hex digest, shortened to 16 characters, of the field names joined in order followed by `name:size:mtime_ns` per parser file in the given order; a file that cannot be `stat`ed contributes `name:absent`.
- `load_entries(cache_file, schema)` (new): read bytes and parse with `orjson.loads`; return `{}` on `OSError`, on a parse error, and on any shape or schema mismatch described under Design decisions; otherwise return the `entries` dictionary.
- `scan_items(root, folders, cached, parse, dump, load)` (new), a generic function over the item type: for each `(folder, kind, directory)` it lists the `*.md` files; a file is reused when `_matching` (new) finds an entry whose `mtime_ns` and `size` equal the file's and `load` accepts the stored item, else `parse` reads it and `dump` builds the entry (`_resolve` (new)); it returns the items and the entries to save, which `_entries_to_save` (new) leaves `None` when nothing was parsed and nothing vanished, keeps entries of folders not scanned, and drops entries of vanished files in scanned folders.
- `save_entries(cache_file, schema, entries)` (new): create the parent directory with `parents=True, exist_ok=True`, serialize `{"schema": schema, "entries": entries}` with `orjson.dumps` and `OPT_SORT_KEYS`, decode it, and call `atomic_write_text`; catch `OSError` and return silently.

### Details
- Type annotations complete (`mypy` runs over `tools/`); comments and docstrings in English; no `print`.
- Keep the module small (well under the 24576 B gate).

## Compatibility considerations
New internal module with no existing importer; nothing changes until seq 03 imports it.

## Security considerations
The cache is read from a path under the tool's own root and parsed with `orjson`; no code is executed from it, and an unexpected shape is rejected. The write is limited to the ignored `.cache` directory.

## Rollback considerations
Revert the commit. The module has no caller until seq 03 lands; if that landed, revert it first.

## Validation plan
- `uv run ruff format tools/_workitem_index_cache.py`, `uv run ruff check tools/_workitem_index_cache.py --fix`, `uv run mypy tools/_workitem_index_cache.py`, `uv run bandit tools/_workitem_index_cache.py`.
- `uv run pytest tests/tools/test_workitem_index_cache.py -v` (seq 02).
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.

## Completion criteria
- The module exists, imports no tool and no `Item`, and exposes `Entries`, `cache_file` (new), `schema_key` (new), `load_entries` (new), and `save_entries` (new).
- Every failure path returns an empty result or skips the write without raising.
- ruff, mypy, and bandit are clean.

## Out of Scope
- Editing `tools/view_workitem.py` (seq 03) or any test other than seq 02's.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-115001 | 20261201-115102 | Files: tools/_workitem_index_cache.py Helper created; ruff, mypy, bandit, module size, docstrings pass |
| 2 | Add or update tests per Validation plan | N/A | — | 20261201-115102 | Tests are the next procedure (seq 02) N/A: tests are procedure seq 02 (22 passed) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-115102 | 20261201-120042 | Static checks pass; awaiting end-of-batch full suite End-of-batch full suite (all five procedures): 17127 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected, 276 s); diff-cover: no lines with coverage information (no scripts/ change), N/A |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | 20261201-115102 | Documentation is a later procedure (seq 05) N/A: tool docs are procedure seq 05; no docs/00_index.md mapping |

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
- **Requirement ID**: `REQ-001` (tolerant load, atomic save), `REQ-004` (schema string)
- **Source issue**: issues/20261201-090708_wkitem001_workitem-index-cache.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-113822_wkitem001_workitem-index-cache.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-114143
- **Related target files**: `tools/_workitem_index_cache.py`
