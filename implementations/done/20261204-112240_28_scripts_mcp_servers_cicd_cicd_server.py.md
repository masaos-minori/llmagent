## Goal

Register the cicd vocabulary and state the counted-failure policy against the fail-closed decision.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 28): Modify: `CICD_ERROR_CODES` values are registered in the shared vocabulary, and the counted-failure policy is stated against the fail-closed decision.

## Assumptions

- The per-server decision recorded on 2026-11-27 applies only to the legacy JSON-lines path and is superseded once this consumer writes through the client (UNK-03, closed).

## Design decisions

- One fail-closed policy applies to every client; a consumer cannot choose its failure behavior.

## Alternatives considered

N/A: keeping the counted-failure policy as a consumer choice contradicts the approved decision.

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_server.py`

### Procedure
Register `CICD_ERROR_CODES` values in the shared registry and state the counter source against the fail-closed decision.

### Method
Read the registry values; keep the process-global counter only as reporting, with its source stated, not as a failure decision.

### Details
Counter at lines 274-275, 318-323; the `bandit` `B105` finding at line 439 is pre-existing.

### Companion test files
- `tests/mcp_servers/cicd/test_cicd_audit.py`
  - Procedure: Assert the registered vocabulary and the stated failure policy.
  - Validation: `uv run pytest tests/mcp_servers/cicd/test_cicd_audit.py -q`.

## Compatibility considerations

Entry file; the counter behavior is process-local.

## Security considerations

Fail-closed: counting must not replace the refusal state.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/cicd/test_cicd_audit.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The vocabulary is read from the registry and the counter source is stated.

## Out of Scope

Recording the supersession in the audit doc, which Plan row 57 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/mcp_servers/cicd/cicd_server.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/cicd/test_cicd_audit.py: 13 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-006 (closed error vocabulary), REQ-011 (counted-failure policy reconciled with the fail-closed decision, counter source stated), REQ-014 (assertions updated without weakening)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/cicd/cicd_server.py`, `tests/mcp_servers/cicd/test_cicd_audit.py`
