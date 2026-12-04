## Goal

Make the Agent health-body reader consume the audit-availability field from the contract.

## Scope
**Release unit**: B health coupling

Phase 3 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 05): Modify: read the audit-availability field from the contract instead of deriving readiness from the tool catalog only.

## Assumptions

- `SHARED-009`: design-only until the Writer entry resolves.

## Design decisions

- Readiness is decided from one source, the contract field, not from the tool catalog alone.

## Alternatives considered

N/A: the contract-guaranteed fields are parsed here, so a new field must be read here.

## Implementation
### Target file
`scripts/agent/shared/health_models.py`

### Procedure
Read the audit-availability field in `parse_health_body()` and expose it to the readiness decision.

### Method
Parse the new contract field with the same totality rule as the existing contract-guaranteed fields; do not derive availability from any other source.

### Details
The import at `scripts/agent/shared/health_models.py:13` and the documented behavior at line 191 are the current reading points; the upstream field is added by Plan row 4 (`scripts/shared/mcp_health_contract.py`).



## Compatibility considerations

The reader is used by the lifecycle checker and the health service; the parsed value must stay backward compatible for bodies without an audit state.

## Security considerations

Fail-closed reporting: a body that reports an unavailable state must not be read as ready.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_server_logging_sinks.py tests/agent/shared/test_mcp_health_interpretation.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/agent/shared/test_mcp_health_interpretation.py` — Assert the parsed availability value for a body that reports unavailable and one that reports available. Run `uv run pytest tests/agent/shared/test_mcp_health_interpretation.py -q`.

## Completion criteria

The reader reports availability only from the contract field and its assertions pass.

## Out of Scope

The readiness decision itself (`scripts/agent/services/mcp_tool_discovery.py`, Plan row 6).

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
- **Requirement ID**: REQ-010 (audit-availability coupling)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/shared/health_models.py`
