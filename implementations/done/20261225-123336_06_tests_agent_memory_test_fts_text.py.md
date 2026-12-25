## Goal
Create regression tests for segmentation, save-then-search, fallback and rebuild on a temporary database.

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
`tests/agent/memory/test_fts_text.py` (new)
### Procedure
1. Create regression tests for segmentation, save-then-search, fallback and rebuild on a temporary database.
### Method
No test stores Japanese memories.
### Details
- `REQ-001`: the text written to `episodic_events_fts` (`content`, `summary`) MUST be segmented: each Japanese run is replaced by Sudachi normalized forms of split mode C, followed by the split mode A parts that differ. All other characters stay unchanged. `episodic_events` MUST keep the original text.
- `REQ-002`: the query MUST apply the same segmentation and keep only content words (nouns, verbs, adjectives, adjectival nouns), without a small stop list of light words. Non-Japanese tokens stay as today.
- `REQ-003`: a two-character Japanese term MUST be found when Sudachi yields it as a word in mode C or A, and returns nothing otherwise. A query with no content word returns no lexical hit.
- `REQ-004`: a segmentation failure MUST NOT block a write or a retrieval: the raw text is used and a warning is logged. Input longer than the Sudachi limit is segmented in pieces.
- `REQ-005`: `/session memory-rebuild-fts` MUST rebuild the memory FTS index from `episodic_events` in one write transaction, report success only after the FTS row count equals the event count, and change no other table.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_fts_text.py -q`.

## Completion criteria
- `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005` / `AC-1`, `AC-2`, `AC-4`, `AC-5` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-125414 | 20261225-125414 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-125414 | 20261225-125414 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125414 | 20261225-125414 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-125414 | 20261225-125414 |  |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004, REQ-005
- **Source issue**: issues/20261224-211814_ltm002_japanese-memory-text-search.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095534_ltm002_japanese-memory-text-search.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123336
- **Related target files**: `tests/agent/memory/test_fts_text.py`
