## Goal
- Rename the module-level `refine_context` to `refine_reranked_chunks` (new) in `scripts/rag/pipeline_refiner.py`, make `max_tokens`, `per_chunk_chars`, and `timeout` required keyword-only arguments, delete the `30.0` fallback, and update the `Args` and `See Also` docstring entries (REQ-005, REQ-006).

## Scope
**Release unit**: refiner function rename and budget-default removal

## Assumptions
- Verified at HEAD 146f02001: `:34` is `async def refine_context(` with the keyword-only marker `*` at `:39` and the defaults `max_tokens: int = 2048`, `per_chunk_chars: int = 512`, `timeout: float | None = None` at `:40-42`; the `Args` entries stating "(default: 2048)", "(default: 512)", and "None uses a 30.0s default" sit at `:87-89`; `:99` is `effective_timeout: float = timeout if timeout is not None else 30.0`; `:96-97` is the `See Also: augment: Complete fallback chain including raw-chunk formatting.` block; `:110` is `audit = sanitize_document_full(refined)`; `:118` is the wrap `f"{RAG_BLOCK_START}\n{audit.text}\n{RAG_BLOCK_END}"`; `:121-125` is the `refiner_returned_empty` / `refiner_exception:` mapping. All match the Plan's recorded evidence exactly.
- The `RefineResult` docstring at `:26` reads "Result of a refine_context() call." - the Plan does not list it, but the line names the module function this document renames, so it is updated to the new name as a derived detail; the `llm.refine_context(` method call at `:102-108` is a reference to `RagLLM.refine_context` and stays byte-identical (REQ-010, AC-2 names exactly one `def refine_context`).
- The rename and the budget signature change land in the same commit as the consumer updates (seq 02 import/call, seq 04 seven calls, seq 05 patch string) per the Plan's Release unit; a partial landing leaves a dangling identifier or a `TypeError`.

## Design decisions
- Keep both layers and rename only the policy-layer function to `refine_reranked_chunks` (new) (Plan Design decision 1/2): the name states what this layer owns - the reranked hit list, the fallback contract, and the marker wrap - and it keeps `scripts/rag/llm_client.py` byte-identical, clearing the file for the sibling Plan's edits.
- Replace the defaults with required keyword-only arguments rather than documenting overrides or reading `RagConfig` in the wrapper (Plan Design decision 3): budgets then come from `RagConfig` only.

## Alternatives considered
- Collapsing the module into `AugmentRefiner.run_refiner` (the Issue's Option A) - rejected by the Plan: module merges belong to the piprev013 review unit and the collapse would move `sanitize_document_full` and the marker imports in the same commit.
- Renaming `RagLLM.refine_context` instead - rejected by the Plan: the Issue's Constraint forbids editing `scripts/rag/llm_client.py:238-254` while the piprev002 Plan converts `:249-251`.

## Implementation
### Target file
`scripts/rag/pipeline_refiner.py`

### Procedure
1. Rename `refine_context` at `:34` to `refine_reranked_chunks` (new) and update the `RefineResult` docstring mention at `:26`.
2. Change `:40-42` to required keyword-only `max_tokens: int`, `per_chunk_chars: int`, `timeout: float` (no defaults), and delete the fallback line at `:99`, using `timeout` directly in the `:102-108` call.
3. Rewrite the `Args` entries at `:87-89` so they state the semantics without any default wording (for example "Maximum tokens in the refined output; supplied by the caller from `RagConfig`").
4. Keep `See Also` at `:96-97`, the `RefineResult` dataclass at `:24-31`, both reason strings, the audit-and-wrap step at `:110-116` and `:118`, and the exception mapping at `:121-125` byte-identical (REQ-010, AC-5).

### Method
- One rename commit covering the whole rename surface (this file plus seq 02/04/05 consumers), then the signature change in the same commit as seq 04's call-site updates (Plan Release unit 2).

### Details
- The module docstring and imports stay; `httpx` is still imported at `:15` and used by the exception mapping.
- `tools/check_docstrings.py` holds this file to the clean standard (`tools/check_docstrings_baseline.txt` has no `rag/pipeline_refiner.py` row), so the renamed function must keep a complete docstring after the `Args` rewrite.

## Compatibility considerations
- The only production caller is `scripts/rag/augment.py:91` (seq 02), which already passes all three budgets at `:96-98`, so production behavior is unchanged; the seven calls in `tests/rag/test_pipeline_refiner_fallback.py` (seq 04) and the patch string in `tests/rag/test_pipeline_refiner_fallback_counters.py` (seq 05) land in the same commit.
- `lint-imports` contracts do not change: one imported symbol name changes on the existing `rag.augment` -> `rag.pipeline_refiner` edge.

## Security considerations
- N/A: no change to the sanitize-and-wrap behavior (`sanitize_document_full` audit, marker wrap) that this file owns; AC-5 pins it.

## Rollback considerations
- One rename commit restores the old name and the three defaults with no data or config migration (Plan Design decision 1 reversibility); the new pass-through test in seq 04 stays valid either way.

## Validation plan
- `rg -n "def refine_context" scripts/rag`: exactly one match (`scripts/rag/llm_client.py:238`) (AC-2).
- `rg -n "= 2048|= 512" scripts/rag/pipeline_refiner.py` and `rg -n "2048" scripts config`: no match (AC-3).
- `uv run pytest tests/rag/test_pipeline_refiner_fallback.py -q`: passes with the explicit budgets from seq 04.
- `uv run python tools/check_docstrings.py`: no new violation.
- Executed 2026-12-16: all checks green. The `See Also` text at `:96-97` names the `augment` module, not the renamed function, so REQ-005's "update" resolves to a verified no-textual-change; the `RefineResult` docstring line was updated to the new name as the Assumptions-derived detail.

## Completion criteria
- The file defines `refine_reranked_chunks` (new) with three required budgets, no `2048`/`512`/`30.0` literals, unchanged failure contract and wrap, and a complete docstring (REQ-005, REQ-006, REQ-010; AC-2, AC-3).

## Out of Scope
- Renaming `RagLLM.refine_context` or any edit to `scripts/rag/llm_client.py` (REQ-010); the consumer updates (seq 02, 04, 05); the docs pages (seq 08-09); the MCP-layer 512/300/30.0 copies.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the function and make the budgets required with the docstring rewrite (Plan Phase 4-5) | Completed | 2026-12-16 | 2026-12-16 | REQ-005, REQ-006; same commit as seq 02/04/05 consumer updates |
| 2 | Run the rename-parity and dead-default checks plus `tests/rag/test_pipeline_refiner_fallback.py` (Plan Phase 5) | Completed | 2026-12-16 | 2026-12-16 | AC-2, AC-3 |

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
- **Requirement ID**: REQ-005, REQ-006, REQ-010
- **Source issue**: issues/20261214-204003_piprev003_refiner-concern-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-075115_piprev003_refiner-concern-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-215813
- **Related target files**: `scripts/rag/pipeline_refiner.py`
