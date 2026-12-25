## Goal
Modify `build_fts_query`: take the tokens from the new query-term function.

## Scope
**Release unit**: segmentation

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/memory/retriever.py`
### Procedure
1. Modify `build_fts_query`: take the tokens from the new query-term function.
### Method
`\w+` returns a whole Japanese run as one term.
### Details
- `REQ-002`: the query MUST apply the same segmentation and keep only content words (nouns, verbs, adjectives, adjectival nouns), without a small stop list of light words. Non-Japanese tokens stay as today.
- `REQ-003`: a two-character Japanese term MUST be found when Sudachi yields it as a word in mode C or A, and returns nothing otherwise. A query with no content word returns no lexical hit.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_retriever.py tests/agent/memory/test_fts_text.py -q`.

## Completion criteria
- `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-125352 | 20261225-125352 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-125352 | 20261225-125352 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125352 | 20261225-125352 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-125352 | 20261225-125352 |  |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261224-211814_ltm002_japanese-memory-text-search.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095534_ltm002_japanese-memory-text-search.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123336
- **Related target files**: `scripts/agent/memory/retriever.py`
