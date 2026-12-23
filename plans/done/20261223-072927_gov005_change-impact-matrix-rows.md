## Goal
- Make every change category of governance_05's Change Impact Rule resolvable to an approval decision.

## Priority
Medium

## Scope
- **In-Scope**: A short statement under the Change-Impact Matrix.
- **Out-of-Scope**: Changing the categories, the second approval table, or adding matrix rows.
- **Dependencies**: `N/A: none`

## Background
Step 1 lists seven categories; the matrix has four rows.

## Problem
Command and deployment changes have no approval determination; governance-policy is decided only in the second table without a link from the matrix.

## Reason for Change
The matrix is presented as the approval model for governed changes.

## Implementation Intent
Map the three categories to existing rows or table entries. Invent no rating.

## Requirements
- `REQ-001`: A statement under the matrix says: a command change uses the Behavior row; a deployment change uses the Config row.
- `REQ-002`: The same statement says a governance-policy change has no impact ratings and takes its approval from the Governance-class document change row.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | Modify: add the category statement between the matrix and `### Reading the Approval Required Column`. | Three categories have no row. | REQ-001, REQ-002 / AC-1 | `governance_05` `## Change Impact Rule` step 1 and `## Change-Impact Matrix` (L55-L62) (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | Points to the approval table by name. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): All seven categories resolve to a matrix row or to the table row, and governance-policy approval reads as Required in one place only.

## Tests
- `REQ-001`, `REQ-002`: manual cross-check of the seven categories against both tables; documentation checks. No design branch is added.

## Documentation Impact
governance_05 is the change.

## Assumptions
- The owner instruction to proceed with recommendations covers the scope decision recorded in Design; the owner may override it before implementation.
- RACI approval of this governance-class change is given when the implementation is requested.
- Overlap with the numbering Plan on governance_05 is compatible: it edits a different line.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | None open | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Decision: state the mapping instead of adding rows, so no new impact rating is invented.
- Command maps to Behavior: a command change alters observable behavior, and step 2 already selects the same graph for both. Deployment maps to Config: both are operator-owned settings approved by the Owner.
- Alternative: "settled by the second table" for all three. Rejected: that table covers documentation and ADR edits only.
- No governance_03 entry: no open Needs Confirmation item exists for this question.
- Predictable fallout: not affected.

## Implementation steps
1. **Phase 1: Add the statement**
   - [ ] Add the statement to `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` and run the Validation plan commands (REQ-001, REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | Documentation checks | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_needs_confirmation_inventory.py` | No new finding compared with the baseline | quality, content policy, NC inventory: exit 0. Structure: exit 1 before any change (ADR-008 file exceeds its size limit), so expect no new finding |
| `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | Gate run | `uv run python tools/run_validation_gates.py` | No new failure compared with the baseline | Not run on host: the shared working tree holds another session's uncommitted changes; hand off to the implementer. Known pre-existing: `check_issue_inventory_conformance.py` fails on AAL-023 |

## Risks
- **Risk**: The owner intends a different approver for deployment changes. → **Mitigation**: The mapping is one sentence; confirm it at the approval of the governance change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the statement | Completed | — | 20261223-095912 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093513_01_docs_00_governance_governance_05_change-impact-and-dependency-graphs.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003419_gov005_change-impact-matrix-rows.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-072927
- **Evidence revision**: 8259fc6f7c82d304f13b70606dad3344a11d1390
- **Related target files**: `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Verification Results | `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | 1 | AC-1 | Manual cross-check | Derived from confirmed evidence |
| REQ-002 | Required Changes | `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` | 1 | AC-1 | Manual cross-check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093513 -->
