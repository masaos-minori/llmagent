## Goal

Record the two owner decisions for the audit boundary in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`: update the existing audit-boundary entry NC-004 with the decisions recorded by task-level owner instruction on 2026-12-02, and add the pending approval-ledger entry `AAL-043` that the Pending Amendment Form bullets of rows 1 and 3 cite (REQ-010; row 9).

## Scope
**Release unit**: N/A: not part of a release unit (Phase 3 validates alone)

## Assumptions

- NC-004 exists and stays `open` until the maintainer records the decision-set approval; this procedure records the decisions as task-level owner instructions, which is the sanctioned record form (`Task-level approval decision (repository owner instruction)` as used across `docs/10_adr/`), not an approval record.
- The highest existing ledger entry is `AAL-042`, so `AAL-043` is the next free ID; Approver and Date stay `Not recorded`, which an implementer may write per Part 5 Rules.
- The recorded decisions are: UNK-01 option b (convention plus the enforced no-SQL API, no OS-level prevention claim) and UNK-02 fail closed (Audit Writer mandatory by ADR-004 Group 3 item 9 through auditability; READ calls rejected Fail-Closed per Group 5 item 15).
- `issues/20261202-210752_unknowns.md` is recorded as resolved in the option-b form; the issue file itself is not a target file of this Plan, so the resolution record lives in the NC entry.

## Design decisions

- One ledger entry `AAL-043` covers the pending decision set cited by both Pending Amendment Form bullets (row 1's ADR-008 amendment and row 3's new ADR), per the Plan's Assumptions; no separate entry per ADR.
- The record distinguishes three layers: decisions recorded by task-level instruction (writable by the implementer), the pending approval (Approver/Date `Not recorded` until the maintainer states them), and the open NC entry that stays until the approval is recorded.

## Alternatives considered

N/A: writing approval text for an unrecorded approval is prohibited by Part 5 Rules, so no alternative is open.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Update NC-004: record the two decisions with their source (task-level owner instruction, 2026-12-02), keep `Status: open` with the required action narrowed to recording the maintainer's approval, and point the entry at the pending-form route (`AAL-043`).
- Add `#### AAL-043` to Part 5 Active Items with the six mandatory fields (ID, ADR, Decision, Approver, Date, Scope), Approver and Date `Not recorded`, Decision naming the pending audit-boundary decision set, and Scope stating the pending bullet citations in rows 1 and 3's ADR files. The `ADR` field names both ADRs covered by the entry (`ADR-008` and the `Proposed` `ADR-018`), because one entry covers the decision set cited by both pending bullets.

### Method
Entry update plus one new ledger entry; no other NC entries or ledger entries change.

### Details
- The pending bullets in rows 1 and 3 must cite `AAL-043`, which exists only after this procedure runs, so this document's entry is created before or in the same change set as those bullets; `tools/check_adr_structure.py` compares citations against Part 5 entries.
- Do not state any decision as approved; the pending wording and `Not recorded` fields are the recorded form.

## Compatibility considerations

N/A: documentation only.

## Security considerations

N/A: no permission or authentication decision is stated here; the decision records summarize the forms owned by row 3's ADR.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Needs-Confirmation inventory, entry fields in the sanctioned vocabulary | `uv run pytest tests/tools/test_check_needs_confirmation_inventory.py` | Pass |
| Known Deviations sync with the governance issue list | `uv run python tools/check_known_deviation_sync.py` | In sync |
| Ledger entry exists for the cited ID (runs with the rows 1 and 3 bullets present) | `uv run python tools/check_adr_structure.py` | No finding |

## Completion criteria

NC-004 records the two decisions with the task-level instruction source and date, stays `open` pending the maintainer's approval, `AAL-043` exists in Part 5 with all six fields and `Not recorded` Approver and Date, and the validation plan reports no findings.

## Out of Scope

- Writing approval text or a named approval; closing NC-004; resolving the issue file itself; changing any other NC or AAL entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-223000 | 20261202-223900 | `AAL-043` must exist before or in the same change set as the pending bullets that cite it |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the governance gates | Completed | 20261202-223900 | 20261202-224100 | Needs-confirmation inventory test, known-deviation sync, ADR structure check, inventory conformance, and the docs gates all pass; the entry wording was compacted because the file hit the 42172-byte docs size limit (42153 bytes as written) |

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
- **Requirement ID**: `REQ-010` (Needs-Confirmation registration and pending ledger entry `AAL-043`)
- **Source issue**: `issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-210050_auditsql001_audit-domain-writer-boundary.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-213851
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
