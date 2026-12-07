## Goal
- Define the maintenance request vocabulary as typed kinds and typed arguments, so the Writer can serve retention work without ever accepting a statement string (REQ-002, maintenance-only request set; REQ-008, fixed typed commands).

## Scope
**Release unit**: N/A: not part of a release unit

- The new module `scripts/audit_store/maintenance_protocol.py` (new): kinds, argument fields, reply fields. The frame codec and the reply-code set are reused from `scripts/audit_store/ipc_protocol.py` and are not changed.

## Assumptions
- The runtime `REQUEST_KINDS` stays the three-kind set; `tests/audit_store/test_ipc_protocol.py::test_request_kinds_are_append_only` pins it.
- Hold scope grammar is `all` or `stream:<stream_id>` (the Plan's assumption, falsifiable by the owner naming another grammar before this module is written).
- The maintenance socket reuses the same frame format (4-byte length plus an `orjson` object) as the runtime socket; only the kind vocabulary differs.
- The retention window and the batch size are configuration values read by the caller, not request fields; the key names are introduced by row 15 (`scripts/audit_store/writer_config.py`), so this document does not name them as symbols it creates.

## Design decisions
- Maintenance kinds live in their own module rather than being added to `REQUEST_KINDS`, because that set is the guarantee that the runtime path is append-only by construction.
- Every argument is a named typed field: `stream_id`, `hold_id`, `scope`. There is no field whose value could be read as SQL, so no parser is needed. The retention window and the batch size are not request fields: they come from the Writer configuration, so a request cannot widen a purge past the configured bound.
- Replies carry counts and findings as plain fields (`deleted`, `blocked`, `batches`, `findings` with `stream_id`, `event_seq`, `reason`), which is what the operator commands and the tests need; the reply codes come from the existing closed set.

## Alternatives considered
- One protocol module with a second kind set: rejected, the runtime test pins the closed set and the two sockets must refuse each other's kinds, so the separation has to be visible in the module boundary.
- A free-form `arguments` dict: rejected, it would allow an unexpected key to carry SQL, which AC-8 forbids.

## Implementation
### Target file
`scripts/audit_store/maintenance_protocol.py` (new)
### Procedure
- Module docstring: the maintenance request set, the kinds, and the statement that no argument can carry SQL.
- `MAINTENANCE_KINDS` (new): `purge`, `verify`, `hold`, `release` as module constants (`KIND_PURGE` (new), `KIND_VERIFY` (new), `KIND_HOLD` (new), `KIND_RELEASE` (new)).
- `MAINTENANCE_ARGS` (new): kind to allowed argument names; an unknown argument name is refused.
- `parse_maintenance_request` (new): takes a decoded payload, returns the kind and its typed arguments, raises the protocol error for an unknown kind or an unknown or mistyped argument.
- `maintenance_reply` (new): builds the ok reply with the result fields; the error path uses `ipc_protocol.error_reply`.
### Method
- Import the codec helpers from `audit_store.ipc_protocol` (`decode_payload`, `encode_frame`, `ok_reply`, `error_reply`, `ProtocolError`) and the `.importlinter` contract holds: `audit_store` is a leaf that imports `shared` only.
- No async here: the module is pure data validation, the server owns the connection and the worker owns the execution.
### Details
- Argument types: `stream_id` and `hold_id` are non-empty strings; `scope` is `all` or `stream:<stream_id>`. The retention window and the batch size are read from configuration by the caller, not from the request.
- `verify` takes no arguments beyond the optional `stream_id`; a `verify` with a bounded depth comes from configuration, not from the request.
- The kind `release` requires `hold_id`; `hold` requires `scope`.

## Compatibility considerations
- `tests/audit_store/test_ipc_protocol.py` keeps its pinned sets unchanged; the new module has its own test companion.
- The operator command module reads the kinds from this module, so the names here are the contract the CLI depends on.

## Security considerations
- Refusal by construction: an unknown kind or argument is `bad_request`, and a peer outside the maintenance allow-list is `unauthorized` at the connection layer.
- No SQL surface: the module never builds a statement, so a payload cannot reach the authorizer as text.

## Rollback considerations
- Revert the commit; the module is new, so removal is a single file deletion.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_protocol.py -q`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`; `uv run lint-imports` keeps the layer contract.

## Completion criteria
- The four kinds and their typed arguments parse and refuse as specified, no argument name can carry SQL, and the runtime request set is untouched.

## Out of Scope
- The connection and its authorizer, the retention and integrity algorithms, the second listener, and the operator commands.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-002` (maintenance-only kinds on their own vocabulary), `REQ-008` (fixed typed arguments, no raw SQL)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/maintenance_protocol.py`, `tests/audit_store/test_maintenance_protocol.py`

### Companion test files
- `tests/audit_store/test_maintenance_protocol.py` (new)
  - Procedure: model it on `tests/audit_store/test_ipc_protocol.py`; cover each kind, an unknown kind, an unknown argument, a mistyped argument, the hold scope grammar, and a reply with counts and findings.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_protocol.py -q` passes.
