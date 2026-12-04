## Goal

Report audit availability in the health body from the client state.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 25): Modify: `/health` reports audit availability from the client state.

## Assumptions

- `UNK-05`: the field name is the health-contract owner's open decision recorded in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (Plan row 61); this row reports through the contract field added by Plan row 4.

## Design decisions

- The health coupling is one source; availability is decided in the contract, not here.

## Alternatives considered

N/A: availability is decided here from nothing today, which the issue requires coupling.

## Implementation
### Target file
`scripts/mcp_servers/health_response.py`

### Procedure
Read the client availability state and report it through the contract field.

### Method
Use the contract field of Plan row 4; no local availability derivation.

### Details
Line 29 imports the health contract (re-measured 2026-12-04); 47 importers within max-bacon 2.



## Compatibility considerations

Health body shape is read by the Agent health reader (Plan row 5).

## Security considerations

Fail-closed reporting: an unavailable Writer must be visible in the health body.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_server_logging_sinks.py -q`.
- Health manifest consistency: `uv run python tools/generate_reference_table.py --type health && uv run python tools/check_docs_quality.py`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/mcp_servers/test_server_logging_sinks.py` — Assert /health reports the availability state. Run `uv run pytest tests/mcp_servers/test_server_logging_sinks.py -q`.

## Completion criteria

`/health` reports the client state through one source and the manifest shows no drift.

## Out of Scope

The READ-tool health wording recorded by Plan row 61.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the health manifest check | Pending | — | — | |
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
- **Requirement ID**: REQ-010 (audit-availability coupling)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/health_response.py`
