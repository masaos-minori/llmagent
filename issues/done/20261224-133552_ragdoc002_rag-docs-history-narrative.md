# Remove three historical statements from the RAG documents

## Priority
Low

## Summary
Three passages in `docs/21_rag/` describe what was removed or done differently before. Rewrite them as current-state statements.

## Background
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` lines 56 to 57: `The write entry point update() has been retired: freshness now persists only through TransactionManager.commit`. No `def update` exists under `scripts/rag` (`rg -n "def update" scripts/rag` finds nothing).
- `docs/21_rag/rag_04_dto-models-types.md` lines 63 to 65: `hits is list[RagHit]; the HTTP-mode variant of the element type was removed with the removed rag_query_service_url key, which scripts/shared/config_validator.py rejects at config load`. The rejection is a current fact; the removal history is not.
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` line 58: `The three chunkers previously encoded the same min/max/overlap intent with divergent oversized-item, short-tail, and end-of-stream rules; the collaborator keeps one loop ...`.
- `docs/00_governance/governance_01_documentation-policy.md` (Current-Specification-Only Policy; ADR Responsibilities and Historical Content) lists a description of an earlier implementation and a resolved-defect narrative under content to remove.
- The same review found no other history narrative in `docs/21_rag/` (`rg -n -i "removed|retired|no longer|previously|formerly" docs/21_rag` hits were checked one by one; the others are current behavior).
- Adversarial verification (2026-12-24, issue-to-plan): confirmed. The current facts that survive the rewording are true: `ETagManager` in `scripts/rag/ingestion/etag_manager.py` is documented in code as `never writes` and is called from `TransactionManager.commit`; `scripts/shared/config_validator.py` (line 135) rejects `rag_query_service_url` together with three other removed delegation keys (`tests/shared/test_config_validator.py::test_removed_rag_delegation_keys_are_rejected`). No other document cites the three sentences to be removed, and no test reads them (`rg` over `docs`, `tests`, and `tools` for the sentence fragments finds only the documents themselves).

## Problem
Three sentences describe past states instead of the current specification.

## Reason for Change
Low: wording only; the passages are short and accurate as history.

## Implementation Intent
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`: delete the retirement sentence, or restate it as `Freshness persists only through TransactionManager.commit (scripts/rag/ingestion/transaction_commit.py)`.
- `docs/21_rag/rag_04_dto-models-types.md`: keep the current fact: `hits` is `list[RagHit]` and `rag_query_service_url` is rejected at config load by `scripts/shared/config_validator.py`; drop the removal narrative.
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`: state that `accumulate_items` is the single accumulation loop, and that the three paths supply their divergent rules as strategy callbacks; drop `previously`.

## Target Files or Areas
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`
- `docs/21_rag/rag_04_dto-models-types.md`
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

## Required Changes
- Apply the three rewordings; re-read each paragraph first.
- Check that no other document cites the removed sentences.

## Constraints
- Documents in English; keep every current fact; no file rename.

## Acceptance Criteria
- The three passages state current behavior only.
- `uv run python tools/check_docs_structure.py "docs/21_rag/*.md"`, `uv run python tools/check_docs_consistency.py --domain rag`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
The three RAG chapters.

## Out of Scope
- Renumbering the duplicated section numbers (`## 8.` in rag_02_07 and rag_02_08, `## 2.` in rag_03_01 and rag_03_02, `## 5.` in rag_03_04 and rag_03_05): references use anchors and file names, so renumbering risks more than it fixes.
- The ADR-009 correction (issue ragdoc001).

## Dependencies
- N/A: none (independent of ragdoc001).

## Unresolved Questions
- N/A: none

## AI Implementation Instruction
Wording only. Keep the config-validator rejection of `rag_query_service_url` as a current fact.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-133552
- **Related target files**: `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`, `docs/21_rag/rag_04_dto-models-types.md`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`
