## Goal
- Make the ingestion pipeline overview state the splitter's current skip rule.

## Priority
Medium

## Scope
- **In-Scope**: The one paragraph about re-chunking in the overview.
- **Out-of-Scope**: Splitter and ingester behavior; other documents.
- **Dependencies**: N/A: none

## Background
Commit `b261eb7d0` made the splitter's skip check accept a generation's files in `registered/`. It updated four documents under `docs/21_rag/` but not the overview.

## Problem
The overview says a later splitter run re-chunks already ingested sources. A run without `--force` skips them.

## Reason for Change
An operator who trusts the overview runs the splitter without `--force` to regenerate chunks, and nothing is regenerated.

## Implementation Intent
Rewrite the stale paragraph to state the current rule, and leave the detail to `rag_02_03`.

## Requirements
- `REQ-001`: The overview states that a run without `--force` skips a source whose active generation is complete in `chunk/` or `registered/`, and that regeneration needs `--force`.
- `REQ-002`: The overview does not repeat the validation rules owned by `rag_02_03`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | Modify the paragraph beginning "Crawl JSON files are never deleted". | The paragraph states the opposite of the implementation. | REQ-001, REQ-002 / AC-1, AC-2 | `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` line 39, "re-chunks already ingested sources"; `scripts/rag/ingestion/chunk_splitter.py` line 303, `moved_dir=self._registered_dir` (checked in Step 3) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Source of the skip rule. | REQ-001 |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Owns the detailed rule. | REQ-002 |
| `docs/21_rag/rag_05_02-execution-guide.md` | The overview must agree with it. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n "re-chunks already ingested" docs/21_rag` returns no match, and the paragraph states the skip rule and the `--force` requirement.
- `AC-2` (`REQ-002`): The overview, `rag_02_03`, and `rag_05_02` describe the same rule; `uv run python tools/run_validation_gates.py` passes.

## Tests
Documentation checks only (REQ-001, REQ-002).

## Documentation Impact
`docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`: one paragraph about operational behavior (REQ-001).

## Assumptions
- The code behavior is intended; the document is what is wrong.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Replace the claim that later runs re-chunk ingested sources, and the related remark about regenerated files remaining in `chunk/`, with the skip rule. Keep the fact that crawl JSON files are never deleted. A forced rebuild of identical content that is complete in `chunk/` writes nothing; that detail stays in `rag_02_03`.

## Implementation steps
1. **Phase 1: Rewrite the stale paragraph**
   - [ ] Rewrite the paragraph (REQ-001, REQ-002; `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`).
2. **Phase 2: Verify**
   - [ ] Run the search of AC-1 and the validation gates, and compare with `rag_02_03` and `rag_05_02` (REQ-001, REQ-002; `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | Static | `rg -n "re-chunks already ingested" docs/21_rag` | No match | 1 match (fails before the change) |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | No gates selected on a clean tree |

## Risks
- **Risk**: The rewritten paragraph drifts from `rag_02_03` again → **Mitigation**: State the rule briefly and link to `rag_02_03` for detail.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Rewrite the stale paragraph | Completed | — | 20261224-162456 |  |
| 2 | Verify | Completed | — | 20261224-162456 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|---|---|---|---|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---|---|---|---|---|---|
| implementations/20261224-160638_01_docs_21_rag_rag_02_01_ingestion_pipeline-overview.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-154125_ragdoc001_rag-overview-rechunk-statement.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-155149
- **Evidence revision**: ef8ec08b39cfd9cc49a6fab06043f2f641c70fff
- **Related target files**: `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | 1, 2 | AC-1, AC-2 | `rg` search of AC-1 and validation gates | Confirmed by repository evidence |
| REQ-002 | Constraints | `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | 1, 2 | AC-1, AC-2 | `rg` search of AC-1 and validation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-160638 -->
