# Decide the lifetime of an explicitly indexed glob-excluded file

## Priority
Low

## Summary
A file that matches `exclude_globs` can be indexed by naming it, and a refresh of a parent directory then deletes its rows although the file exists.

## Background
`include_globs` / `exclude_globs` apply to directory scans; an explicit file path is checked for the `.md` suffix only. Deletion detection treats every recorded file that the scan does not discover as deleted.

## Problem
`Explicit in code`, reproduced on 2026-12-26 with `exclude_globs=["drafts/**"]`: `index_paths` of `drafts/d.md` reports `Indexing complete` and `stats` counts 1 document; `refresh_index` of the root reports `Deleted from index: 1` and the file still exists. A refresh that names the file itself keeps it, because the scan is rooted at its parent.

Verified on 2026-12-26 against current source: the claim holds. Scan matching is also relative to the scanned directory, although the documentation says root-relative, so a refresh of `drafts` itself indexes files that `drafts/**` excludes. The fix has to cover this to meet the acceptance criterion.

Decision (recorded): exclusion patterns also bind explicit file paths; the path is skipped and reported.

## Reason for Change
Index content depends on which directory a later refresh names.

## Implementation Intent
First decide the rule: either globs also bind explicit file paths (refuse or skip them), or deletion detection removes only rows whose file is gone (and another way purges newly excluded files).

## Target Files or Areas
- `scripts/mcp_servers/mdq/index_decision.py`
- `scripts/mcp_servers/mdq/indexer.py`

## Required Changes
- Record the decision, then make indexing and refresh follow it.

## Constraints
An operator who adds an exclusion may rely on a refresh to purge the excluded rows; do not remove that without a replacement.

## Acceptance Criteria
- The lifetime of a row does not depend on which directory a refresh names.

## Testing Expectations
`uv run pytest tests/mcp_servers/mdq`.

## Documentation Impact
Index scan semantics in `docs/22_mcp/mcp_04_04_mdq.md`.

## Out of Scope
Glob matching rules.

## Dependencies
N/A: none

## Unresolved Questions
`Needs confirmation`: the intended rule. The documentation says the globs apply to the indexing scans and says nothing about explicit paths or about purging excluded rows, so it was not fixed.

## AI Implementation Instruction
Do not change deletion behavior without the recorded decision.

## Traceability
- **Workflow phase**: N/A: manually filed
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-011101
- **Related target files**: `scripts/mcp_servers/mdq/index_decision.py`, `scripts/mcp_servers/mdq/indexer.py`
