## Goal
- Answer the append with the two states the store can now distinguish: a persisted resend is acknowledged with the
  stored hash and `persisted` true, and a timeout is classified by whether the job was already running (REQ-003;
  AC-3, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_append` (lines 465-502) in `scripts/audit_store/writer_server.py` and one new method for the timeout
  classification.
- Out of scope: the worker loop (`_run_worker`, lines 206-246), the queue and capacity checks, the maintenance
  dispatch `_execute`, which the operator-resolution Plan changes, and the reply vocabulary itself (row 1).

## Assumptions
- The client's socket timeout and `request_timeout_seconds` are both 5 seconds, so the client can time out first and
  resend while the first request is queued or running (Plan Background, Strongly implied by code).
- `asyncio.wait_for` cancels the wrapped future; a job not yet started stays cancelled and a job already running
  commits (Plan Background, Explicit in code; pinned by the tests in row 6, UNK-03).
- The classification is: the future cancelled means the job never started, so keep `store_refused`; otherwise the job
  may still commit, so answer `append_unknown` (new).
- Cross-plan overlap (`scripts/audit_store/writer_server.py`, `plans/20261212-180559_audout003_operator-resolution-audit-event.md`):
  that Plan adds a dispatch branch in `_execute`; this Plan changes `_append`. Compatible, different methods, no
  ordering requirement, only line drift in the shared test module.

## Design decisions
- The timeout classification is a separate small method, so `_append` does not grow past complexity C (11) (Plan D-3 and
  the Risks mitigation).
- Persisted is reported only for the store's own match exception, so an ordinary store failure keeps the existing
  refusal path.
- Step 3b correction (adversarial verification, 20261213): the code block as first written,
  `proto.ok_reply(record_hash=exc.record_hash, proto.FIELD_PERSISTED)`, is a SyntaxError — a positional argument cannot
  follow a keyword argument and `ok_reply` takes only `**fields`. It is written as
  `proto.ok_reply(record_hash=exc.record_hash, **{proto.FIELD_PERSISTED: True})`; `True` is the value the plan names.

## Alternatives considered
- Reporting unknown for every timeout: rejected, an abandoned job is never written, and reporting it as unknown would
  make an unwritten record look ambiguous (Plan Assumptions).

## Implementation
### Target file
`scripts/audit_store/writer_server.py`

### Procedure
- In `_append`, wrap the awaited future: catch `AuditPersistedDuplicateError` (new) from the store and return
  `proto.ok_reply(record_hash=exc.record_hash, proto.FIELD_PERSISTED)`.
- In the `TimeoutError` handler, answer `proto.error_reply(proto.ERR_APPEND_UNKNOWN)` when the job had already started
  and keep `proto.error_reply(proto.ERR_STORE_REFUSED)` when it was abandoned.
- Add `_timeout_code` (new): takes the request's future and returns the code, so the two reply calls stay one line each
  in `_append`.
- Keep the `count_timeout()` window call on both timeout paths, since a timeout is a timeout regardless of the code.
- Do not change the queue-full and capacity checks: a resend of a committed intent record at critical capacity stays a
  clean refusal (UNK-02).

### Method
- Read the future's state only after `TimeoutError`, so the classification reflects what actually happened rather than
  the request's intent.

### Details
- Module size 25542 B plus a few lines: below the 32768 B gate.
- `_append` stays at complexity C (11); the classification moves out of it.
  - Step 3b measurement (20261213): `radon cc -s -n C` reports `_append` at C (12), not C (11), because the new
    `except AuditPersistedDuplicateError` branch adds one branch inside `_append`; the timeout classification itself is
    a separate method as the plan's mitigation states. Recorded as a measured deviation, not restructured.

## Compatibility considerations
- `tests/audit_store/test_writer_server.py` (row 6) is the companion test module; the `store_refused` pins at lines
  366, 583, 1042 stay valid.
- The reply gains one field, which an older client reads as absent (Plan Assumptions), so no client-side change is
  required here.

## Security considerations
- No new boundary: the code and the field are reply vocabulary on the same authenticated socket.

## Rollback considerations
- Revert the commit. Rows 1 and 3 must be reverted with it, since the branch reads the new code and the new exception.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_server.py -v` with the tests from row 6
- `uv run pytest tests/audit_store tests/integration -k audit -q`
- `uv run ruff format --check scripts/audit_store/writer_server.py`, `uv run ruff check scripts/audit_store/writer_server.py`,
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`,
  `uv run bandit -r scripts/ -c pyproject.toml -ll`
- `uv run radon cc -s -n C scripts/audit_store/writer_server.py` (`_append` stays at C)

## Completion criteria
- A resend of a committed event is acknowledged with `ok`, the stored hash, and `persisted` true; a timeout of a
  running job answers `append_unknown` (new); a timeout of an abandoned job answers `store_refused`.

## Out of Scope
- Mapping the unknown code to caller-facing response codes (the Plan's follow-up).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the persisted reply path in `_append` | Completed | — | 20261213-123803 | Files: scripts/audit_store/writer_server.py; stale check clean; ok_reply written as **{proto.FIELD_PERSISTED: True} (Step 3b correction); import extended on the existing audit_store.store line |
| 2 | Add `_timeout_code` (new) and the two timeout replies | Completed | — | 20261213-123803 | _timeout_code added before _append; TimeoutError handler calls it; count_timeout kept on the timeout path |
| 3 | Add or update tests per Validation plan (row 6) | Completed | 20261213-123803 | 20261213-124613 | tests landed in cycle 06; 52 passed in this module |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-123803 | 20261213-124613 | gates pass (ruff, mypy 515 files, lint-imports, bandit unchanged, module size ALL OK); radon reports _append at C (12), recorded as a deviation; audit selection 582 passed |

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
- **Requirement ID**: `REQ-003` (the persisted acknowledgement and the timeout classification)
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182918_auditack001_audit-append-uncertainty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012527
- **Related target files**: `scripts/audit_store/writer_server.py`
