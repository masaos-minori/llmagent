## Goal

Turn the MCP-side audit module into a consumer of the client and the contract.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 22): Modify: `AuditRecord` and `AuditEmission` become consumers of the client and the contract; `error_type` reads the shared vocabulary.

## Assumptions

- `mcp_servers` may not import an Agent-side module, so the client is reached through `scripts/audit_store/` (import-layer contract).

## Design decisions

- Per-server vocabularies are registered in the shared registry, not duplicated, per the single-authority rule in `skills/DESIGN.md` Shared Vocabulary.
- `AuditRecord` is removed rather than reshaped: the module defines no shape, so `build_event()` returns the contract event and `AuditEmission` appends through the client passed to it (confirmed 2026-12-05).
- `server_key` is not a contract field; it is the `service` value the client stamps, so the client is built per process with the server key and the record field is dropped (confirmed 2026-12-05).
- The retired `detail` key=value string is parsed into `details_json` entries under the existing `mcp_tool_exec` allow-list keys; the optional condition and target fields stay as string values.
- Tests bind the client through `tests.conftest.build_audit_fixture(service=<server key>)`; no `tests/mcp_servers/conftest.py` is created because no Plan row covers it.

## Alternatives considered

N/A: the MCP-side shape and vocabulary must not be defined here.

## Implementation
### Target file
`scripts/mcp_servers/audit.py`

### Procedure
Replace the local `AuditRecord` (line 56) and `_audit_log()` (line 139) definitions with the contract shape and the client append; read `error_type` from the shared registry (`scripts/audit_store/events.py`).

### Method
Keep redaction behavior; `AuditEmission` (line 272) becomes a thin consumer that passes identity to the client.

### Details
All ten servers reach the record through this boundary; lines 56, 139, 272, 302 are the current definition points.

### Companion test files
- `tests/mcp_servers/test_audit_redaction.py`
  - Procedure: Assert the client append path and the closed vocabulary.
  - Validation: `uv run pytest tests/mcp_servers/test_audit_redaction.py -q`.

## Compatibility considerations

Three internal importers at max-bacon 2, but every server entry file depends on this boundary.

## Security considerations

Redaction behavior must stay intact through the migration; fail-closed applies to the append.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_audit_redaction.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The module defines no shape or vocabulary of its own and passes redaction tests.

## Out of Scope

Registering the per-server exception-class vocabularies, which each server row owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | `AuditRecord`, `_build_audit_record()` and `_audit_log()` removed; `build_event()` returns the contract event and `AuditEmission(client, ...)` appends through it. Redaction helpers (`hash_query_value`, `redact_url`, `path_identifier`, `_redact_segment`) unchanged; the module is 9169 B, under the 32768 B gate. `server_key` dropped as a record field |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | Asserted against the client append path through `tests.conftest.build_audit_fixture(service="web_search")`; 46 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | ruff format + check and mypy clean. Import-layer contract `mcp_servers must not import from agent` holds: the module imports only `audit_store.events`. The ten entry files that imported `_audit_log()` are migrated by rows 26-39; awaiting end-of-batch full suite |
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
- **Requirement ID**: REQ-001 (single audit-domain entry point), REQ-005 (one record shape), REQ-006 (closed error vocabulary), REQ-009 (caller identity passed once)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/audit.py`, `tests/mcp_servers/test_audit_redaction.py`
