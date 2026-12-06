## Goal

Stop swallowing audit failure at the git boundary and move the condition fields to the contract shape.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 34): Modify: `_audit_log_safe()` no longer swallows audit failure, and the optional condition fields move to `details_json`.

## Assumptions

- A swallowed failure is a missing record.

## Design decisions

- Failure behavior is a caller-visible state; the shape is decided by the contract, not here.

## Alternatives considered

N/A: keeping the swallow keeps a silent-success path.

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`

### Procedure
Make `_audit_log_safe()` (line 192) report the failure state, and move the optional condition fields to `details_json`.

### Method
Remove the swallowing wrapper behavior; map condition fields onto the contract shape fields rather than a local dict.

### Details
The `bandit` `B101` finding at line 392 is pre-existing.

### Companion test files
- `tests/mcp_servers/git/test_git_security_compliance.py`
  - Procedure: Assert no swallowed audit failure and the `details_json` condition fields.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q`.

## Compatibility considerations

Entry file; the highest-impact MCP test consumer.

## Security considerations

Fail-closed per ADR-018 INV-04.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

No swallowed audit failure remains and the condition fields are asserted in the contract shape.

## Out of Scope

The git protection pipeline, a reference row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/mcp_servers/git/git_server.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/git/test_git_security_compliance.py: 78 passed |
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
- **Requirement ID**: REQ-002 (failure and unavailability states), REQ-005 (one record shape), REQ-011 (counted-failure policy reconciled with the fail-closed decision)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/git/git_server.py`, `tests/mcp_servers/git/test_git_security_compliance.py`
