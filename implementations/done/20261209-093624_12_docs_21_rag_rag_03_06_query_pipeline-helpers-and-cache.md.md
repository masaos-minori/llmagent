## Goal

State the rerank parse contract change in the helpers document and qualify the formatting-site
sanitization claim as risk reduction (REQ-007, AC-5).

## Scope
**Release unit**: rerank validation contract with its docs and tests

## Assumptions

- `:62` lists `RagLLM`'s methods and the `get_embedding` response contract; it does not currently state the
  parse fallback, so the parse-contract sentence is an addition.
- `:64` pins the query-time formatting-site sanitization invariant; the change qualifies it as risk
  reduction rather than rewriting the invariant.

## Design decisions

- Add one sentence after the method list at `:62`: `cross_encoder_rerank` accepts only a complete,
  per-candidate score map, and an incomplete, duplicate, non-numeric, or out-of-range map raises
  `RagRerankError` instead of producing a defaulted ranking.
- At `:64`, change the wording to say the formatting-site sanitization reduces the risk that retrieved
  content can close or reopen the context block, and note that the audit trail now reports named
  categories and counts.

## Alternatives considered

- Remove the `:64` invariant sentence: rejected, it is the pinned claim the plan verifies against
  `scripts/rag/llm_client.py` and remains true.

## Implementation

### Target file
`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`

### Procedure

Add the parse-contract sentence to the `7.3 RagLLM` paragraph at `:62`, and add one risk-reduction clause
to the sanitization-invariant paragraph at `:64`.

### Method

Documentation-only change; keep the existing sentence structure and the cross-reference to
`rag_05_04-error-handling-reference.md`.

### Details

- Do not restate the rejection-class list in full here; name the classes and point to
  `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` (plan row 11) for the stage-level behavior.
- Do not change the `get_embedding` response contract text at `:62`; that row is another plan's scope
  (`plans/20261207-065349_ragrem009_rag-embedding-validation.md`).

## Compatibility considerations

- `docs/00_index.md` gains the task mapping row for this document through plan row 15; `:64` is the claim
  that row maps.

## Security considerations

- The wording must stay framed as risk reduction; no claim that sanitization makes retrieved content
  trustworthy.

## Rollback considerations

- Reverting this document re-creates the mismatch with the implemented parse contract; revert with the
  release unit.

## Validation plan

- Run `uv run python tools/detect_stale_references.py` on the changed document and the docs consistency
  gates per `rules/toolchain.md`.

## Completion criteria

- The reader can determine from `:62` that a partial or malformed score map cannot produce a ranking, and
  from `:64` that the formatting-site sanitization is a risk-reduction control with a named-category audit
  trail.

## Out of Scope

- The `get_embedding` element-validation wording (`plans/20261207-065349_ragrem009_rag-embedding-validation.md`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-110211 | 20261209-110211 | Plan step 4, table row 12. Added the all-or-nothing parse contract sentence and the risk-reduction qualification to the sanitization invariant paragraph. Files: docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md. |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: documentation row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261209-110211 | 20261209-110211 | docs consistency gates pass; citation checker clean. `get_embedding` wording left unchanged as recorded in Out of scope. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261209-110211 | 20261209-110211 | This document is the target; the sanitization paragraph is stated as risk reduction at the formatting site. |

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
- **Requirement ID**: `REQ-007` (documentation states the rerank validation contract and the risk-reduction wording)
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-203143_ragrem005_rag-rerank-context-trust.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093624
- **Related target files**: `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`
