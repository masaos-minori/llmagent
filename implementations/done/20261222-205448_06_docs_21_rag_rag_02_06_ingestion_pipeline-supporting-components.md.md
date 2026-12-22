# Implementation procedure: docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md

## Goal
- Add one sentence to the 4.9 stale-skip section stating the pre-check ordering (the decision's carried verdict skips stale replace candidates before embedding) and that the in-transaction guard remains the race-window authority (REQ-002, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 0 at revision bca66ea45e6a — the 4.9 section text at `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md:31` verified unchanged: it states the guard rule and the single-read invariant but is silent on any pre-check (Plan Step 2 check, re-verified on read).
- Cross-plan overlap judgment: `check_plan_target_overlaps.py` reports no overlap for this file; the ingestrev002/003 docs edits are in `rag_02_04`, a different file.

## Design decisions
- Placement: end of the 4.9 lead paragraph (after the single-read sentence at `:31`), the same paragraph that already chains decision, guard, and read-count semantics — the pre-check ordering belongs exactly there (Issue Documentation Impact).
- Sentence content: state (a) `DocumentManager`'s decision carries the staleness verdict computed from the same stored read, (b) `RagIngester` uses it to skip stale replace candidates before paying the embedding step, and (c) `TransactionManager.commit`'s `is_stale_incoming()` guard remains the authority when the stored row changes between the decision and the commit (Plan REQ-002 wording; optimization, not replacement).
- Name only public contracts already named in this section (`DocumentManager`, `RagIngester`, `TransactionManager.commit`, `is_stale_incoming()`) — no internal helper names.

## Alternatives considered
- A new 4.9.x subsection for the pre-check: rejected — one sentence keeps the guard and its optimization adjacent in the paragraph that already explains both sides.

## Implementation
### Target file
`docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`

### Procedure
- After the sentence ending "every decision call reads the row at most once." (`:31`), append one sentence covering the three content points of the Design decisions.
- No other edits; 4.9.1 (edge cases and error handling) stays untouched — the carried verdict follows the same validation contract already described there.

### Method
- Single-sentence insertion; no re-explanation of the guard rule.

### Details
- Wording must not suggest the guard can be removed: the sentence names the pre-check as the optimization and the guard as the authority (Plan Out-of-Scope "it is an optimization only").

### Companion test files
- None: the row's Related Tests entry is N/A (no test for docs prose).

## Compatibility considerations
- Validate after the row 1 and row 2 code documents land in the same implementation pass (docs-consistency compares stated behavior against the code).

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (fast mode selects the applicable docs checkers; Plan Validation plan).
- Manual review against the 4.9 section (Plan Validation plan).

## Completion criteria
- AC-4 half: the 4.9 section states the pre-check ordering and the race window; docs checkers report Pass.

## Out of Scope
- The code changes (rows 1-2 documents); 4.9.1 wording; `rag_02_04` (other Plans).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the pre-check ordering sentence in section 4.9 | Completed | 20261223-082341 | 20261223-082341 | Pre-check ordering sentence appended to the 4.9 lead paragraph after the single-read sentence. |
| 2 | Run the documentation checkers via `uv run python tools/run_validation_gates.py` | Completed | 20261223-082341 | 20261223-082341 | run_validation_gates fast mode Pass (docs content policy, docs quality, consistency domain checks). |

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
- **Requirement ID**: `REQ-002` (pre-check ordering and race window documented)
- **Source issue**: `issues/done/20261221-043853_ingestrev004_embed-cost-before-stale.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-182335_ingestrev004_embed-cost-before-stale.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-205448
- **Related target files**: `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
