## Goal

Migrate the session-title audit write to the client.

## Scope
**Release unit**: C Agent emitters

Phase 5 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 20): Modify: emits through the client.

## Assumptions

- The write at lines 76-77 is the current audit-logger path.

## Design decisions

- One entry point per process.

## Alternatives considered

N/A: an audit-logger write is the state the Plan removes.

## Implementation
### Target file
`scripts/agent/commands/session_title.py`

### Procedure
Replace the audit-logger write with a client append.

### Method
Build the record with the contract shape and append through the client.

### Details
Lightweight row: two lines, no public-contract change.



## Compatibility considerations

Command module, no cross-layer importer.

## Security considerations

Fail-closed: the unavailable state is reported, not skipped.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`.
- Full validation per `rules/toolchain.md`.
- Test scope outside the frozen table: `tests/agent/commands/test_agent_cmd_session.py` — Assert the record is written through the client. Run `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`.

## Completion criteria

The command has no audit-logger write.

## Out of Scope

Nothing beyond this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/agent/commands/session_title.py |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/commands/test_agent_cmd_session.py: 84 passed |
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
- **Related target files**: `scripts/agent/commands/session_title.py`
