## Goal

Record the no-content outcome in the RagIngester table of `docs/21_rag/rag_05_04-error-handling-reference.md` (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 (implementation pass): the page changed since the evidence revision `632771286` (earlier batches added rows elsewhere). Re-anchored live: the `RagIngester` table (`## RagIngester` at `:126`-`:134` area) carries "Embedding API failure" at `:130` and "Retry limit reached (single chunk)" at `:131`, and still has no no-content row — exactly as the plan's row claims.
- Superseded record — Re-verified 20261218 at the planning pass: the page was unchanged since the evidence revision `632771286`; the `RagIngester` table (`## RagIngester`, `:126`-`:133` area, columns `Error | Action`) lists the embedding rows "Embedding API failure" (retry with exponential backoff up to `embed_retry`) and "Retry limit reached (single chunk)" (`WARNING`; skip chunk; continue), and carries no no-content row — exactly as the plan's row claims.
- The row lands after the production change (plan Phase 3 follows Phase 2), so the documented behavior exists in code.

## Design decisions
- Add one table row after the "Retry limit reached (single chunk)" row: a whitespace-only chunk content — no embed request is attempted; `WARNING`; skip chunk; the file is routed as a validation failure and is not counted in the embedding-failure totals. This is the vocabulary decision of `UNK-02` (taken) expressed at the operator level (plan Documentation Impact).
- Intent-level wording; no line numbers, no function names in the table (matching the existing rows' style).

## Alternatives considered
- Extending the existing "Embedding API failure" row with a caveat: rejected — the whole point of the change is that the no-content case is a different outcome; one row per outcome is this table's existing convention.

## Implementation
### Target file
`docs/21_rag/rag_05_04-error-handling-reference.md`

### Procedure
- Insert the new row after the "Retry limit reached (single chunk)" row (`:128` area, re-anchor by row text); do not edit the embedding-retry rows or any other table.

### Method
- Plan Phase 3.

### Details
- The row names the observable actions (no request, `WARNING`, skip, validation-failure routing), not the internal call chain; the page-level counterpart sentence lives in `rag_02_04` section `4.4` (seq 04).

## Compatibility considerations
- AC-6 readback: the page reads intent-level; docs gates pass. No other open procedure edits `rag_05_04` (re-verified against the open batches `20261218-101924`, `20261218-103626`, `20261218-104852`, `20261218-110544`).

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_05_04-error-handling-reference.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_05_04-error-handling-reference.md` | Pass (AC-6) |

## Completion criteria
- The RagIngester table records the whitespace-only content outcome as a validation failure with no request, distinct from the embedding-failure rows (REQ-007, AC-6).

## Out of Scope
- The production changes (seq 01/02); the tests (seq 03); the pipeline page (seq 04); the config page (seq 06).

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
- **Requirement ID**: `REQ-007` (docs: no-content reason recorded in the RagIngester table)
- **Source issue**: issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180140_ingestrev005_embedding-service-dead-workers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-111732
- **Related target files**: `docs/21_rag/rag_05_04-error-handling-reference.md`
