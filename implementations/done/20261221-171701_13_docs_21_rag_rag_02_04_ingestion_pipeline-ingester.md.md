## Goal
State both accepted embed response shapes in the embedding request contract (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit
- Only the `Response:` sentence near line 98 changes.

## Assumptions
- Evidence verified in Step 3a at revision `1277849ec` (`check_evidence_freshness.py`: 0 changed; `check_plan_citations.py --drift`: no drift).
- Overlap with the Plan of id `dbrev006` on `docs/40_shared/shared_01_overview.md` is compatible (recorded in the Plan's Assumptions); this document is unaffected.
- Written after procedures 03 and 05 so the text names the shared normalizer that exists.

## Design decisions
- Keep the sentence structure: the shape first, then the element rules, then the retry outcome.
- Name `scripts/shared/vector_validation.py` (the normalizer and the element rules live there).

## Alternatives considered
N/A: documentation sentence only

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Procedure
1. Replace the leading `Response: {"embedding": [float, ...]}` with a statement that the reply is either the object `{"embedding": [float, ...]}` or a list of exactly one object whose `embedding` is a flat vector or holds exactly one inner vector (the current endpoint returns `[{"index": 0, "embedding": [[float, ...]]}]`); any other shape is a failed attempt, retried and ending as `embedding_failed`.
2. Keep the rest of the paragraph (length, element rules, whitespace-only chunk behavior) unchanged.

### Method
- Edit in place; do not add a heading or move the HTTP code block.

### Details
- State the endpoint shape as observed on 2026-12-21, not as a guarantee.
- Do not paste any vector values.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain rag`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The sentence names both shapes, the current endpoint shape, and the failure rule (AC-8); the documentation checkers pass.

## Out of Scope
- Any code, and `docs/40_shared/shared_01_overview.md` (procedure 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the documentation sentence described in Implementation > Procedure | Completed | 20261221-173728 | 20261221-173728 | Files: docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md. Stale check clean (Step 2). |
| 2 | Run the documentation checkers named in Validation plan | Completed | 20261221-173728 | 20261221-173728 | N/A: documentation row |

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
- **Requirement ID**: `REQ-007` (documentation states both response shapes)
- **Source issue**: issues/20261221-163752_embedresp001_embed-response-shape-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-170445_embedresp001_embed-response-shape-mismatch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-171701
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
