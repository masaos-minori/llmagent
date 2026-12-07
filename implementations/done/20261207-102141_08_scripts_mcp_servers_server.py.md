## Goal
Bind each MCP process's audit client to the socket-backed Writer instead of `UnavailableWriter` (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit
`scripts/mcp_servers/server.py` only: `build_audit_client` and its import, docstring and the nearby comment.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan.
- `build_audit_client(service_key)` is the single construction point, called at server start; it is shared by every MCP server, so the change is high blast radius but one function.
- The file is 24275 B, so the added lines stay under the 32768 B module-size gate.
- MCP children use the socket path constant, because their environment does not carry the override.

## Design decisions
- Change only the writer argument, the import, the docstring and the comment that says the binding is replaced when the Writer seam closes.

## Alternatives considered
N/A: one construction point, one argument.

## Implementation
### Target file
`scripts/mcp_servers/server.py`
### Procedure
1. Replace the import of `UnavailableWriter` with the socket-backed Writer and the resolver from `audit_store.socket_writer`, keeping `AuditClient` from `audit_store.client`.
2. In `build_audit_client`, build the client over the socket-backed Writer for the resolved socket path, keeping `service=service_key` and the instance id.
3. Update the docstring and the comment near the `configure_audit_client` call: the Writer is a separate process and a missing Writer refuses appends with `AuditUnavailableError`; drop the statements that no Writer transport exists.

### Method
Edit one function, its import and two comments; `MCPServer.run_http` (cyclomatic grade C, pre-existing) is not touched.

### Details
- The call site at server start (`configure_audit_client(build_audit_client(self.server_key))`) is unchanged.

## Compatibility considerations
No signature change; tests replace the client through `configure_audit_client` and are unaffected.

## Security considerations
N/A: refusal on an unavailable Writer is unchanged; identity is Writer-derived.

## Rollback considerations
N/A: revert the commit; the previous binding restores today's behavior.

## Validation plan
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on `scripts/mcp_servers/server.py`.
- `uv run pytest tests/mcp_servers -q` and, after the integration row, `uv run pytest tests/integration/test_audit_writer_roundtrip.py -q`.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `build_audit_client` binds the socket-backed Writer and no longer references `UnavailableWriter` (REQ-006).
- The MCP server tests pass (REQ-006).

## Out of Scope
- The Agent binding site and any other server behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | validated: ruff, mypy, bandit, lint-imports, targeted tests, full suite (1 inherited failure outside this plan), diff-cover 98% |
| 2 | Add or update tests per Validation plan | Completed | 20261207-110826 | 20261207-110826 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-110826 | 20261207-110826 |  |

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
- **Requirement ID**: REQ-006 (bind the socket-backed Writer in every MCP server)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `scripts/mcp_servers/server.py`
