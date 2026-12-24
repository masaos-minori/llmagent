# State constant-time comparison and middleware order in ADR-017

## Priority
Low

## Summary
The ADR-017 Decision Details do not record two implemented properties of the Bearer check: constant-time token comparison and the middleware order (authentication outermost). Record them, or decide explicitly not to.

## Background
- `scripts/mcp_servers/server.py` `attach_auth_middleware()` compares the Authorization header with `hmac.compare_digest` (Explicit in code).
- The same function registers the idempotency boundary before auth so that auth is the outermost middleware and an unauthorized request is rejected before the boundary sees it (REQ-004 comment in the source; Explicit in code).
- ADR-017 Decision Details 1 to 6 and INV-01 to INV-05 say neither (Explicit in code: `rg -n "compare_digest|outermost|order" docs/10_adr/adr_02_03_017_mcp-authentication.md` has no hit).
- Adversarial verification (2026-12-24, issue-to-plan): the middleware order is not "authentication outermost". `attach_auth_middleware()` registers the tool-auth middleware, then calls `attach_control_api(app)`, whose control middleware is registered last and is therefore outermost: control paths are authenticated with the control token and answered there, and other paths pass through to tool-auth, which runs before the idempotency boundary (Explicit in code: `scripts/mcp_servers/server.py` comments at the registration of `_auth_middleware` and before `attach_control_api`). The control path also compares with `hmac.compare_digest` (`scripts/mcp_servers/control_api.py` line 186).

## Problem
Two security-relevant properties exist only in code comments, so a refactor can drop them without violating any ADR statement.

## Reason for Change
A reviewer cannot tell from the ADR whether timing-safe comparison and the order are required or incidental. Not urgent: behavior is correct today.

## Implementation Intent
Add one Decision Detail (or extend Decision Detail 4) stating that the tool and control token comparisons are constant-time and that, among the request-level middleware, tool authentication runs before the idempotency boundary while the control middleware authenticates its own paths first. Do not state that authentication is outermost. Because this adds decision text it is written in the pending form tied to a new ledger entry, with no approver or date written by the implementer.

## Target Files or Areas
- `docs/10_adr/adr_02_03_017_mcp-authentication.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (new ledger entry)

## Required Changes
- Add the sentence(s) and, if the owner wants them enforced, an INV or a Verification row citing a test (Needs confirmation whether a test exists for the order).
- Add the `Current Decision Approval (pending)` bullet and the ledger entry with the next free `AAL-NNN` (the highest used ID so far is AAL-051; do not reuse numbers).

## Constraints
- The implementer writes no approval text.
- Do not change code.

## Acceptance Criteria
- ADR-017 states both properties and carries a pending bullet citing an existing ledger entry.
- `uv run python tools/check_adr_structure.py` and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only. Optionally confirm with `rg -n "compare_digest" scripts/mcp_servers/server.py`.

## Documentation Impact
ADR-017 and the ledger.

## Out of Scope
- The verification issue for INV-04.
- Any code change.

## Dependencies
- depends on issues/20261224-122333_adrimp001_adr017-inv04-verification.md: apply after it so both edits to ADR-017 do not collide (order: adrimp001, then this issue).

## Unresolved Questions
- Whether the owner wants these stated as decisions or left as implementation detail is 不明.

## AI Implementation Instruction
Edit wording only; stop if the owner declines.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-122334
- **Related target files**: `docs/10_adr/adr_02_03_017_mcp-authentication.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
