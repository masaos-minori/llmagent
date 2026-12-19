## Goal
Review the Drift validation statement that a startup drift is FATAL against the criterion for restating documents, and record it as intentionally kept or reword it.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the startup-drift sentences under `### Drift validation` (lines 37-48 at plan time). Out of scope: the rest of the file.

## Assumptions
- Owner decision (recommended default, resolved here): no owner statement exists in the repository, and an approval, approver, or date is never invented. The procedure puts the three questions to the owner in the final report and takes the blocked path; it takes the approved path only when the task that runs it carries an explicit owner statement for that item.
- Plan Step 8b overlap judgment: `docs/10_adr/adr_01_index.md` is also a target of the Plan on ADR-001 INV-11; the two edit different rows, so the order does not matter.

## Design decisions
- The sentence "A detected drift at startup is FATAL and aborts startup (no toggle)" states runtime behavior and does not cite a Decision Detail number, so by the criterion of the previous procedure it is intentionally kept; the procedure confirms this by reading the section once.
- If the section does cite Decision Detail 15 as its authority, add the parenthetical `(approval pending, AAL-021)` after the citation.

## Alternatives considered
N/A: the Plan fixes the approach (decision write-up first, edits second).

## Implementation
### Target file
`docs/22_mcp/mcp_03_02_tool-registry.md`

### Procedure
Read the section, apply the criterion, and record the outcome in the Notes.

### Method
`rg -n "Decision Detail" docs/22_mcp/mcp_03_02_tool-registry.md` decides the case.

### Details
If the search returns no line citing Decision Detail 15, write `intentionally kept: states runtime behavior, no Decision Detail citation` in the Notes and change nothing.

## Compatibility considerations
N/A: documentation wording only; no Decision, Invariant, or Approval Record is removed.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- The Notes record `aligned` or `intentionally kept`, or the parenthetical is present.
- `uv run python tools/check_docs_structure.py` reports no issue.
- `uv run python tools/run_validation_gates.py` passes for the changed file.

## Completion criteria
- The file does not present a pending item as an approved rule.

## Out of Scope
- Any other line of the file.
- Runtime behavior, tests, and `scripts/`.
- The ADR-008 and ADR-012 amendments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the criterion and record the outcome | Completed | 20261219-211257 | 20261219-211257 | Adversarial finding: the procedure's premise (no Decision Detail #15 citation) was wrong; line 21 cites `ADR-003 Decision Detail #15 / INV-04` as authority, so the parenthetical `(Decision Detail #15 approval pending, AAL-021)` was added there. Line 81 cites Decision Detail #8 (not pending) and is kept. |
| 2 | Run the docs structure checker and the validation gates | Completed | 20261219-211257 | 20261219-211257 | check_docs_structure and run_validation_gates.py Pass. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/done/20261219-092847_adrclean001_adr003-pending-approvals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-203704_adrclean001_adr003-pending-approvals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-204139
- **Related target files**: `docs/22_mcp/mcp_03_02_tool-registry.md`
