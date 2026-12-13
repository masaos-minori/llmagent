## Goal
- Let the socket writer tell a lost reply from an unreachable Writer: raise the unknown error when the request was
  sent and no reply came after the single resend, and accept the persisted reply (REQ-004; AC-5, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_exchange` and `append` in `scripts/audit_store/socket_writer.py` (the first 120 lines), and the import of
  the error from `scripts/audit_store/client.py`.
- Out of scope: the connection handling and reconnect rule, the status cache, `hello`, the frame codec.

## Assumptions
- The resend stays, and it is now safe because the Writer acknowledges a duplicate with identical content as persisted
  (Plan D-4).
- A failure before the send completes cannot have written anything, so it keeps the plain `AuditUnavailableError`; only
  a failure after the send is unknown (AC-5).
- `append` currently reads `ok` and `record_hash` only, so the persisted field is accepted without a new branch: the
  same reply shape already returns the hash.

## Design decisions
- `_exchange` returns the reply together with whether the send completed in the attempt that produced the failure, so
  the decision is a return value rather than instance state; instance state would be read after the lock is released
  and could belong to another thread.
- Keep the plain error for an unreachable Writer, so the about 20 handlers that catch it keep their current behavior.

## Alternatives considered
- Raising the unknown error for every send failure: rejected, a connection that never carried the request wrote
  nothing, and reporting it as unknown would over-report.

## Implementation
### Target file
`scripts/audit_store/socket_writer.py`

### Procedure
- Change `_exchange` to return the reply and a `sent` flag for the attempt that failed, and update its two call sites
  at lines 115 and 154 to read the pair; keep the at-most-once reconnect rule and the same exceptions. `hello` is sent
  through `_send_receive` in `_open` and is not affected.
- In `append`, when the exchange produced no reply, raise `AuditAppendUnknownError` when the send completed and keep
  `AuditUnavailableError` when it did not.
- In `append`, when a reply arrives with `error` equal to `proto.ERR_APPEND_UNKNOWN`, raise `AuditAppendUnknownError`.
- Accept a persisted reply: the reply already carries `ok` and `record_hash`, so the existing return path returns the
  stored hash; add no interpretation of the `persisted` flag here.
- Import `AuditAppendUnknownError` from `scripts/audit_store/client.py`.

### Method
- The unknown decision is made once, at the end of the exchange, from what the attempt actually did.
- Step 3b addition (20261213): the message of the unknown error names the code on the reply branch, because
  `tests/audit_store/test_socket_writer.py` matches the code text for every member of `REPLY_ERRORS`.

### Details
- Module size 7372 B plus a few lines: no size-gate risk.
- Step 3b addition (20261213): the module docstring's paragraph states that every failure raises
  `AuditUnavailableError`, which became incomplete once the subclass is raised, so one sentence naming the unknown case
  was added. Not in the procedure's code block; recorded as an addition.

## Compatibility considerations
- Rows 1 and 7 must be in place for the code and the error to exist; the module lands in the same commit as row 9's
  tests.
- The reply-timeout test in `tests/audit_store/test_socket_writer.py` (lines 162-172) changes its assertion in row 9,
  because the send completes there and the failure becomes an unknown append. The reconnect test at lines 183-195
  still passes unchanged, since that attempt never sends.

## Security considerations
- No new boundary: the same authenticated socket and the same single resend rule.

## Rollback considerations
- Revert the commit; the client class must be reverted with it.

## Validation plan
- `uv run pytest tests/audit_store/test_socket_writer.py -v` with the tests from row 9
- `uv run pytest tests/audit_store tests/integration -k audit -q`
- `uv run ruff format --check scripts/audit_store/socket_writer.py`, `uv run ruff check scripts/audit_store/socket_writer.py`,
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`,
  `uv run bandit -r scripts/ -c pyproject.toml -ll`

## Completion criteria
- A lost reply after a completed send raises `AuditAppendUnknownError`; a connection or send failure and every other
  typed refusal raise `AuditUnavailableError`; the persisted reply returns the stored hash.

## Out of Scope
- The emission guard's behavior (row 10 proves it stays set).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Return the send flag from `_exchange` and update the call sites | Completed | — | 20261213-125036 | Files: scripts/audit_store/socket_writer.py; stale check clean; _exchange returns (reply, sent) via the new _sent_receive helper; both call sites read the pair; at-most-once reconnect rule and the same exceptions kept; hello path in _open untouched |
| 2 | Raise the unknown error in `append` for the two cases | Completed | — | 20261213-125036 | append raises the unknown error for an append_unknown reply and for a lost reply after the send; keeps the plain error when the send did not complete; persisted reply returns the stored hash through the existing path with no flag interpretation |
| 3 | Add or update tests per Validation plan (row 9) | Completed | — | 20261213-125036 | tests landed in cycle 09; 38 passed five times |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261213-125036 | gates pass (ruff, mypy 746 files, lint-imports 10 kept, bandit unchanged Medium 8/High 35, module size ALL OK); full suite runs once at end of batch. Steps 5-6 N/A: no documentation row |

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
- **Requirement ID**: `REQ-004` (the socket writer's unknown-append reporting)
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182918_auditack001_audit-append-uncertainty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012527
- **Related target files**: `scripts/audit_store/socket_writer.py`
