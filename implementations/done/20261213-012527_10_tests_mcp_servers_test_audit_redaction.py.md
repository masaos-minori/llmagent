## Goal
- Pin the emission guard after an ambiguous append: the flag stays set, and a second emit writes nothing and warns
  (REQ-005; AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `TestAuditEmission` (lines 42-86) in `tests/mcp_servers/test_audit_redaction.py`; one new test.
- Out of scope: `scripts/mcp_servers/audit.py`, which the Plan lists as read-only; the redaction tests; the existing
  guard tests at lines 64-76.

## Assumptions
- `AuditEmission.emit` sets the flag before the append, so an unknown append leaves it set by construction; the test
  proves the behavior rather than the ordering (Plan Background).
- The existing "second emit writes nothing and warns" test uses a client fixture that records events, so the new test
  uses the same fixture and a fault-injection client that raises `AuditAppendUnknownError`.

## Design decisions
- Assert the flag and the warning through the same `caplog` pattern the existing test uses, so the pair of assertions
  reads as one behavior.

## Alternatives considered
- N/A: this row only adds one test for an untested behavior.

## Implementation
### Target file
`tests/mcp_servers/test_audit_redaction.py`

### Procedure
- Add `test_the_guard_stays_set_after_an_unknown_append` (new) in `TestAuditEmission`:
  - build the emission with the client fixture whose `append` raises `AuditAppendUnknownError`;
  - call `emit` and assert the call raised; assert `emission.emitted is True`;
  - with `caplog.at_level(logging.WARNING, logger=audit_module.__name__)`, call `emit` a second time and assert it
    returns `False`, that the recorded events stay at one (the first attempt, or zero when the fault client records
    nothing), and that a "second audit emission" warning was logged.

### Method
- Reuse the module's `_emission` helper and the `audit` fixture; the fault client is the existing fixture with its
  `append` patched to raise.

### Details
- Do not change the existing guard tests; the new test is the case the plan says is untested.

## Compatibility considerations
- Row 7 must define the error the test raises; run after it.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/test_audit_redaction.py -v`
- `uv run ruff format --check tests/mcp_servers/test_audit_redaction.py`, `uv run ruff check tests/mcp_servers/test_audit_redaction.py`,
  `uv run mypy tests/mcp_servers`

## Completion criteria
- After an unknown append the guard stays set, a second emit writes nothing, and the warning is logged.

## Out of Scope
- Changing `scripts/mcp_servers/audit.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the guard test after an unknown append | Completed | — | 20261213-125149 | Files: tests/mcp_servers/test_audit_redaction.py; stale check clean; guard test in TestAuditEmission using the existing writer.set_append_error seam; records asserted at 0 because the fault client records nothing |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261213-125149 | 44 passed; ruff format/check pass, test taxonomy pass, mypy reports no finding in this file (535 pre-existing findings elsewhere in tests/mcp_servers); full suite runs once at end of batch. Steps 5-6 N/A: no documentation row |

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
- **Requirement ID**: `REQ-005` (the emission guard stays set after an unknown append)
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182918_auditack001_audit-append-uncertainty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012527
- **Related target files**: `tests/mcp_servers/test_audit_redaction.py`
