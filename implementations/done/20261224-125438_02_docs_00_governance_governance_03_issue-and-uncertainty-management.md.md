## Goal
Register the ADR-017 Decision Detail 7 amendment in the approval ledger (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Part 5 Active Items (currently empty).

## Assumptions
- The ID read from the file must equal the one cited by document 01; never reuse a number.

- The registration order is read from `scripts/mcp_servers/server.py` `attach_auth_middleware()`: the idempotency boundary, then tool-auth, then `attach_control_api(app)` registers the control middleware last (outermost). `hmac.compare_digest` is used in `server.py` and `control_api.py`.
- The ledger is empty after the AAL-051 approval; the highest ID used so far is AAL-051, so this Plan uses AAL-052 unless a higher ID already exists at edit time.

## Design decisions
- Copy the layout of the former entries; approver and date `Not recorded`.

## Alternatives considered
- The wording "authentication outermost" of the issue: rejected in the Plan Design (the control middleware is registered last and is outermost).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Under `### Active Items` of Part 5 add `#### AAL-052` with ADR `ADR-017`, Decision `Decision Detail 7 states that the Bearer comparisons are constant-time and the order of the control, tool-authentication, and idempotency middleware.`, Approver and Date `Not recorded`, Scope `Decision Detail #7`.

### Method
- Insert directly after `### Active Items` of Part 5, before `## Resolution Rules`.

### Details
- If another Plan already added an entry, add this one after it in ascending order.

## Compatibility considerations
- Documentation only; Decision Details 1 to 6, INV-01 to INV-05, and existing Approval Record bullets are untouched.

## Security considerations
N/A: no approval text is written; the bullet states pending only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The entry exists and is cited by document 01.

## Out of Scope
- Other entries.

- Code, tests, INV statements, the INV-04 verification (done by the companion Plan), and approval wording.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied; ADR checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Applied; ADR checkers and gates pass |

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
- **Source issue**: issues/20261224-122334_adrimp002_adr017-constant-time-order.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-122729_adrimp002_adr017-constant-time-order.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-125438
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
