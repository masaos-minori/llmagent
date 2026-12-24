## Goal
Make the overview state the splitter's current skip rule (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the change to `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`.
- Out of scope: see Out of Scope.

## Assumptions
- The splitter passes the registered directory to the generation check (line 303 of `scripts/rag/ingestion/chunk_splitter.py`).

## Design decisions
- Keep the sentence that crawl JSON files are never deleted; replace the rest of the paragraph.
- Link to `rag_02_03` for the detailed rule instead of copying it.

## Alternatives considered
N/A: small wording or removal change

## Implementation
### Target file
`docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`

### Procedure
Edit the paragraph at line 39 only.

### Method
Replace text.

### Details
New paragraph: "Crawl JSON files are never deleted. A later `chunk_splitter.py` run without `--force` skips a source whose active generation is complete, with each chunk file in `chunk/` or, after ingestion, in `registered/`. Use `--force` to regenerate chunks. See [rag_02_03_ingestion_pipeline-chunksplitter.md](rag_02_03_ingestion_pipeline-chunksplitter.md) for the full rule."

## Compatibility considerations
N/A: no runtime behavior changes

## Security considerations
N/A: no security-relevant behavior

## Rollback considerations
N/A: revert the commit

## Validation plan
- `rg -n "re-chunks already ingested" docs/21_rag` returns no match.
- `uv run python tools/run_validation_gates.py` passes.
- The text agrees with `docs/21_rag/rag_05_02-execution-guide.md`.

## Completion criteria
- The overview states the skip rule and the `--force` requirement.

## Out of Scope
- Splitter and ingester behavior.
- Other documents.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261224-161651 | 20261224-161712 | Files: docs/21_rag/rag_02_01_ingestion_pipeline-overview.md |
| 2 | Run the validation in Validation plan | Completed | 20261224-161712 | 20261224-161712 | N/A: documentation-only change; run_validation_gates.py passed; agrees with rag_05_02; stale detection clean |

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
- **Requirement ID**: `REQ-001`, `REQ-002`: state the current skip rule without repeating the validation rules.
- **Source issue**: issues/20261224-154125_ragdoc001_rag-overview-rechunk-statement.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-155149_ragdoc001_rag-overview-rechunk-statement.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-160638
- **Related target files**: `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`
