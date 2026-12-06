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
- Failure behavior is a caller-visible state, not a log line; `AuditUnavailableError` in `scripts/agent/tool_exceptions.py` is the precedent the client state replaces. The client defines the typed state in `scripts/audit_store/client.py` because `audit_store` may not import `agent` (the leaf contract); the Agent definition is replaced by consumer rows.
- Step 3b correction (2026-12-04): caller identity is not a client argument. ADR-018 Decision 5 and INV-03 (`docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` lines 94-95, 226-227) state that identity comes from kernel-supplied `SO_PEERCRED` checked against the allow-list at the Writer and that a caller-supplied identity is never trusted, so `append()` takes no caller argument; identity is read read-only from the Writer side.
- Step 3b correction (2026-12-04): the Writer is reached through the `AuditWriter` seam (append, availability, peer identity only), which is the no-SQL API boundary ADR-018 records as the enforced boundary. The test file does not import `scripts/audit_store/store.py`; it asserts through the shared fixture of Plan row 1. The Plan names no codec module and none exists in the package, so the client reads shape and vocabularies from `audit_store.events` and adds no serialization of its own.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261204-121000 | 20261204-132851 | Files: scripts/audit_store/client.py (AuditClient, AuditWriter seam, AuditUnavailableError) |
| 2 | Pass the red line asserted by `tests/audit_store/test_client.py` (Plan row 2, covered by Plan row 1's document) | Completed | 20261204-121000 | 20261204-132851 | red line confirmed red (ImportError at collection), then tests/audit_store/test_client.py 7 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the import-layer contract check | Completed | 20261206-091131 | 20261206-091131 | mypy clean, lint-imports 10 contracts kept 0 broken, bandit 0 findings, fast gates pass; full suite 17941 passed, 4 skipped, diff-cover 94% of 400 changed lines; detect_stale_references reports new_target_exists for scripts/audit_store/client.py, the file this cycle created, and the finding is out of the gate's scope once the procedure is archived (the gate mapping applies to an open procedure under implementations/*.md) |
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
