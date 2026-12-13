## Goal
- Reproduce each lost-acknowledgement case against the stub Writer: a reply lost after the send, a reconnect failure,
  a persisted resend, and an unknown reply, and pin the error hierarchy (REQ-004; AC-5, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the fault-injection class in `tests/audit_store/test_socket_writer.py` that uses the `_StubServer` fixture
  (lines 31-70), plus one hierarchy test; the reply-timeout test at lines 162-172 is updated, not replaced.
- Out of scope: the status-cache tests, the frame-limit tests, the path-resolution tests.

## Assumptions
- The stub already answers `None` by closing the connection without a reply, which is the form of a lost
  acknowledgement; no new stub capability is needed.
- The existing reply-timeout test asserts `AuditUnavailableError`; after row 8 the send completed, so that assertion
  moves to the unknown error. This is the only existing assertion that changes.
- The reconnect-failure case is produced by a stub that answers the first append and then refuses the reconnection, so
  the second attempt never sends.

## Design decisions
- Assert each case through the exception type the caller sees, since the requirement is about which error a caller can
  catch.
- Keep the persisted case asserting the returned hash rather than the flag text, which is the client contract.
- Step 3b corrections (adversarial verification, 20261213):
  - "This is the only existing assertion that changes" does not hold: `test_closed_connection_raises_the_typed_error`
    is the same case (the send completed and the reply was lost), so its assertion also moves to the unknown error, and
    the test is renamed `test_closed_connection_raises_the_unknown_error`.
  - The reconnect-failure case is produced with the `monkeypatch` fixture on `socket.socket`, which is this module's
    existing patching style; the procedure's phrasing implied no fixture was needed and would have required a
    `type: ignore[assignment]`.
  - The message of the unknown error names the code, because `test_every_typed_refusal_is_an_unavailable_error` matches
    the code text for every member of `REPLY_ERRORS`, including `append_unknown`.

## Alternatives considered
- N/A: this row only adds fault-injection tests for row 8.

## Implementation
### Target file
`tests/audit_store/test_socket_writer.py`

### Procedure
- Add `test_reply_lost_after_the_send_raises_the_unknown_error` (new): the stub answers `hello` normally and closes
  without a reply for `append`; assert `AuditAppendUnknownError` for `writer.append(...)`.
- Add `test_reconnect_failure_raises_the_plain_error` (new): the first connection answers `hello`, the second
  connection attempt is refused before any send; assert `AuditUnavailableError`, not the unknown error.
- Add `test_persisted_resend_returns_the_stored_hash` (new): the stub answers `hello` and then an
  `ok` reply with `record_hash` and `persisted` true; assert the returned hash and that no error is raised.
- Add `test_unknown_reply_raises_the_unknown_error` (new): the stub answers an
  `error_reply(mod.ERR_APPEND_UNKNOWN)`; assert `AuditAppendUnknownError`.
- Add `test_unknown_error_is_catchable_as_the_unavailable_error` (new): assert the class is a subclass of
  `client.AuditUnavailableError` by catching it through the parent name.
- Update the reply-timeout test (lines 162-172) to assert the unknown error, since the send completed there.

### Method
- Reuse the module's `stub` fixture, `_normal` behavior helper, and `_event`; no new fixture.

### Details
- Keep each behavior function short and read as one case, as the existing tests do.

## Compatibility considerations
- Rows 7 and 8 must land in the same commit; with the module unchanged the new assertions fail.
- The other test modules that parametrize over `REPLY_ERRORS` are unaffected.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_socket_writer.py -v`
- `uv run pytest tests/audit_store tests/integration -k audit -q`
- `uv run ruff format --check tests/audit_store/test_socket_writer.py`, `uv run ruff check tests/audit_store/test_socket_writer.py`,
  `uv run mypy tests/audit_store`
- Run the module five times to confirm the fault-injection cases are deterministic, as the plan's Risks note requires
  for a lost-acknowledgement reproduction.

## Completion criteria
- The four fault-injection cases pass, the hierarchy check passes, and the updated timeout test asserts the unknown
  error.

## Out of Scope
- The Writer-side persisted decision (rows 3 and 5) and the guard test (row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the four fault-injection tests and the hierarchy test | Completed | — | 20261213-125036 | Files: tests/audit_store/test_socket_writer.py; stale check clean; five new tests in TestAppend |
| 2 | Update the reply-timeout assertion | Completed | — | 20261213-125036 | reply-timeout assertion moved to the unknown error; the closed-connection assertion also moved (Step 3b correction, same case); five runs stable, 38 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261213-125036 | ruff format/check pass, test taxonomy pass, mypy clean on this file; full suite runs once at end of batch. Steps 5-6 N/A: no documentation row |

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
- **Requirement ID**: `REQ-004` (the fault-injection reproduction of the unknown append)
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182918_auditack001_audit-append-uncertainty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012527
- **Related target files**: `tests/audit_store/test_socket_writer.py`
