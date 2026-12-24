## Goal
- State in ADR-017, as a pending amendment, that token comparisons are constant-time and how the tool-authentication middleware is ordered relative to the idempotency boundary and the control middleware.

## Priority
Low

## Scope
- **In-Scope**: One new Decision Detail in ADR-017, one pending bullet, and one ledger entry.
- **Out-of-Scope**: Code, tests, the INV-04 verification (companion Plan), and any approval wording.
- **Dependencies**: Applied after the INV-04 verification Plan, which edits the Verification section of the same ADR file.
  - **Depends on**: plans/20261224-122653_adrimp001_adr017-inv04-verification.md | phase all | both edit ADR-017 (different sections); apply the verification Plan first.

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
Add Decision Detail 7: the tool and control Bearer comparisons use a constant-time comparison; on a tool-API server the control middleware is outermost and authenticates its own paths with the control token, the tool-authentication middleware runs next, and the idempotency boundary runs after authentication. State it as behavior the ADR requires to be kept. Record it as a pending amendment because it adds decision text; no approver or date is written.

## Requirements
- `REQ-001`: ADR-017 carries the new Decision Detail and a `Current Decision Approval (pending)` bullet citing an existing ledger entry.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_03_017_mcp-authentication.md` | Modify by adding Decision Detail 7 and the pending bullet. | The two properties exist only in code comments. | `REQ-001`, `AC-1` | `hmac.compare_digest` in `scripts/mcp_servers/server.py` and `scripts/mcp_servers/control_api.py`; middleware registration order in `attach_auth_middleware()` (checked in Step 3) | `tests/mcp_servers/test_mcp_server_base.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify Part 5 by adding one ledger entry (next free `AAL-NNN`, after AAL-051). | A pending bullet must cite a ledger entry. | `REQ-001`, `AC-1` | Part 5 Rules; the ledger is empty after the AAL-051 approval (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/server.py` | Registration order and comments of the three middleware. | `REQ-001` |
| `scripts/mcp_servers/control_api.py` | Control middleware and its comparison. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Decision Detail 7 states constant-time comparison and the middleware order without claiming that authentication is outermost; the pending bullet cites an existing ledger entry; the existing Approval Record bullets are untouched; `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: documentation checks only; re-read the registration order in `scripts/mcp_servers/server.py` before writing the sentence.

## Documentation Impact
- ADR-017 Decision Details and Approval Record, and the governance ledger (`REQ-001`).

## Assumptions
- Highest ledger ID used so far is AAL-051; the implementer reads the file and uses the next number without reusing one.
- Compatible overlap on the governance ledger with other Plans that add entries.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the properties stated as decisions or left as implementation detail. | No owner statement. | Owner reviews the pending bullet; reject reverts the sentence. | False |
| UNK-02 | Whether a test pins the middleware order. | Not searched beyond the auth tests. | Implementer checks `tests/mcp_servers` for an order test; if none, note it, do not add one here. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_03_017_mcp-authentication.md` | Modify | Low | N/A | N/A | none |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: document the order as implemented (control, tool-auth, idempotency). Rejected: the issue's original wording "authentication outermost", refuted in Step 3 because the control middleware is registered last and is outermost.
- Path A: two documentation files (checked in Step 3).
- Consumer scan: not applicable.

## Implementation steps
1. **Phase 1: ADR amendment**
   - [ ] Update ADR-017 by adding Decision Detail 7 and the pending bullet without approval text (`REQ-001`; `docs/10_adr/adr_02_03_017_mcp-authentication.md`).
   - [ ] Update Part 5 by adding the ledger entry with the next free `AAL-NNN` (`REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
2. **Phase 2: Verification**
   - [ ] Run the ADR checkers and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| ADR-017 and the ledger | Documentation checks | `uv run python tools/check_adr_structure.py` and `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the sentence states a wrong order → **Mitigation**: the order is read from the registration comments in `server.py` in Step 3 and re-read at implementation.
- **Risk**: approval text is written by the implementer → **Mitigation**: the bullet states pending only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add Decision Detail 7 and the pending bullet | Completed | — | 20261224-125649 |  |
| 2 | Add the ledger entry | Completed | — | 20261224-125649 |  |
| 3 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-125438_01_docs_10_adr_adr_02_03_017_mcp-authentication.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-125438_02_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-122334_adrimp002_adr017-constant-time-order.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-122729
- **Evidence revision**: af41dd46631491d4377fb29676a384aab2b6549c
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Implementation Intent | `docs/10_adr/adr_02_03_017_mcp-authentication.md` | 1 | AC-1 | `tests/mcp_servers/test_mcp_server_base.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes, Implementation Intent | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1, 2 | AC-1 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-125438 -->
