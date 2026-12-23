## Goal
- Implement REQ-004: add the check to section 3's list.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/00_governance/governance_04_documentation-checks.md`.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Other gov Plans edit other lines of the same files; re-read each target right before editing.

## Design decisions
- Change only what the Requirement names; English only.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`
### Procedure
- Add one bullet under `**Checks:**` of `### 3. Needs Confirmation Inventory Check`.
### Method
- Edit in place.
### Details
- State that an open entry's `Line Number` is a non-blank line inside its cited `Section`, reported as a WARNING.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new failure; `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `check_needs_confirmation_inventory.py` show no new finding against a baseline taken before the edit.

## Completion criteria
- The list matches the tool.

## Out of Scope
- Fixing inventory values, other checkers, the exit-status contract, and `check_stale_resolved_markers`' flat lookup.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass; gate on gov003 satisfied in this batch, Gated marker cleared |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass; gate on gov003 satisfied in this batch, Gated marker cleared |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261223-003420_gov006_nc-line-number-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-072931_gov006_nc-line-number-validation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093515
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
