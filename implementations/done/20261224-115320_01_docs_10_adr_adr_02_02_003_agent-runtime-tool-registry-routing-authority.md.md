## Goal
Add the unreachable or not-ready clause to Decision Detail 16 as a pending amendment (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Decision Detail 16 (lines 153-162) and one new bullet in the Approval Record. DEFERRED until the AAL-022 approval is recorded.

## Assumptions
- `allowed_server_keys` in `scripts/agent/services/mcp_health.py` keeps only reachable, posture-accepted, ready, and validated servers; `tests/agent/test_mcp_health_posture.py` shows an unreachable optional server is a warning and a safety failure is an error.

- ORDER GATE: apply only after the AAL-022 approval is recorded by the open procedures of the earlier approval Plan, so Decision Detail 16 is not edited while its first approval is pending; the AAL-045 to 050 approval Plan is ordered before this one.
- Cross-plan: the ledger is also edited by the approval Plans, which remove other entries; this Plan adds one new entry with the next free `AAL-NNN` read at edit time.

## Design decisions
- One sentence after the `required = false` sentence of Decision Detail 16; ADR-004 stays the authority for the consequence.

## Alternatives considered
- Editing startup code or the posture gate: rejected in the Plan Design (no behavioral defect; the wording is silent, not wrong).

## Implementation
### Target file
`docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`

### Procedure
- After the sentence ending `and a `required = false` server does not permit startup to continue.` insert: `A server that is unreachable or not ready is also absent from `RuntimeToolRegistry`; that exclusion is not a `FAILED` result, and whether it aborts Agent startup follows the availability rules of ADR-004.`
- Append to the Approval Record: `- **Current Decision Approval (pending)**: ADR-003 Decision Detail 16 states that an unreachable or not-ready server is also excluded from `RuntimeToolRegistry` and that ADR-004's availability rules decide the startup consequence; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-NNN.` with NNN the ID created by document 02.

### Method
- Use Edit twice; read lines 153-162 and the Approval Record first; leave the existing AAL-021, 022, 023 bullets untouched.

### Details
- Do not write any approver or date.
- Run `uv run pytest tests/agent/test_mcp_health_posture.py -q` once to confirm the cited behavior.

## Compatibility considerations
- Documentation only; ADR-004 stays the single authority for the abort consequence.

## Security considerations
N/A: documentation only; the pending bullet carries no approver or date.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`
- `uv run pytest tests/agent/test_mcp_health_posture.py -q`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- Decision Detail 16 carries the sentence, the pending bullet cites an existing ledger entry, and the checkers pass.

## Out of Scope
- Decision Details 15 and 17.

- Startup code, the posture gate logic, other Decision Details, and any approval wording.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied in session 2026-12-24; checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Applied in session 2026-12-24; checkers and gates pass |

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
- **Source issue**: issues/20261224-113005_adrfu004_adr003-dd16-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-114722_adrfu004_adr003-dd16-wording.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-115320
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
