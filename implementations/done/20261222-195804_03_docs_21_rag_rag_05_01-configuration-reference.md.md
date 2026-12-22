## Goal
- Rewrite the `max_body_bytes` bullet so it states the enforced download-time guarantee (abort once the running byte total passes the bound), replacing the parse-bound-only wording (REQ-005, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: shared with the sibling document of this Plan — the cited bullet at `docs/21_rag/rag_05_01-configuration-reference.md:35` was verified unchanged at revision ce4c9bee2aba ("A response above the bound is refused before any parse call").
- Cross-plan overlap: no other Frozen Plan targets `rag_05_01-configuration-reference.md` (`check_plan_target_overlaps.py` reports none for this file).

## Design decisions
- Rewrite the existing guarantee sentence in place, keeping the bullet's remaining clauses (default value, content-type gate pairing, link to the crawler pipeline doc) unchanged.

## Alternatives considered
- N/A: docs-only one-sentence rewrite.

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
- In the `max_body_bytes` bullet (`:35`), replace "A response above the bound is refused before any parse call" with wording that names the download-time enforcement: the body is read incrementally and the fetch is aborted as soon as the running total exceeds the bound; an over-cap `Content-Length` closes the response before its body is read (REQ-005).

### Method
- One-sentence rewrite inside the existing bullet; keep the "refused" outcome and the content-type gate clause intact.

### Details
- Wording must match the implemented behavior of the sibling document (streaming send, bounded read, per-hop close); do not name private method names in the config reference.

## Compatibility considerations
- Validate only after the sibling code document lands in the same implementation pass — the docs-consistency gate compares this claim against the code.

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (fast mode selects the docs-consistency checker for the changed `docs/` file).

## Completion criteria
- The `max_body_bytes` bullet names the download-time guarantee in its wording (AC-4) and the docs-consistency gate reports Pass.

## Out of Scope
- The crawler-pipeline doc's body-size description beyond what the docs-consistency gate flags (not a target row of this Plan); `max_body_bytes` value tuning.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the max_body_bytes guarantee sentence | Completed | 20261222-233600 | 20261222-233800 | citation verified against current source at :35 (wording unchanged at the cited revision); guarantee sentence rewritten in place with the download-time enforcement, remaining clauses kept intact; no private method names |
| 2 | Run the documentation checkers via `uv run python tools/run_validation_gates.py` | Completed | — | 20261222-234000 | Validate after the sibling code document lands sibling code document landed before validation; fast gates Pass, check_docs_consistency --domain rag reports no issues |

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
- **Requirement ID**: `REQ-005` (config reference states the download-time guarantee)
- **Source issue**: `issues/done/20261221-045558_crawlrev004_post-download-body-cap.md` (archived after generation; content identical to the cited revision)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-190401_crawlrev004_post-download-body-cap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-195804
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`, `scripts/rag/ingestion/http_fetcher.py`
