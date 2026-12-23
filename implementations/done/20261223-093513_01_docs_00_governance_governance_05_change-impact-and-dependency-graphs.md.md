## Goal
- Implement REQ-001 and REQ-002: make all seven change categories resolve to an approval decision.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md`.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Other gov Plans edit other lines of the same files; re-read each target right before editing.
- The mapping of command to Behavior and deployment to Config is the Plan's recommendation; the owner may override it.

## Design decisions
- Change only what the Requirement names; English only.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/00_governance/governance_05_change-impact-and-dependency-graphs.md`
### Procedure
- Insert one short paragraph between the Change-Impact Matrix and `### Reading the Approval Required Column`.
### Method
- Edit in place.
### Details
- Say: a command change uses the Behavior row; a deployment change uses the Config row; a governance-policy change has no impact ratings and takes its approval from the `Governance-class document change` row of the table under `Reading the Approval Required Column`.
- Do not add matrix rows or ratings, and do not restate that approval is Required.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new failure; `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `check_needs_confirmation_inventory.py` show no new finding against a baseline taken before the edit.

## Completion criteria
- All seven categories resolve to a matrix row or the table row.

## Out of Scope
- The categories and both tables.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261223-003419_gov005_change-impact-matrix-rows.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-072927_gov005_change-impact-matrix-rows.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093513
- **Related target files**: `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md`
