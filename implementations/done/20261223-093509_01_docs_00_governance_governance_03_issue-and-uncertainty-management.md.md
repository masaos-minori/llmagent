## Goal
- Implement REQ-001 and REQ-002: re-anchor the line numbers of open entries.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Other gov Plans edit other lines of the same files; re-read each target right before editing.

## Design decisions
- Change only what the Requirement names; English only.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`
### Procedure
- Print each cited line first and confirm it holds the cited statement; the numbers below are as measured on 2026-12-23.
- Change numbers only, one entry at a time.
### Method
- Edit in place.
### Details
- NC-013 and NC-014 `Line Number` 121 to 131; NC-015 293 to 297; NC-022 72 to 69.
- MCP-003: the ADR-004 citation 73 to 76.
- SHARED-003: Decision Detail 24 citation 140 to 141, Detail 23 139 to 140, Detail 27 143 to 144; `:421` stays. Edit each by its Decision Detail sentence, not by global replace: the old and new numbers overlap.
- SHARED-003: the `scripts/db/models.py` citation 190 to 216; the `session_consistency.py` citation stays.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new failure; `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `check_needs_confirmation_inventory.py` show no new finding against a baseline taken before the edit.
- `sed -n {line}p {file}` for each cited number.

## Completion criteria
- Every changed number resolves to the line that holds the cited statement.

## Out of Scope
- Line-number validation in tools (gov006), inline markers, entry text.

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
- **Source issue**: issues/20261223-003417_gov003_stale-line-citations.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-072921_gov003_stale-line-citations.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093509
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
