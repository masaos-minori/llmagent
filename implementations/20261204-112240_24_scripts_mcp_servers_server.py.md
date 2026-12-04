## Goal

Pass the request and session identity to the client once instead of re-deriving it per server.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 24): Modify: request and session identity are passed to the client as caller identity.

## Assumptions

- The identity contract (the permission convention and the ADR-018 peer-credential check) is approved in ADR-018; this row only supplies the identity the client already defines.

## Design decisions

- Identity is re-derived per server today; the client must receive it once.

## Alternatives considered

N/A: an explicit handshake alternative is closed by ADR-018 Decision 5.

## Implementation
### Target file
`scripts/mcp_servers/server.py`

### Procedure
Read `x-session-id`, `x-request-id`, `x-idempotency-key` and pass them to the client as caller identity.

### Method
Build the identity once at the server boundary and hand it to the client; remove the per-server derivation paths.

### Details
File is 21632 B, under the gate.



## Compatibility considerations

62 internal importers; the ten entry files run through this module.

## Security considerations

Identity must not be weakened: the header-derived identity is the documented source.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/mcp_servers/test_mcp_server_base.py` — Assert the identity reaches the client unchanged. Run `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q`.

## Completion criteria

Servers no longer derive identity locally and the base test passes.

## Out of Scope

The permission allow-list configuration owned by ADR-018.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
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
- **Requirement ID**: REQ-009 (caller identity passed once)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/server.py`
