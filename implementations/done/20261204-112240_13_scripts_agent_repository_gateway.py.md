## Goal

Make the gateway a consumer of the client through the service slot instead of its own injected logger.

## Scope
**Release unit**: C Agent emitters

Phase 4 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 13): Modify: read the client through the service slot instead of an injected audit logger.

## Assumptions

- The single-entry rule forbids a consumer taking its own audit sink.

## Design decisions

- The gateway is one consumer; it reads the client through the slot of Plan row 8.

## Alternatives considered

N/A: an injected audit logger is the state the Plan removes.

## Implementation
### Target file
`scripts/agent/repository_gateway.py`

### Procedure
Remove the `audit_logger` parameter and `self._audit_logger`; read the client through the service slot.

### Method
Resolve the client from `ctx.services_required` as the other consumers do.

### Details
The factory passes the client through the gateway construction (Plan row 9).



## Compatibility considerations

One consumer, the gateway; the constructor signature change is the public surface.

## Security considerations

Fail-closed: a client failure is reported through the caller-visible state.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_repository_gateway.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/agent/test_repository_gateway.py` — Assert the gateway writes through the client, not an injected logger. Run `uv run pytest tests/agent/test_repository_gateway.py -q`.

## Completion criteria

The gateway has no audit logger member and its test passes.

## Out of Scope

The slot type change (Plan row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/repository_gateway.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_repository_gateway.py: 16 passed |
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
- **Requirement ID**: REQ-001 (single audit-domain entry point), REQ-005 (one record shape)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/repository_gateway.py`
