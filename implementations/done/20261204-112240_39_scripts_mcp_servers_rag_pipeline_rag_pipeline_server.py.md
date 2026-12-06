## Goal

Make the rag_pipeline entry file report the unavailable state through the shared boundary.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 39): Modify: the call boundary reports the explicit unavailable state.

## Assumptions

- This entry file calls `_audit_log()` directly at line 263, so the boundary state must reach it.

## Design decisions

- Failure behavior is a caller-visible state, not a log line.

## Alternatives considered

N/A: a silent continue at the entry boundary is the state the Plan removes.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

### Procedure
Report the explicit unavailable state at this entry file's call boundary.

### Method
Use the boundary path from `scripts/mcp_servers/dispatch.py` and the identity from `scripts/mcp_servers/server.py`.

### Details
One of the ten entry files, `deploy/build_binaries.sh` `ENTRIES` line 169; rebuild required.



## Compatibility considerations

Entry file.

## Security considerations

Fail-closed per ADR-018 INV-04.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` — Assert the unavailable state at the entry boundary. Run `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py -q`.

## Completion criteria

The entry file reports the boundary state without local handling.

## Out of Scope

The no-auto-retry rule wording in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, owned by Plan `auditsql004`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py: 33 passed |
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
- **Requirement ID**: REQ-002 (failure and unavailability states), REQ-009 (caller identity passed once)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
