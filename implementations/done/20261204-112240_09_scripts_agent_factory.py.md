## Goal

Make the factory build the client and pass it to the gateway, removing the file-path sink construction.

## Scope
**Release unit**: C Agent emitters

Phase 4 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 09): Modify: build the client instead of the audit logger, and pass it to the gateway.

## Assumptions

- `SHARED-009`: no runtime Writer exists, so construction is asserted against the stand-in fixture.

## Design decisions

- `_build_audit_logger()` is the current sink construction and the only place the file path is used, so the factory becomes the single construction point.

## Alternatives considered

N/A: keeping a file-path sink contradicts the retired config key (Plan rows 10 and 11).

## Implementation
### Target file
`scripts/agent/factory.py`

### Procedure
Replace `_build_audit_logger()` with the client construction and pass the client to `RepositoryGateway`.

### Method
Construct the client from `scripts/audit_store/` and inject it through the service slot of Plan row 8; remove the `audit_log_file` read that the retired key no longer provides.

### Details
Line 78 defines `_build_audit_logger()`, line 361 calls it, line 380 passes `audit_logger=...` to `RepositoryGateway`; the gateway side is Plan row 13.

### Companion test files
- `tests/agent/test_agent_factory.py`
  - Procedure: Assert the client is built in place of the audit logger.
  - Validation: `uv run pytest tests/agent/test_agent_factory.py -q`.

## Compatibility considerations

501 internal importers; the factory is the construction surface for every Agent consumer.

## Security considerations

N/A: construction wiring; the fail-closed behavior sits in the client.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_agent_factory.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The factory builds no audit logger and the retired config key is no longer read here.

## Out of Scope

The config key retirement itself (`scripts/agent/config_dataclasses.py`, Plan row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/factory.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_agent_factory.py: 60 passed |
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
- **Requirement ID**: REQ-001 (single audit-domain entry point), REQ-002 (failure and unavailability states), REQ-013 (audit-log file paths retired)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`
