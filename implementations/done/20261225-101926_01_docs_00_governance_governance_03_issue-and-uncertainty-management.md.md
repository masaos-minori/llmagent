## Goal
Add the four ADR Approval Ledger entries AAL-055 to AAL-058 that the pending bullets of the later documents cite (`REQ-008`: ledger entries for the four pending ADR amendments).

## Scope
**Release unit**: pending-amendment ledger
This document is the first of eight rows of the Plan (Phase 1). It must land together with the Phase 3 documents (documents 05 to 08), because a pending bullet that cites a missing entry fails `tools/check_adr_structure.py`.

## Assumptions
- The next free ids are AAL-055 to AAL-058: `AAL-054` is the highest id in the repository and `git log --all -S"AAL-055"` finds none (checked in Step 3).
- The file carries another session's uncommitted edit (NC-013 and NC-014 line numbers). This document touches only Part 5 Active Items, so the edits do not overlap; commit only this row's hunk.
- The overlap with the Plans ctxasm001, cmdrm001 and sqlres001 on this file is compatible (they edit other entries).

## Design decisions
- One ledger entry per ADR (ADR-014, ADR-003, ADR-004, ADR-013), ascending ids, in the order of the Plan's Phase 3 rows.
- Approver and Date stay `Not recorded`; no approval text is written (governance_01 "ADR Pending Amendment Form").

## Alternatives considered
N/A: documentation-only row with no design choice

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
1. Re-read Part 5 Active Items (`#### AAL-054` and the line after it) and run `git status --short -- docs/00_governance/governance_03_issue-and-uncertainty-management.md` first.
2. Insert four entries after the `AAL-054` block and before `## Resolution Rules`, separated by one blank line.

### Method
Copy the six-field layout of `AAL-054` exactly: `- **ID:**`, `- **ADR:**`, `- **Decision:**`, `- **Approver:** Not recorded`, `- **Date:** Not recorded`, `- **Scope:**`, under a `#### AAL-NNN` heading.

### Details
- `AAL-055`: ADR `ADR-014`. Decision: `Decision Detail 1 states that WorkflowEngineAdapter is the Engine-side wiring of a turn: it creates the Task through StateStore and writes a task status only for an exit the Workflow Engine did not record, and never decides stage transitions or retries.` Scope: `Decision Detail 1 (Workflow Engine bullet)`.
- `AAL-056`: ADR `ADR-003`. Decision: `Decision Detail 9 names RuntimeToolRegistry.restore_policy() as the only mutation besides apply_policy(); Decision Detail 13 states that Approval is decided per call before dispatch, independent of Routing resolution; Decision Detail 15 and INV-04 permit the static ToolRegistry to be read for configured Tool-name validation before Discovery.` Scope: `Decision Details 9, 13, 15 and INV-04`.
- `AAL-057`: ADR `ADR-004`. Decision: `The Group 10 manual audit classification lists the MDQ-to-RAG hint downgrade in mode_classification.py as not a Destination substitution.` Scope: `the Classification of known paths list of the manual audit`.
- `AAL-058`: ADR `ADR-013`. Decision: `Decision Detail 20 states that a grant is evaluated when a Subscribe is opened and that removal or expiry of the grant does not close an established SSE stream.` Scope: `Decision Detail 20`.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/check_adr_structure.py` (after the Phase 3 documents land, every pending bullet resolves its entry).
- `uv run python tools/run_validation_gates.py` (documentation gates for the changed file).

## Completion criteria
- Four entries exist, ids ascending after `AAL-054`, six fields each, Approver and Date `Not recorded`.
- No other part of the file changed by this row.

## Out of Scope
- Approving or removing any entry; NC-013 and NC-014 line numbers; the other Plans' edits to this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add AAL-055 to AAL-058 under Part 5 Active Items | Completed | 20261225-103612 | 20261225-103612 | Files: docs/00_governance/governance_03_issue-and-uncertainty-management.md. |
| 2 | Run `uv run python tools/check_adr_structure.py` and the documentation gates (`rules/tool-gates.md` "When to run which tool") | Completed | 20261225-103612 | 20261225-103612 | documentation-only: ADR checkers, run_validation_gates and 353 cited tests passed |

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
- **Requirement ID**: REQ-008
- **Source issue**: issues/20261225-101332_adramd001_reconcile-adr-wording-with.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-101436_adramd001_reconcile-adr-wording-with.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-101926
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
