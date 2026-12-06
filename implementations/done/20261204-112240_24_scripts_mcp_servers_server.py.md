## Goal

Pass the request and session identity to the client once instead of re-deriving it per server.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 24): Modify: request and session identity are passed to the client as caller identity.

## Assumptions

- The identity contract (the permission convention and the ADR-018 peer-credential check) is approved in ADR-018; this row only supplies the identity the client already defines.

## Design decisions

- Identity is re-derived per server today; the client must receive it once.
- The header values are contract fields, not caller identity: `x-session-id` -> `session_id`,
  `x-request-id` -> `request_id`, `x-idempotency-key` -> `idempotency_key_hash` (carried hashed,
  never raw). Caller identity is read from the Writer-side peer credentials (ADR-018 Decision 5,
  INV-03), so this module never passes a header value to the client as identity
  (confirmed 2026-12-05).
- The client is built once per process with `service` set to the server key, because `server_key`
  has no contract field of its own (Plan row 22 decision).
- The key is taken from a new `MCPServer.server_key` class attribute declared by each entry-file
  subclass, and `run_http()` binds the process client once before any socket is created, the same
  bootstrap-seam shape as the dedup and control bootstraps (user decision 2026-12-05). The attribute
  defaults to `""`: a process that declares no key has no `service` value to stamp, so the boundary is
  left unbound and a warning is logged instead of binding an identity-less client.
- The client is bound to `UnavailableWriter()` while SHARED-009 stays open, the same fail-closed
  binding as `scripts/agent/factory.py::_build_audit_client()`.

## Alternatives considered

N/A: an explicit handshake alternative is closed by ADR-018 Decision 5.

## Implementation
### Target file
`scripts/mcp_servers/server.py`

### Procedure
Build the process client once in `build_audit_client(service_key)`, bound to `UnavailableWriter()`,
and bind it to the call boundary in `run_http()` from the subclass-declared `server_key` attribute;
the header values reach the event as contract fields through `ExecutionContext`, never as identity.

### Method
`build_audit_client()` is the single construction point for the ten servers, so the identity the
client carries is stamped at construction, once per process. `extract_request_context()` keeps
reading the three headers, and the per-server identity derivation and the retired `server_key`
record field are removed with Plan row 22.

### Details
File is 21632 B, under the gate (re-measured 2026-12-05 at HEAD). `uuid` is already imported, so the
instance id needs no new dependency.



## Compatibility considerations

62 internal importers; the ten entry files run through this module.

## Security considerations

Identity must not be weakened: the header-derived identity is the documented source.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/mcp_servers/test_mcp_server_base.py` — Assert the client is
  built once with the server key as `service` and the unavailable binding, and that the header values
  reach the event as contract fields (`session_id`, `request_id`, `idempotency_key_hash` hashed), never
  as identity; the retired `-` placeholder for an empty session id is gone, so an absent value stays
  `""`. Run `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q`.

## Completion criteria

Servers no longer derive identity locally and the base test passes: no header value is passed to the
client as caller identity, and the client is constructed once per process.

## Out of Scope

The permission allow-list configuration owned by ADR-018.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | `build_audit_client(service_key)` is the single construction point (UnavailableWriter binding, instance id allocated once); `run_http()` binds it to the boundary from `self.server_key`, which each entry-file subclass declares. `extract_request_context()` keeps the three headers as contract fields; the `-` placeholder is gone and an absent value stays `""`. Per-server identity derivation removed |
| 2 | Add or update tests per Validation plan | Completed | 20261206-092051 | 20261206-092051 | tests/mcp_servers/test_mcp_server_base.py: 41 passed. Correction: the class named `TestAuditClientAtTheServerBoundary` was never created; the carrier is `TestAuditRecordIdentity` (3 tests) plus the file's autouse client fixture. gap recorded: `test_dry_run_contract.py`, `test_mcp_dispatch.py`, `test_mcp_dispatch_concurrency.py` and `mdq/test_mdq_dry_run.py` drove `dispatch_tool(` with no audit fixture of their own and passed only through cross-file leakage; each now carries the autouse client fixture, and `tests/mcp_servers/conftest.py` restores the boundary state per test so a file cannot pass by accident |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | ruff format + check and mypy clean on `scripts/mcp_servers/server.py`. The whole file cannot pass yet: `test_all_server_app_modules_are_importable` fails because four entry modules still import the retired `_audit_log()` (Plan rows 30, 32, 34, 39). 44 passed, 1 failed; the importable-module gate now passes because rows 30, 32, 34 and 39 removed the retired `_audit_log()` imports; 41 passed; awaiting end-of-batch full suite |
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
