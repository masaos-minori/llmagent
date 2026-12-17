## Goal
- Make the two policy bullets state the rule the code enforces: the Redirect Handling bullet (REQ-006, documentation alignment) and the Robots.txt Policy bullet (REQ-004, non-vacuous robots gate as documented).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Cross-plan overlaps on this page are compatible (plan Assumptions): crawlrev004 edits the depth-phrasing bullets, crawlrev006 the Conditional GET bullet, crawlrev010 the hop constant name in the robots bullet, crawlrev013 the request-boundary sentence; this document edits only the Redirect Handling and Robots.txt Policy bullets, and line numbers shift once the siblings land, so regions are re-located by content.
- The Address Policy bullet at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91` must not be weakened; it is not edited.

## Design decisions
- The Redirect Handling bullet already states cross-origin hops are refused when `skip_external` is on; it stays the reference, and the code is brought in line with it by row 3, so the bullet is clarified rather than reversed.

## Alternatives considered
- N/A: the Plan fixes the wording to the implemented rule; the flag-off reading is recorded in the Plan's Unknowns as the alternative that was not taken.

## Implementation
### Target file
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Procedure
- Rewrite the Redirect Handling bullet at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:92` so the refused-hop wording matches the rule row 3 implements and each refusal reason names the refused rule.
- Rewrite the Robots.txt Policy bullet at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90` to state which host's `robots.txt` is fetched before a hop: the hop host's parser is loaded before `is_allowed` is consulted for a hop whose host differs from the origin host.

### Method
- Keep one claim per sentence; state that a refused hop issues no request, persists nothing, and enqueues nothing.

### Details
- Test names must read consistently with the doc (AC-3); the log level and log-file routing do not change (`docs/21_rag/rag_05_03-logging.md`).

## Compatibility considerations
- N/A: documentation only; no code claim is contradicted after row 3 lands.

## Security considerations
- N/A: the documentation records the existing fail-closed boundary; the fail-closed ADR-level statement at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91` is not touched.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain rag` per `rules/tool-gates.md`.
- Read-back: `rg -n "cross-origin" docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` matches the implemented rule and the test names.

## Completion criteria
- The two bullets state the implemented rule, name the hop-host robots fetch, and the docs checkers pass; no doc statement contradicts the code after row 3 lands.

## Out of Scope
- The Address Policy bullet at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91`; the error-handling reference (no per-refusal log-class table exists there, confirmed in the Plan cycle); sections owned by sibling Plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the Redirect Handling and Robots.txt Policy bullets | Completed | 20261217-105200 | 20261217-105200 | Files: ; Step 2 checks clean (stale/freshness); edit applied, matches implemented rule (row 3 landed before docs edit) Files: docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261217-110900 | 20261217-110900 | checkers pass; read-back rg matches implemented rule (cross-origin gate in comment/clause, refusal reasons named, hop-host parser load sentence added) |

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
- **Requirement ID**: `REQ-006` (documentation states the flag's real scope), `REQ-001` (stated rule matches the code), `REQ-004` (hop-host robots coverage)
- **Source issue**: issues/done/20261214-221001_crawlrev001_cross-host-hop-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-231242_crawlrev001_cross-host-hop-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-210053
- **Related target files**: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
