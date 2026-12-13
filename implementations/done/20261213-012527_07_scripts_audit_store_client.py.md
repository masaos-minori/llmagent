## Goal
- Add the typed unknown-append error as a subclass of the existing unavailable error, so existing handlers keep
  working while a caller can tell an unknown append from a clean refusal (REQ-004; AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the exception section of `scripts/audit_store/client.py` around `AuditUnavailableError` at line 42.
- Out of scope: `AuditClient.append` (lines 165-182), the caller-facing response codes, the server-specific
  audit-failure policies, the emission guard.

## Assumptions
- About 20 modules catch `AuditUnavailableError`, so a subclass is the only change those handlers need; the subclass
  is catchable as the parent (AC-5).
- `AuditClient.append` passes the writer's exception through, so no change is needed in the client method itself; the
  socket writer raises the new class (row 8).
- Cross-plan overlap: no other Plan targets this module.

## Design decisions
- Keep the class in `client.py` rather than in `socket_writer.py`, because the client module is the public surface the
  other modules import, and the socket writer already raises the parent from there.
- Docstring states the distinction plainly: the record may exist, the outcome is not known.

## Alternatives considered
- Reusing `AuditUnavailableError` with a different message: rejected, a caller that must decide whether the record
  exists needs a type, not a message.

## Implementation
### Target file
`scripts/audit_store/client.py`

### Procedure
- Add `class AuditAppendUnknownError(AuditUnavailableError)` (new) directly after `AuditUnavailableError`, with the
  docstring: the append was sent and the outcome is unknown, so the record may already exist.
- Do not change the parent class or any handler.

### Method
- No behavior change in this module: it defines the type the socket writer raises.

### Details
- Module size 8424 B plus a few lines: no size-gate risk.

## Compatibility considerations
- Every existing `except AuditUnavailableError` handler keeps working; the new class is used only by the socket writer
  and the tests in row 9.
- `scripts/audit_store/socket_writer.py` imports the error from this module, so row 7 lands before row 8 in the same
  commit.

## Security considerations
- No boundary change; an error type only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_socket_writer.py -v` with the hierarchy check from row 9
- `uv run ruff format --check scripts/audit_store/client.py`, `uv run ruff check scripts/audit_store/client.py`,
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`

## Completion criteria
- `AuditAppendUnknownError` (new) subclasses `AuditUnavailableError`, and a handler that catches the parent catches the
  subclass.

## Out of Scope
- Mapping the error to caller-facing response codes (the Plan's follow-up).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `AuditAppendUnknownError` (new) (new) after the parent | Completed | — | 20261213-125036 | Files: scripts/audit_store/client.py; stale check clean; subclass added directly after the parent, parent and handlers unchanged. Steps 5-6 N/A: no documentation row |
| 2 | Add or update tests per Validation plan (row 9 owns the hierarchy check) | Completed | — | 20261213-125036 | hierarchy check landed in cycle 09 (caught through the parent name); 38 passed in test_socket_writer, stable over five runs |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261213-125036 | gates pass (ruff, mypy 746 files, lint-imports 10 kept); full suite runs once at end of batch |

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
- **Requirement ID**: `REQ-004` (the typed unknown-append error)
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182918_auditack001_audit-append-uncertainty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012527
- **Related target files**: `scripts/audit_store/client.py`
