## Goal
Replace the personal name in the 2026-11-21 approval bullet by the role (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The `Current Decision Approval (amendment, 2026-11-21)` bullet at line 478; one token.

## Assumptions
- The bullet reads 'Masao Sugimoto (repository owner) approved'.

- OWNER GATE: the Plan step 'Confirm the owner's go-ahead for editing approval records' is taken as given by the user's instruction of 2026-12-24 to proceed with the recommendation; it replaces an identifying token with the role the record already states ('repository owner') and adds no approval wording.
- Cross-plan: the approvals Plan edits other lines of the ADR-003 document (compatible).
- `check_adr_preservation.py` always errors on Approval changes, so the diff is reviewed by hand.

## Design decisions
- Replace the name only; keep the parenthesized role and everything after it.

## Alternatives considered
- Leaving the personal name: rejected (governance records approvals by role, never by personal name). Adding an automated name check (UNK-01): out of scope, separate issue.

## Implementation
### Target file
`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

### Procedure
- Replace 'Masao Sugimoto (repository owner) approved' by 'The repository owner approved' in that bullet only.

### Method
- Use Edit with the bullet's first words as context so the match is unique.

### Details
- Check afterwards with `rg -n "Masao Sugimoto" docs` that no match remains in this file.

## Compatibility considerations
- Documentation only; the approval date, the approved content, and the amendment wording stay unchanged.

## Security considerations
- Removes a personal name from an approval record; no other personal data is touched. The edit changes only the approver label, so it neither creates nor alters any approval fact.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `git diff` shows exactly one changed line in this file
- `uv run python tools/check_adr_structure.py` and `uv run python tools/run_validation_gates.py`

## Completion criteria
- The bullet states the role and no personal name; the rest of the bullet is byte-identical.

## Out of Scope
- Every other bullet.

- Any other personal name in the repository, and an automated check for names (UNK-01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Source issue**: issues/20261224-095256_adrrev008_approval-record-roles.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100936_adrrev008_approval-record-roles.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103324
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
