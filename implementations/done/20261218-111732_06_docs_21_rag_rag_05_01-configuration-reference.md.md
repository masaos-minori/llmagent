## Goal

Record the `embed_workers` read path and the open default-vs-configured value decision in `docs/21_rag/rag_05_01-configuration-reference.md` (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the page is unchanged since the evidence revision `632771286`; the bullet at `:55` lists `embed_workers` among the ingestion keys ("...the embedding thread count (`embed_workers`); `embed_retry` and `embed_workers` are ingestion-dict keys with no query-side DTO field") and states no owner or default-mismatch fact — exactly as the plan's row claims. `config/ingester.toml` carries `embed_workers = 1` at `:54` and the code default in `scripts/rag/ingestion/ingester.py` is `4` (`:171`); neither value is edited by this plan (`UNK-05`, out of scope by the Issue's constraint).
- The sentence lands after the production changes (plan Phase 3 follows Phase 2), so "read once" is true at the documented state.

## Design decisions
- Append one sentence to the `:55` bullet: `embed_workers` is read once, by the parallel-execution owner (`ChunkFactory`); the code default differs from the configured value pending the value decision — the plan's wording, kept value-free (no numbers, so the sentence stays true whichever way the value decision lands).
- Intent-level wording; no line numbers (docs content policy).

## Alternatives considered
- Recording the concrete values (1 vs 4): rejected — `UNK-05` is open; pinning the numbers in docs would make the page stale the moment the owner decides.

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
- Append the sentence per Design decisions to the bullet listing `embed_workers` (`:55` area, re-anchor by bullet text); no other key description changes and `config/ingester.toml` is not edited.

### Method
- Plan Phase 3.

### Details
- The owner naming matches `rag_02_04`'s parallel-embedding bullet (seq 04) so the two pages name the same class.

## Compatibility considerations
- AC-6 readback: the page reads intent-level; docs gates pass. No other open procedure edits `rag_05_01` (re-verified against the open batches `20261218-101924`, `20261218-103626`, `20261218-104852`, `20261218-110544`).

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_05_01-configuration-reference.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_05_01-configuration-reference.md` | Pass (AC-6) |

## Completion criteria
- The page states that `embed_workers` is read once by the parallel-execution owner and that the code default differs from the configured value pending the value decision (REQ-007, AC-6).

## Out of Scope
- The production changes (seq 01/02); the tests (seq 03); the pipeline and error pages (seq 04/05); `config/ingester.toml` and any value change (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation update |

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
- **Requirement ID**: `REQ-007` (docs: single read path and the open value decision)
- **Source issue**: issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180140_ingestrev005_embedding-service-dead-workers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-111732
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
