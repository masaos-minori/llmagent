## Goal
- Rewrite three historical statements in the RAG chapters as current-state statements.

## Priority
Low

## Scope
- **In-Scope**: One passage in each of `rag_02_06`, `rag_04`, and `rag_02_07`.
- **Out-of-Scope**: The duplicated section numbers and any code change.
- **Dependencies**: N/A: none.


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
Delete the `update()` retirement sentence (or state that freshness persists only through `TransactionManager.commit`), keep only the current fact that `rag_query_service_url` is rejected at config load, and describe `accumulate_items` as the single loop with strategy callbacks without `previously`. The adversarial check confirmed the surviving facts in code and tests and that no document or test cites the removed sentences.

## Requirements
- `REQ-001`: the three passages state current behavior only and keep every current fact.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify lines 56-57. | The sentence narrates a retired entry point. | `REQ-001`, `AC-1` | Lines 56-57; `etag_manager.py` never writes (checked in Step 3) | N/A: documentation | Verified |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify lines 63-65. | The removal history is not part of the current specification. | `REQ-001`, `AC-1` | Lines 63-65; `config_validator.py` line 135 (checked in Step 3) | N/A: documentation | Verified |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify the `accumulate_items` paragraph (line 58). | `previously` describes earlier code. | `REQ-001`, `AC-1` | Line 58 (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/config_validator.py` | Rejects the removed delegation keys. | `REQ-001` |
| `scripts/rag/ingestion/etag_manager.py` | Documented as never writing. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the passages carry no removal narrative; `uv run python tools/check_docs_structure.py "docs/21_rag/*.md"`, `uv run python tools/check_docs_consistency.py --domain rag`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: documentation checks only.

## Documentation Impact
- Three RAG chapters (`REQ-001`).

## Assumptions
- The three sentences are cited by no document or test (checked at plan time).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the history kept. | No owner statement. | The documentation policy removes earlier-implementation descriptions; proceed. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Low | N/A | N/A | none |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify | Low | N/A | N/A | none |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: rewrite as current state. Rejected: leaving them (policy).
- Path A: three documentation files (checked in Step 3).
- Consumer scan: none.

## Implementation steps
1. **Phase 1: Text**
   - [ ] Update the retirement sentence in `rag_02_06` (`REQ-001`; `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`).
   - [ ] Update the removal sentence in `rag_04` (`REQ-001`; `docs/21_rag/rag_04_dto-models-types.md`).
   - [ ] Update the `previously` sentence in `rag_02_07` (`REQ-001`; `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`).
2. **Phase 2: Verification**
   - [ ] Run the checks in Validation plan and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the edited documents | Documentation checks | `uv run python tools/check_docs_structure.py "docs/21_rag/*.md"`, `uv run python tools/check_docs_consistency.py --domain rag` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: a current fact is lost with the history → **Mitigation**: AC-1 names the facts that stay (config rejection, single freshness write path, single loop).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the three RAG chapters | Completed | — | 20261224-135951 |  |
| 2 | Verify | Completed | — | — | gates 18 Pass, full suite no new failure |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-135936_01_docs_21_rag_rag_02_06_ingestion_pipeline-supporting-components.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-135936_02_docs_21_rag_rag_04_dto-models-types.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-135936_03_docs_21_rag_rag_02_07_ingestion_pipeline-utils.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-133552_ragdoc002_rag-docs-history-narrative.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-134746
- **Evidence revision**: 2fc9bff331e0dbc2c699a908e084aa5f91771b7d
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/21_rag/rag_04_dto-models-types.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | 1, 2 | AC-1 | N/A: documentation only | Verified |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-135936 -->
