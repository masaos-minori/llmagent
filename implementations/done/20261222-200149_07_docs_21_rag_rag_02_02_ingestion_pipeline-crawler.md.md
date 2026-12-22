## Goal
- State the shared predicate, extractor, and builder at the Local File Injection section of `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, replacing the producer-wording sentence that describes the `file://{absolute_path}` literal (REQ-006, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — the producer wording at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:105` ("The URL is stored as `file://{absolute_path}`.") verified unchanged at revision ce4c9bee2aba.
- Cross-plan overlap judgment (`rag_02_02` shared with the crawlrev001 and crawlrev002 doc procedures, already generated in this batch): compatible — those edit the "Redirect Handling" bullet (`:99`); this document edits the Local File Injection section (`:105`). No shared sentence.
- 20261223 adversarial re-verification: the producer sentence is still at `:105` (the freshness tool flagged the file as changed; the change is the Redirect Handling bullet `:99` from the crawlrev001/002 doc procedures, confirmed in a different section, no shared sentence — judgment holds).

## Design decisions
- Replace the storage sentence in place and add one clause naming the dispatch/validation consumers, keeping the bullet's mtime/etag and payload claims intact.

## Alternatives considered
- N/A: docs-only wording change scoped to one section.

## Implementation
### Target file
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Procedure
- In the Local File Injection section at `:105`, replace "The URL is stored as `file://{absolute_path}`." with wording naming the shared builder (file URLs are produced by the shared builder in `rag/utils.py`, which resolves the path and applies the single `file://` prefix) and state that dispatch uses the shared predicate plus the shared extractor (path decoded, authority empty or localhost, otherwise refused).

### Method
- Two sentences max in the existing paragraph; do not restate the extractor's full decision table (that lives in the shared-utilities doc, sibling row).

### Details
- Wording must match the implemented behavior of the sibling code documents; name functions descriptively (the docs-consistency gate is wording-tolerant, the shared-utilities doc carries the names).

## Compatibility considerations
- Validate only after the sibling code documents land (the gate compares doc claims against code); the Redirect Handling bullet edits from crawlrev001/002 doc procedures are in a different section.

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (fast mode selects the docs-consistency checker for the changed `docs/` file).

## Completion criteria
- The Local File Injection section describes the single predicate and the extractor/builder (AC-5) and the docs-consistency gate reports Pass.

## Out of Scope
- The Redirect Handling bullet (crawlrev001/crawlrev002 doc procedures); the shared-utilities predicate bullet (sibling row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the Local File Injection producer/dispatch wording | Completed | 20261223 | 20261223 | Producer sentence replaced at `:105`; dispatch clause names the shared predicate + extractor |
| 2 | Run the documentation checkers via `uv run python tools/run_validation_gates.py` | Completed | 20261223 | 20261223 | Fast gates Pass; `check_docs_consistency.py --domain rag` Pass (20261223), claims match the landed sibling code |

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
- **Requirement ID**: `REQ-006` (crawler doc names predicate/extractor/builder)
- **Source issue**: `issues/done/20261221-045559_crawlrev005_file-url-predicate-residue.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-200149
- **Related target files**: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
