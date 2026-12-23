## Goal
- Implement REQ-001: point the checker-table citation at the document that holds the table.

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
- Edit the first sentence under `## Automated Checks`.
### Method
- Edit in place.
### Details
- Name `rules/tool-gates.md` "When to run which tool" as the authoritative table instead of `routing.md`; keep the rest of the paragraph, including the pre-commit or CI wording.
- Read the heading in `rules/tool-gates.md` first and cite it as found.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new failure; `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `check_needs_confirmation_inventory.py` show no new finding against a baseline taken before the edit.

## Completion criteria
- The cited file and section contain the checker table.

## Out of Scope
- `routing.md`, `rules/`, and checkers.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261223-003416_gov002_authoritative-checker-table.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-072723_gov002_authoritative-checker-table.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093506
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
