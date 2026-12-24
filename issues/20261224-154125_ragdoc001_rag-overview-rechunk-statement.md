# Correct the stale re-chunk statement in the ingestion pipeline overview

## Priority
Medium

## Summary
The ingestion overview still says that a later splitter run re-chunks already ingested sources. The splitter now skips them. Correct the statement.

## Background
Commit `b261eb7d0` made the splitter's skip check accept a generation's files in `registered/`. It updated four documents under `docs/21_rag/` but not the overview (`git show --stat b261eb7d0`).

## Problem
`Explicit in code`: a run without `--force` skips a source whose active generation is complete across `chunk/` and `registered/`. `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` states the opposite (the paragraph beginning "Crawl JSON files are never deleted"), and contradicts `rag_02_03` and `rag_05_02`.

## Reason for Change
An operator who trusts the overview runs the splitter without `--force` to regenerate chunks, and nothing is regenerated.

## Implementation Intent
Rewrite the paragraph to state the current skip rule and that regeneration needs `--force`. Keep it short and leave the detail to `rag_02_03`.

## Target Files or Areas
- `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`

## Required Changes
- Replace the stale statement about re-chunking and leftover regenerated files with the current behavior.

## Constraints
Documentation is written in English. Do not copy the validation rules that `rag_02_03` owns.

## Acceptance Criteria
- The overview no longer says that a plain run re-chunks ingested sources.
- The overview, `rag_02_03`, and `rag_05_02` describe the same skip rule.
- `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
Documentation checks only.

## Documentation Impact
Required: one paragraph about operational behavior.

## Out of Scope
Splitter or ingester behavior.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Edit only the stale paragraph. Verify the skip rule in the splitter source before writing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-154125
- **Related target files**: `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`
