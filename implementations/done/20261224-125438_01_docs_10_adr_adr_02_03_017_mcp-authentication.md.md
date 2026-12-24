## Goal
Add Decision Detail 7 and the pending bullet to ADR-017 (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- After Decision Detail 6, and at the end of the Approval Record bullets.

## Assumptions
- Re-read the registration order in `server.py` before writing the sentence.

- The registration order is read from `scripts/mcp_servers/server.py` `attach_auth_middleware()`: the idempotency boundary, then tool-auth, then `attach_control_api(app)` registers the control middleware last (outermost). `hmac.compare_digest` is used in `server.py` and `control_api.py`.
- The ledger is empty after the AAL-051 approval; the highest ID used so far is AAL-051, so this Plan uses AAL-052 unless a higher ID already exists at edit time.

## Design decisions
- One Decision Detail; no new invariant.

## Alternatives considered
- The wording "authentication outermost" of the issue: rejected in the Plan Design (the control middleware is registered last and is outermost).

## Implementation
### Target file
`docs/10_adr/adr_02_03_017_mcp-authentication.md`

### Procedure
- After Decision Detail 6 (`6. Tokens are never logged or echoed: ...`) add: `7. The tool and control Bearer comparisons are constant-time. On a tool-API server the request-level middleware run in this order: the control middleware authenticates the control paths with the control token and answers them itself; every other request passes the tool-authentication middleware, and the idempotency boundary runs only after authentication succeeds, so an unauthorized request never reaches the idempotency boundary or dispatch.`
- After the last `Current Decision Approval` bullet of the Approval Record add: `- **Current Decision Approval (pending)**: ADR-017 Decision Detail 7 states that the Bearer comparisons are constant-time and the order of the control, tool-authentication, and idempotency middleware; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-052.` (use the ID created by document 02).

### Method
- Use Edit anchored on the Decision Detail 6 line and on the last approval bullet; read both first.

### Details
- Do not edit existing Approval Record bullets or any INV. `check_adr_preservation.py` always errors on Approval changes; review the diff by hand.

## Compatibility considerations
- Documentation only; Decision Details 1 to 6, INV-01 to INV-05, and existing Approval Record bullets are untouched.

## Security considerations
N/A: no approval text is written; the bullet states pending only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/check_adr_invariant_matrix.py`

## Completion criteria
- Decision Detail 7 and the pending bullet exist and cite an existing ledger entry.

## Out of Scope
- Decision Details 1 to 6.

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
- **Related target files**: `docs/10_adr/adr_02_03_017_mcp-authentication.md`
