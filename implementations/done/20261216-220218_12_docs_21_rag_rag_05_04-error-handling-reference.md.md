## Goal
- Extend the Crawler configuration-error paragraph from presence-only to presence-and-range (REQ-005, REQ-007).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- The paragraph at `docs/21_rag/rag_05_04-error-handling-reference.md:26-30` currently states that the constructor validates key presence only, which is the claim the change extends.
- Cross-plan overlap on this page is compatible (plan Assumptions): the three other Frozen plans edit the RagPipeline error table (`:132-140`) and the retrieval-leg rows (`:138`, `:101-105`), none of which states a crawler rule. Recorded line numbers shift once those plans land, so regions are re-located by content.
- `docs/00_index.md` names this page for RAG error handling, so the documentation gate applies.

## Design decisions
- The paragraph states that the constructor validates the values in the shared minimum set as well as key presence, and keeps the single `ValueError` shape that names every problem.

## Alternatives considered
- Adding a new paragraph for the range error; rejected, the existing paragraph already documents the error class, and a second paragraph would state the same shape twice.

## Implementation
### Target file
`docs/21_rag/rag_05_04-error-handling-reference.md`

### Procedure
- Rewrite the Crawler configuration-error paragraph (`docs/21_rag/rag_05_04-error-handling-reference.md:26-30`) so it says the constructor validates the values in the shared minimum set, not only key presence.

### Method
- Keep the sentence about optional keys, which stays true: an optional key is still not reported when absent.

### Details
- The error text order the code produces is missing keys first, then validator errors; the paragraph must not claim a separate error for each.

## Compatibility considerations
- `tests/rag/ingestion/test_crawler_config_validation.py`'s new case is the code side of this claim (row 6), so the read-back compares this paragraph with that case.
- No other row on this page changes.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` after `git add -N` on this file, per `rules/tool-gates.md`.
- Read-back against `scripts/rag/ingestion/crawler.py` and row 6's case (AC-6).

## Completion criteria
- The paragraph states presence-and-range validation for the crawl path, names no second error class, and agrees with the code and the new case.

## Out of Scope
- The RagPipeline error table and retrieval-leg rows other plans own; the validator implementation (row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the Crawler configuration-error paragraph | Completed | — | — | Verification findings: the paragraph cite :26-30 is :26-31 at HEAD, content match. Applied: the paragraph says the constructor validates the values in the shared numeric minimum set as well as key presence, and that one ValueError names every problem with the missing-key list first then the range errors, which is the order the code produces; the optional-key sentence is kept and now reads as the missing-key part of the error |
| 2 | Read back the page against the code and run the documentation gates (`rules/tool-gates.md`) | Completed | — | — | Read back against row 3's implementation and row 6's case, the code side of the claim: the case passes and the error names the key. Gates pass. No other row on this page changed |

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
- **Requirement ID**: `REQ-005` (the rule executed at construction), `REQ-007` (documentation records the rejected value)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `docs/21_rag/rag_05_04-error-handling-reference.md`
