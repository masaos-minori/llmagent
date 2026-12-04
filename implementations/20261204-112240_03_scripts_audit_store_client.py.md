## Goal

Create the consumer-facing client as the only append path, with the unavailable state and caller identity.

## Scope
**Release unit**: A client

Phase 2 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 03): Create: the consumer-facing client module, the only append path, the unavailable state, caller identity.

## Assumptions

- `SHARED-009`: there is no runtime Writer to reach, so assertions run against the stand-in fixture from Plan row 1.
- The client lives in `scripts/audit_store/`, the package Plan `auditsql002` declares as a leaf that imports nothing from `agent`, `mcp_servers`, `rag`, or `db`; `agent` and `mcp_servers` may both import it.

## Design decisions

- One entry point per process: the client is the only place that knows the store, the shape, the vocabulary, and the unavailable state; a consumer builds no record and chooses no failure behavior.
- Failure behavior is a caller-visible state, not a log line; `AuditUnavailableError` in `scripts/agent/tool_exceptions.py` is the precedent the client state replaces.

## Alternatives considered

N/A: `scripts/shared/` cannot host the client because `shared` may not import `db` and the client's store side depends on the `audit_store` store.

## Implementation
### Target file
`scripts/audit_store/client.py` (new)

### Procedure
Implement the client as the only append path, reading the shape and vocabularies from the contract defined by Plan `auditsql002`, with the explicit failure state and caller identity.

### Method
Provide one append function that takes the contract record shape and the caller identity; return or raise the unavailable state when the Writer cannot be reached; expose no second write path.

### Details
`rules/persisted-schema-change.md` applies to the store side; the client itself adds no schema. The contract plan's `audit_store` package (`__init__.py`, `ddl.py`, `events.py`, `identity.py`, `store.py`) exists; `client.py` (new) is the only new module.

### Companion test files
- `tests/audit_store/test_client.py` (new)
  - Procedure: Red line: assert that an append failure raises the typed unavailable state before the audit-required operation runs; the assertion must fail before the client method exists and pass after it.
  - Validation: `uv run pytest tests/audit_store/test_client.py -q`.

## Compatibility considerations

Every consumer row of this Plan imports this module; no consumer may keep a local record shape.

## Security considerations

Fail-closed per ADR-018 Decision 7 and INV-04: a failed audit-required append is refused, never silently dropped; the no-SQL API and the ADR-018 peer-credential check caller identity are the approved contract.

## Rollback considerations

Revert the commit; the module has no existing caller yet.

## Validation plan

- `uv run pytest tests/audit_store/ -q`: passes against the red line; asserts one append path, unavailable state, caller identity, no local shape, no file write.
- `PYTHONPATH=scripts uv run lint-imports`: 10 or more contracts, 0 broken.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The red line in `tests/audit_store/test_client.py` passes and no consumer resolves an audit sink except through this module.

## Out of Scope

The store contract itself (Plan `auditsql002`); the transport, permission, and identity implementation approved in ADR-018, which this Plan only applies.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Pass the red line asserted by `tests/audit_store/test_client.py` (Plan row 2, covered by Plan row 1's document) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the import-layer contract check | Pending | — | — | |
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
- **Requirement ID**: REQ-001 (single audit-domain entry point), REQ-002 (failure and unavailability states), REQ-009 (caller identity passed once)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/audit_store/client.py` (new), `tests/audit_store/test_client.py` (new)
