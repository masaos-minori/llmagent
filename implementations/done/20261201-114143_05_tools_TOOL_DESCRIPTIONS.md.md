## Goal
Update `tools/TOOL_DESCRIPTIONS.md` so it describes the viewer's cache and `--no-cache` and lists the new helper module (`REQ-006`: tool documentation matches `tools/`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `view_workitem.py` index row, the `view_workitem.py` detail-table row, and one new `Shared base` row for `_workitem_index_cache.py`.
- Written after seq 01 and seq 03, so the text describes behavior that exists.

## Assumptions
- The three places are the two existing `view_workitem.py` rows and the `Shared base` rows that list the other `_workitem_*.py` modules (checked in Step 3a). Locate each by tool name, not by line number: the Frozen Plan adrr012 also edits other rows of this file (overlap judged compatible in the Plan).
- `check_tool_descriptions_sync.py` cross-checks `tools/*.py` against the backticked `*.py` names in this file, so the new module name must appear.

## Design decisions
- Describe behavior and contracts (location, key, schema, flag, failure behavior), not implementation detail, per `skills/DESIGN.md` Avoid implementation-reference duplication.

## Alternatives considered
N/A: documentation rows required by the sync checker.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. In the `view_workitem.py` index row add `[--no-cache]` to the `list` and `trace` usage lines and a sentence: `list` and `trace` cache the parsed work items in `<root>/.cache/workitem_index.json` (ignored by git), keyed by relative path, modification time, and size, and rebuilt when the `Item` fields or a parser module change; `--no-cache` neither reads nor writes it; a missing, corrupt, or unwritable cache is never an error.
2. In the `view_workitem.py` detail-table row add the cache file as the one file the tool writes and note that work item files are never written.
3. Add a `Shared base` row for `_workitem_index_cache.py` next to the other `_workitem_*.py` rows: `cache_file`, `schema_key`, `load_entries` (empty on any problem), and `save_entries` (atomic, swallows `OSError`), independent of `Item`.

### Method
- Keep the table column structure of each row unchanged.

### Details
- The detail-table row currently says the tool "Writes nothing"; change it to "Writes only the cache file" so the row stays true.
- Run `uv run python tools/check_tool_descriptions_sync.py` afterwards.

## Compatibility considerations
N/A: documentation only; `tools/find_tool.py` reads these rows.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.
- `uv run python tools/find_tool.py view_workitem` and `uv run python tools/find_tool.py index cache` print the updated and new rows.
- `uv run python tools/run_validation_gates.py` over the diff.

## Completion criteria
- The three rows describe the behavior implemented by seq 01 and seq 03, including `--no-cache` and the "only the cache file" write, and the sync check passes.

## Out of Scope
- Rows of any other tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-115519 | 20261201-120042 | Files: tools/TOOL_DESCRIPTIONS.md Two view_workitem rows updated, Shared base row added for the cache helper |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261201-120042 | 20261201-120042 | check_tool_descriptions_sync pass; find_tool lists the new row; docs-only checkers replace tests. End-of-batch full suite (all five procedures): 17127 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected, 276 s); diff-cover: no lines with coverage information (no scripts/ change), N/A |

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
- **Requirement ID**: `REQ-006` (tool documentation matches `tools/`)
- **Source issue**: issues/20261201-090708_wkitem001_workitem-index-cache.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-113822_wkitem001_workitem-index-cache.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-114143
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
