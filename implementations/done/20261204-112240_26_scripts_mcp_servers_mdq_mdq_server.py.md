## Goal

Register the mdq exception-class vocabulary in the shared registry and report the registry values.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 26): Modify: `error_type` reports the shared vocabulary instead of exception class names.

## Assumptions

- The exception-class-name set in this file is the set to register in the shared registry (`scripts/audit_store/events.py`).

## Design decisions

- Per-server vocabularies are registered in the shared registry, not duplicated.

## Alternatives considered

N/A: duplication is the state the single-authority rule forbids.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_server.py`

### Procedure
Replace the exception class names with the registered shared-vocabulary values.

### Method
Read `ERROR_CODES` from the shared registry; keep the classification behavior for existing codes.

### Details
9426 B headroom under the 32768 B gate (re-measured 2026-12-04); rebuild required for the entry file.



## Compatibility considerations

Entry file; the registry registration is shared with Plan row 22.

## Security considerations

N/A: vocabulary values.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_error_taxonomy.py -q`.
- `uv run python tools/check_module_size.py`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/mcp_servers/mdq/test_mdq_error_taxonomy.py` — Assert the shared vocabulary values instead of exception class names. Run `uv run pytest tests/mcp_servers/mdq/test_mdq_error_taxonomy.py -q`.

## Completion criteria

No exception class name is emitted as `error_type` and the taxonomy test passes.

## Out of Scope

The taxonomy gate test additions beyond this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/mcp_servers/mdq/mdq_server.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/mdq/test_mdq_error_taxonomy.py: 19 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the module-size gate | Completed | 20261206-091113 | 20261206-091113 | gates pass; full suite 17941 passed, 4 skipped; diff-cover 94% of 400 changed lines, above the 90 gate |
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
- **Requirement ID**: REQ-006 (closed error vocabulary)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/mdq/mdq_server.py`
