## Goal
Register ADR-019 in the ADR document guide (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
- The ADR table after the ADR-018 row (about line 46).

## Assumptions
- The label column uses the ADR topic name, the second column the file name.

- Decisions 3 and 5 are approved decision text; rewording them is a decision-text change, so it is written as a `Current Decision Approval (pending)` bullet tied to a ledger entry, and the 2026-12-20 approval bullets are not edited.
- Cross-plan: the store-count Plan and this Plan both edit the ADR document guide, on different lines (compatible).

## Design decisions
- One new table row; no other change.

## Alternatives considered
- Withdrawing ADR-019 now, or keeping the inventory: rejected in the Plan Design (no benefit measurement; the inventory goes stale at every commit).

## Implementation
### Target file
`docs/10_adr/adr_00_document-guide.md`

### Procedure
- Add the row `| Small-File Merge Policy | `adr_02_01_019_platform-small-file-merge-policy.md` |` directly after the Audit Writer Process Boundary row.

### Method
- Use Edit anchored on the ADR-018 row.

### Details
- The store-count Plan changes the ADR-008 row of the same table; keep that edit intact.

## Compatibility considerations
- Documentation only. Invariant IDs INV-01 and INV-02 and the decision numbers stay; no tool or test reads the removed inventory (no consumer found outside archived plans).

## Security considerations
N/A: documentation only; no approval text is written, the approval bullets are untouched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The guide lists ADR-019 and the docs checkers pass.

## Out of Scope
- Other guide sections.

- Withdrawing ADR-019 (UNK-01), any merge or deletion of a module, and the dead-code decisions about `tool_models.py` and `workflow/validate.py`.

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261224-095255_adrrev007_adr019-shrink-register.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100821_adrrev007_adr019-shrink-register.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103241
- **Related target files**: `docs/10_adr/adr_00_document-guide.md`
