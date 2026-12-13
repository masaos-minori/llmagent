## Goal
- Prove the two timeout outcomes and the persisted acknowledgement through the Writer: a running job answers
  `append_unknown` (new), an abandoned job answers `store_refused`, and a resend of a committed event is acknowledged as
  persisted (REQ-003; AC-3, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: three new tests in `tests/audit_store/test_writer_server.py`, in the class that already injects a stand-in
  store (`TestQueueAndThreading`, `_GatedStore`) and the class that pins failures (`TestFailuresAreTyped`).
- Out of scope: the `store_refused` pins at lines 366, 583, 1042, the authentication tests, the capacity tests.

## Assumptions
- The module already injects a store through `store_factory`, so a stand-in that blocks the worker on an event is the
  way to hold a job running while the request times out; no new production seam is needed.
- UNK-03 is resolved by these tests: the assertion that an abandoned job is refused is the observation the Unknown
  asks for, and any difference between the expected and observed cancellation state is reported rather than assumed.
- The persisted test runs against the real store, because the persisted decision is the store's, and the Writer only
  maps the exception.

## Design decisions
- Assert the reply dict exactly, as the existing failure tests do, so the reply's fields are pinned rather than
  partially matched.
- Set `request_timeout_seconds` below the stand-in's block time so the timeout is deterministic, not a race.
- Step 3b correction (adversarial verification, 20261213): "Keep the existing `store_refused` pins unchanged" holds
  only for the pins that name a store failure or a maintenance refusal, which are lines 358, 1014 and 1181. The pin at
  line 669 in `TestCapacityState.test_the_counters_and_the_commit_time_reach_the_published_reading` is a timeout of a
  job the worker had already started, so REQ-003 classifies it as `append_unknown` and the assertion is updated. The
  counter assertion in that test is unaffected, because `count_timeout()` stays on the timeout path.

## Alternatives considered
- Spying on the worker to decide which test path is running: rejected, the assertion must read the reply the client
  receives, which is the observable behavior.

## Implementation
### Target file
`tests/audit_store/test_writer_server.py`

### Procedure
- Add `test_resend_of_a_committed_event_is_acknowledged_as_persisted` (new) in `TestFailuresAreTyped` (or the append
  class): append an event through the real store, send the same payload again, and assert
  `{"ok": True, "record_hash": <the first hash>, "persisted": True}` with the row count still 1.
- Add `test_timeout_of_a_running_job_answers_unknown` (new) in `TestQueueAndThreading`: build the instance with a
  stand-in store that records the first append and then blocks on an event, call with a
  `request_timeout_seconds` shorter than the block, assert the reply is
  `{"ok": False, "error": proto.ERR_APPEND_UNKNOWN}`, then release the block and assert the job committed one row.
- Add `test_timeout_of_an_abandoned_job_answers_store_refused` (new) in the same class: with a `queue_bound` of 1, put
  a blocked job in the queue, send a second request that times out before the worker starts it, and assert
  `{"ok": False, "error": proto.ERR_STORE_REFUSED}`.
  - Step 3b correction (adversarial verification, 20261213): a job sent by a client request is started immediately by
    an idle worker, so a second request cannot observe an unstarted job. The blocked job is put on `instance._queue`
    directly as `mod._Request` with `queue_bound` 2, which keeps the worker occupied, and the timed-out request stays in
    the queue; the test then reads that request from the queue and asserts `future.cancelled()` is true, the observation
    UNK-03 asks for, and that the blocked job still committed after release.
- Keep the existing `store_refused` pins unchanged.

### Method
- Reuse the module's `_config`, `_socket`, `_call`, `_append_payload`, `_event`, `_rows`, and the existing stand-in
  store classes; the blocking stand-in extends `_GatedStore` in form rather than replacing it.
- Release every gate in a `finally` block, so no test leaves a thread blocked.

### Details
- Both timeout tests set the timeout explicitly rather than relying on the default 5 seconds, so the suite does not
  wait for the default window.

## Compatibility considerations
- Rows 1 and 3 must be in place for the assertions to be satisfiable; run this module after them.
- The other Plan that adds tests to this module covers the maintenance dispatch; run the whole module to confirm no
  interaction.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_server.py -v`
- `uv run pytest tests/audit_store tests/integration -k audit -q`
- `uv run ruff format --check tests/audit_store/test_writer_server.py`, `uv run ruff check tests/audit_store/test_writer_server.py`,
  `uv run mypy tests/audit_store`

## Completion criteria
- Three tests pass: the persisted acknowledgement, the running-job unknown, and the abandoned-job refusal; the existing
  pins still pass.

## Out of Scope
- The store-level content comparison tests (row 4) and the client-side fault injection (row 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the persisted-resend test | Completed | — | 20261213-124613 | Files: tests/audit_store/test_writer_server.py; stale check clean; persisted-resend test in TestAppend |
| 2 | Add the running-job and abandoned-job timeout tests | Completed | — | 20261213-124613 | three runs stable (52 passed); running-job test uses the stand-in, abandoned-job test enqueues mod._Request directly because an idle worker starts a client job at once (Step 3b correction); UNK-03 observed as expected; the running-job pin at line 669 in TestCapacityState was updated to append_unknown, the other store_refused pins unchanged |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261213-124613 | ruff format/check pass, test taxonomy pass, mypy reports only the pre-existing dict-unpack findings at line 64; audit selection 582 passed. Steps 5-6 N/A: no documentation row |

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
- **Requirement ID**: `REQ-003` (the Writer's persisted acknowledgement and timeout classification)
- **Source issue**: issues/20261211-103015_auditack001_audit-append-uncertainty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-182918_auditack001_audit-append-uncertainty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-012527
- **Related target files**: `tests/audit_store/test_writer_server.py`
