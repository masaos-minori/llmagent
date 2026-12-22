## Goal
- Replace the freshness sentence in the "Redirect Handling" bullet so the doc names the resolved final URL as the lookup key, matching the per-hop re-lookup behavior (REQ-005, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — the cited sentence at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:99` was verified unchanged at revision ce4c9bee2aba.
- Cross-plan overlap judgment (`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` shared with the crawlrev001 and crawlrev005 Frozen Plans): compatible. The crawlrev001 doc procedure (`implementations/20261222-194245_03_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md`) appends a refusal-reason sentence to the same bullet; this document replaces the freshness sentence later in the same bullet (`...persists nothing, and enqueues nothing. An accepted page is persisted under its final URL and marked visited, so a redirected page is looked up under the requested URL on the next run and re-fetched by the freshness check.`); crawlrev005 edits the Local File Injection section. No shared sentence.

## Design decisions
- Rewrite the existing sentence in place rather than add a new one: the sentence today states the defect ("looked up under the requested URL on the next run"), so the fix is to make the same sentence state the corrected identity rule.

## Alternatives considered
- N/A: docs-only one-sentence change.

## Implementation
### Target file
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Procedure
- In the "Redirect Handling" bullet (`:99`), replace "so a redirected page is looked up under the requested URL on the next run and re-fetched by the freshness check" with a sentence stating: the freshness lookup keys on the resolved final URL — each hop re-looks up the target's own validators, so a redirected page is requested conditionally under its final URL on the next run.

### Method
- One sentence, same bullet, existing tone; keep the surrounding sentences (persist-under-final-URL clause, rebinding clause) unchanged.

### Details
- Wording must match the implemented behavior: the queue URL keeps its pre-fetch lookup and each accepted hop re-looks up the hop target before the request.

## Compatibility considerations
- The docs-consistency gate compares doc claims against code: validate this document only after the sibling code documents (http_fetcher, orchestrator) land in the same implementation pass.
- Sentence-level interplay with the crawlrev001 doc procedure: apply that document's append first if both are unapplied; this replacement anchors on the freshness sentence, which that document does not touch.

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (fast mode selects the docs-consistency checker for the changed `docs/` file); the "Redirect Handling" bullet renders with the corrected sentence.

## Completion criteria
- The "Redirect Handling" bullet names the resolved final URL as the freshness lookup key in one sentence (AC-3) and the docs-consistency gate reports Pass.

## Out of Scope
- The refusal-reason inventory sentence in the same bullet (crawlrev001 doc procedure); the Local File Injection section (crawlrev005 Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the freshness sentence in the Redirect Handling bullet | Completed | — | 20261222-223600 | Changed files: docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md; sibling code documents landed in this batch; the crawlrev001 append to the same bullet was applied first as the procedure prescribes, so the freshness sentence anchor is intact freshness clause replaced in place: the sentence now states the queue URL keeps its pre-fetch lookup and each accepted hop re-looks up the hop target's own validators, so a redirected page is requested conditionally under its final URL on the next run; surrounding persist-under-final-URL and rebinding clauses unchanged |
| 2 | Run the documentation checkers via `uv run python tools/run_validation_gates.py` | Completed | — | 20261222-223640 | Validate after the sibling code documents land docs gates Pass (quality, content policy --strict, consistency --domain rag, structure, japanese, frontmatter, known-deviation sync); replacement recorded after the Step 1 note was written, so the note order is In Progress then Completed with the sentence landing between them; validates the per-hop re-lookup behavior implemented by the sibling code documents in this batch |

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
- **Requirement ID**: `REQ-005` (doc names the resolved final URL as the lookup key)
- **Source issue**: `issues/done/20261221-045556_crawlrev002_conditional-lookup-final-url.md` (archived after generation; content identical to the cited revision)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-185256_crawlrev002_conditional-lookup-final-url.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-194921
- **Related target files**: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
