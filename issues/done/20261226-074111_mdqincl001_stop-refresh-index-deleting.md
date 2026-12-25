# Stop refresh_index deleting an explicit file that include_globs does not match

## Priority
Low

## Summary
A `refresh_index` call naming one Markdown file outside `include_globs` indexes it and deletes it again in the same run.

## Background
Commit `92d0e9cc9` closed the same defect for `exclude_globs` only.

## Problem
`_validated_indexable_path()` accepts an explicit `.md` file without applying `include_globs`. `compute_dirs_to_scan()` then scans its parent, and `_delete_stale_entries()` removes it because `iter_indexable_files()` does not list it. With `include_globs=["public/*.md"]`, refreshing `docs/private.md` reports `Indexed: 1` and `Deleted from index: 1` in one run, on every run. `index_paths` keeps the same file in the index.

Verification (2026-12-26): Confirmed. The same delete-after-index also hits a file that does match a pattern with a directory (`public/*.md`): a scan of `public/` finds nothing. Decision: skip an unmatched explicit file and judge `include_globs` from the allowed root in scans too.

## Reason for Change
The result claims an indexed file that is not in the index, and the two tools disagree on what may be indexed. The shipped `include_globs=["*.md"]` is not affected.

## Implementation Intent
Make explicit files and directory discovery use one include rule, as was done for `exclude_globs`.

## Target Files or Areas
- `scripts/mcp_servers/mdq/index_decision.py`
- `scripts/mcp_servers/mdq/index_scan.py`

## Required Changes
- Decide whether an explicit file outside `include_globs` is skipped or kept, then apply it in both the write and the stale-deletion paths.

## Constraints
Keep the `exclude_globs` behavior.

## Acceptance Criteria
- One `refresh_index` run never both indexes and deletes the same file.
- `index_paths` and `refresh_index` treat the same explicit file alike.

## Testing Expectations
Regression test with a non-default `include_globs`.

## Documentation Impact
Update `docs/22_mcp/mcp_04_04_mdq.md` with the chosen rule.

## Out of Scope
Changing the shipped glob defaults.

## Dependencies
N/A: none

## Unresolved Questions
Which root `include_globs` is relative to for an explicit file: the current directory scan judges it from the scanned directory.

## AI Implementation Instruction
Reproduce the behavior with a failing test first, then make the smallest change in the listed files. Do not refactor unrelated code.

## Traceability
- **Workflow phase**: N/A: adversarial review of fix commits
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-074111
- **Related target files**: `scripts/mcp_servers/mdq/index_decision.py`, `scripts/mcp_servers/mdq/index_scan.py`
