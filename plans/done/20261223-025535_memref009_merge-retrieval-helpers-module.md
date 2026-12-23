## Goal
- Record in ADR-019 that the merge of `retrieval_helpers.py` into the retriever is rejected, so the candidate stops being refiled.

## Priority
Low

## Scope
- **In-Scope**: One documentation edit: a per-candidate decision entry in ADR-019 and a note on the candidate's table row.
- **Out-of-Scope**: Any code, test, manifest or generated-reference change, the RAG-side FTS and rank fusion code, and the candidate rule itself.
- **Dependencies**: The memref008 and replref003 Plans edit other parts of the same ADR and are compatible; whichever lands first creates the per-candidate decision entry list. The memref001 and memref005 ordering named by the Issue applies only to a merge and does not apply to this documentation edit.

## Background
ADR-019 lists `agent/memory/retrieval_helpers.py` as a candidate with the retriever as the target and requires an owner decision for each candidate. An earlier memory merge created the module by joining two single-consumer helpers and explicitly did not inline them into the retriever. A later cycle re-verified the graph count and changed no code.

## Problem
The candidate has no recorded outcome, so each review raises it again.

## Reason for Change
The owner asked for small-file merges to be considered, and this candidate needs a final decision.

## Implementation Intent
Record the rejection with its reasons next to the candidate table.

## Requirements
- `REQ-001`: ADR-019 records that this candidate is rejected, with the date, the reasons, and that the decision was adopted under the owner's written instruction.
- `REQ-002`: The candidate's table row points to that entry, and no source, test, manifest or generated file changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify: add the decision entry under Implementation References and mark the `retrieval_helpers` row as rejected with a pointer to it. | The candidate has no recorded outcome. | REQ-001, REQ-002 / AC-1, AC-2 | Row for `agent/memory/retrieval_helpers.py` and the sentence that no merge is executed and each row needs owner approval (checked in Step 2) | N/A: the ADR checkers are the test | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/retrieval_helpers.py` | The candidate: two pure functions and one constant. | REQ-001 |
| `scripts/agent/memory/retriever.py` | The single production importer. | REQ-001 |
| `plans/done/20261215-105604_memrev009_merge-small-memory-modules.md` | Records the earlier decision not to inline the helpers into the retriever. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): ADR-019 contains a dated rejection entry for the module with its reasons and the wording that it is not an individually given approval or refusal.
- `AC-2` (REQ-002): The diff touches only the ADR, and `tools/run_validation_gates.py` passes.

## Tests
- The documentation gates validate the edited ADR (REQ-001, REQ-002). No behavior test, because no code changes.

## Documentation Impact
ADR-019 is the change itself (REQ-001).

## Assumptions
- The ADR accepts a short decision entry under Implementation References, where earlier re-verification notes already live.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
### Owner decision: this ADR-019 candidate
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Options: (A) approve the merge into `retriever.py`; (B) reject it, keep the module and record the rejection.
- Choice: B, reject.
- Reason:
  - The module was created on purpose as the sibling that holds the retrieval helpers, with inlining into the retriever explicitly set aside; no new fact since then argues for reversing it.
  - `build_fts_query` and `rrf_merge` are pure functions with their own direct tests, separate from the retriever classes that hold database state.
  - The retriever is already about 12.8 KB and three open Plans edit it, while the gain is one file of 1941 B.
- Rejected option A: it would be preferable if the module gained no distinct responsibility and the retriever were its only consumer by design for tests too; the helpers are tested directly.

### Recorded text
The entry names the module, the decision date, the three reasons above and the adoption basis. The table row keeps its fan-in data and gains the pointer, so the inventory stays a dated record.

## Implementation steps
1. **Phase 1: Record the rejection**
   - [ ] Add the decision entry and the row note to `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` (REQ-001, REQ-002).
2. **Phase 2: Verification**
   - [ ] Run `tools/run_validation_gates.py` for `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` (REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/10_adr/` | ADR checkers | `uv run python tools/check_adr_structure.py` | Pass | Pass |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A later review reads the candidate table without the note and refiles the merge. → **Mitigation**: The row itself points to the decision entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the rejection | Completed | — | 20261223-145504 |  |
| 2 | Verify | Completed | — | 20261223-145504 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-145430_1_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003123_memref009_merge-retrieval-helpers-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-025535
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1, 2 | AC-1, AC-2 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-002 | Issue Constraints | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1, 2 | AC-1, AC-2 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-145430 -->
