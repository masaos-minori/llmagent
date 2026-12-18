## Goal

State in `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` that the strict reader is the only place the chunk-field rules are enforced and downstream stages trust the returned `ChunkDocument` (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the page changed since the evidence revision `632771286` only in an unrelated `ingester.toml`/`crawler.toml` wording fix in section 5.1 (checked with `git diff`); the row's claim holds — section 8.1 describes `read_chunk_json` and the envelope validation (`:64-76`) and the page carries no trust rule for downstream stages today.
- Section 8.1 "Pipeline Utils Readers" (`:64-76`) is the page's reader description: the paragraph at `:72-76` already frames the reader boundary in the type system, so the trust sentence belongs next to it (re-anchor by paragraph text).
- The plan's read-back docs need no edit: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` already states the read-time rejection and lists only producible reasons, and `docs/21_rag/rag_05_04-error-handling-reference.md` carries no missing-url implication (plan Documentation Impact, Issue premise recorded as not holding).

## Design decisions
- One sentence (REQ-007): the strict reader is the only place the chunk-field rules are enforced; grouping, routing and embedding trust the returned `ChunkDocument` instead of re-checking it. Intent-level wording; no line numbers, no signatures (docs content policy).
- The sentence states the trust direction only; it does not restate the individual field rules (the page's existing overview already names the validators).

## Alternatives considered
- Adding per-field guarantees to the page: rejected — the plan's Documentation Impact scope is "one sentence", and duplicating the validator rules in prose creates the drift the Plan's Problem section warns about.

## Implementation
### Target file
`docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Procedure
- Add the trust sentence at the end of the `read_chunk_json` paragraph in section 8.1; leave sections 5-7, the Keywords list and the front matter untouched.

### Method
- Plan Phase 4, after the code phases describe their final state; run the docs gates.

### Details
- Read back (no edit) `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` and `docs/21_rag/rag_05_04-error-handling-reference.md` to confirm neither gained a missing-url `validation_failed` claim, and record the confirmation (plan Documentation Impact).

## Compatibility considerations
- Cross-batch: the ingestrev001 batch `20261218-101924` (its `rag_02_07` row) and the ingestrev004 batch `20261218-110544` touch other paragraphs of this page; compatible in any landing order.
- `AC-6`: docs gates pass; the page reads as intent-level.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Pass (AC-6) |
| Read-back | reference docs unchanged | `git diff --name-only` after the phase | Neither `rag_02_04` nor `rag_05_04` modified |

## Completion criteria
- The page states that the strict reader is the only place the chunk-field rules are enforced and that downstream stages trust the returned `ChunkDocument`, with the two reference docs confirmed unchanged (REQ-007, AC-6).

## Out of Scope
- The reader implementation and its validators (unchanged); `rag_02_04` and `rag_05_04` content; every business rule about when each rejection happens.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-122647 | 20261218-122647 | Files: docs/21_rag/rag_02_07_ingestion_pipeline-utils.md; stale check clean; 3a: anchors verified |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-122647 | 20261218-122647 |  |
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
- **Requirement ID**: `REQ-007` (the reader-is-the-boundary trust sentence)
- **Source issue**: issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180645_ingestrev008_unreachable-defensive-paths.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120233
- **Related target files**: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`
