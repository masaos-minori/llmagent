## Goal

Convert the audit service slot to the client slot so consumers resolve the sink through one entry point.

## Scope
**Release unit**: C Agent emitters

Phase 4 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 08): Modify: the `audit_logger` service slot becomes the client slot.

## Assumptions

- `SHARED-009`: the client has no runtime Writer; the slot must still represent the unavailable state.

## Design decisions

- Consumers resolve the sink through this slot, so the unavailable state must be representable in its type.

## Alternatives considered

N/A: an injected `Logger` slot is the state the Plan replaces.

## Implementation
### Target file
`scripts/agent/context.py`

### Procedure
Replace the `audit_logger: Logger` service slot with the client slot.

### Method
Type the slot as the client defined by Plan row 3 (`scripts/audit_store/client.py`); no consumer takes its own audit logger after the change.

### Details
Lines 361, 378, 388 hold the current `audit_logger: Logger` slots. `scripts/agent/factory.py` (Plan row 9) builds the client; `scripts/agent/repository_gateway.py` (Plan row 13) reads it through this slot.



## Compatibility considerations

372 internal importers read the service slot; the slot rename touches every consumer row of Phase 5.

## Security considerations

Fail-closed: the slot must not default to a silent success path when the client is unavailable.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_context.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/agent/test_context.py` — Assert the slot holds the client and can represent the unavailable state. Run `uv run pytest tests/agent/test_context.py -q`.

## Completion criteria

The slot holds the client, no `audit_logger` slot remains, and the test passes.

## Out of Scope

Sink construction (`scripts/agent/factory.py`, Plan row 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/context.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_context.py: 19 passed |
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
- **Requirement ID**: REQ-001 (single audit-domain entry point), REQ-002 (failure and unavailability states)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/context.py`
