## Goal
Bind the Agent's audit client to the socket-backed Writer instead of `UnavailableWriter` (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit
`scripts/agent/factory.py` only: `_build_audit_client` and its import and docstring.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan.
- `_build_audit_client` is the single construction point for the Agent's `AuditClient` (called once in the factory); no other module builds an Agent client.
- A Writer that is not running gives the same behavior as today: `is_available` is false and every append raises `AuditUnavailableError`.

## Design decisions
- Change only the writer argument and the docstring; `service="agent"` and the per-process instance id stay.

## Alternatives considered
N/A: one construction point, one argument.

## Implementation
### Target file
`scripts/agent/factory.py`
### Procedure
1. Replace the import of `UnavailableWriter` with the socket-backed Writer and the path resolver from `audit_store.socket_writer`, keeping `AuditClient` imported from `audit_store.client`.
2. In `_build_audit_client`, construct the client over the socket-backed Writer for the resolved socket path.
3. Update the docstring: the Writer is a separate process; a missing Writer refuses appends with `AuditUnavailableError` (INV-04); remove the sentence that no Writer exists (SHARED-009 is closed by this Plan).

### Method
Edit the function and its imports; no other function changes.

### Details
- The file is 8710 B; the change adds a few lines.

## Compatibility considerations
No signature change; the returned object is still an `AuditClient`. Tests that replace the client (`configure_audit_client`) are unaffected.

## Security considerations
N/A: the client still refuses when the Writer is unavailable; identity is Writer-derived.

## Rollback considerations
N/A: revert the commit; the previous binding restores today's behavior.

## Validation plan
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run bandit` on `scripts/agent/factory.py`.
- `uv run pytest tests/agent/test_agent_factory.py -q` and, after the integration row, `uv run pytest tests/integration/test_audit_writer_roundtrip.py -q`.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `_build_audit_client` binds the socket-backed Writer and no longer references `UnavailableWriter` (REQ-006).
- The factory tests pass (REQ-006).

## Out of Scope
- The MCP binding site (next row) and any other factory behavior.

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
- **Requirement ID**: REQ-006 (bind the socket-backed Writer in the Agent)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `scripts/agent/factory.py`
