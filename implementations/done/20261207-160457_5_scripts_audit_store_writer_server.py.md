## Goal
- Run the sampler inside the Writer, record write latency and counters in the worker, publish the state in `status`, and refuse an intent append at critical while every other append keeps working (REQ-001, REQ-003, REQ-005; AC-1, AC-3, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/writer_server.py`: the sampler task, the latency and counter recording in the worker, the `status` reply, and the refusal rule. The peer-credential check, the queue, the frame codec and the store ownership are not changed.

## Assumptions
- The classification and the sampling helper live in `scripts/audit_store/capacity.py`; this module calls them and decides nothing about thresholds, so the state names are not restated here.
- This row lands after the retention Plan's procedure for the same file (`implementations/done/20261207-151253_17_scripts_audit_store_writer_server.py.md`), which added the maintenance connection and the purge path and is committed in commit 485816540; the file is re-read before this change and stays under the 32768 B gate. Verification 2026-12-07: the file is 18593 B in commit 485816540.
- The intent test is the owner convention of 2026-12-05: `event_type` `tool_exec` or `mcp_tool_exec` with `outcome` `allowed` (`OUTCOMES`), applied to the event after `validate_event`. Verification 2026-12-07: `OUTCOMES` is at `scripts/audit_store/events.py:54`, not 53, in commit 485816540.
- The first sample is taken before the socket accepts, so the first `status` reply is never empty, as the Plan states.
- A full queue still answers `queue_full`: the queue-full outcome takes precedence over the capacity refusal for an intent, so the intent check is evaluated only after the queue accepted the request. Verification 2026-12-07: this is the reading REQ-003 requires; the earlier wording here said the capacity check runs before the queue insert, which would answer `capacity_critical` for a saturated queue and contradict REQ-003 and AC-3.

## Design decisions
- The sampler is an asyncio task owned by the server, not a thread and not a new process (REQ-001), and its file and filesystem reads run in an executor so the event loop is not blocked.
- The state is read from a published value the sampler writes, so `status_snapshot` does not sample on demand; a `status` request stays cheap and the refusal decision uses the same published state.
- The intent predicate is one small helper in this module, so the refusal rule and the completion path read from one place; the completion record of an operation already started is never refused.
- Latency is measured from queue insertion to the acknowledgment, which is the path the client waits on, and the counters for timeouts and busy replies are incremented at the points that already produce those outcomes. Verification 2026-12-07: no counters exist in the file today, so this is a new increment rather than an existing one: the busy outcome is the `ERR_QUEUE_FULL` reply at lines 367 and 394, and the timeout outcome is the `asyncio.wait_for` branch that the generic `except` at 373 and 400 turns into a typed refusal. The increment has to be added at those four points.

## Alternatives considered
- Classify on demand inside `status_snapshot`: rejected, AC-1 requires each reading to be sampled at the interval and the refusal rule must agree with the reported state.
- Refuse every append at critical: rejected by REQ-004, because the completion record of an operation that already ran would be lost.

## Implementation
### Target file
`scripts/audit_store/writer_server.py`
### Procedure
- Accept the thresholds and a window from the caller, and hold the published state and the last reading on the server instance.
- Start the sampler task in `start()` (line 203 in commit 485816540, was 137), take the first reading before accepting, then loop at the configured interval; the task ends with the server's stop path and removes nothing.
- In `_run_worker` (line 158 in commit 485816540, was 109), record the elapsed time of each committed request in the window and the last commit time, and add the timeout and busy counters at the four points named in Design decisions.
- Change `status_snapshot` (line 255 in commit 485816540, was 179) to add `capacity_state` (new) and `readings` (new) to the reply body, keeping `store_open`, `queue_depth` and `protocol_version` as they are.
- In `_append` (line 352 in commit 485816540, was 241), after `validate_event`, refuse an intent event with `proto.error_reply(proto.ERR_CAPACITY_CRITICAL)` while the published state is critical; enqueue everything else unchanged. The queue-full check is at lines 367 and 394, before the point where this rule is inserted. Verification 2026-12-07: Assumptions state the capacity check runs before the queue insert, which would answer `capacity_critical` for a saturated queue and contradict REQ-003's explicit clause that a full queue keeps answering `queue_full`. The rule must be evaluated after `put_nowait` succeeds, so the existing queue-full reply is returned first.
### Method
- The sampler body calls the sampling helper through `asyncio.to_thread`; the worker keeps its single-owner rule, so only the worker touches the store.
### Details
- `readings` (new) carries sizes, counts, percentiles and the state only: no path, no identity and no uid, so AC-5 holds without a redaction step.
- The reply shape for a `status` request is additive, so an existing client that reads only `store_open` is unaffected.

### Companion test files
- `tests/audit_store/test_writer_server.py`
  - Procedure: drive the server over a real socket with the collaborators injected, as the file already does; add cases for the state and readings in `status`, an intent append refused with `capacity_critical` while a completion append succeeds on the same critical state, the queue-full reply still being `queue_full` at critical, and the first sample being taken before accepting.
  - Validation: `uv run pytest tests/audit_store/test_writer_server.py -q` passes.

## Compatibility considerations
- `scripts/audit_store/socket_writer.py` caches the reply and reads `store_open`; the new keys are additive, so its availability check does not change until its own row adds the state read.
- `tests/audit_store/test_writer_server.py` is this row's companion and lands in the same change.
- The diff-coverage gate needs the new sampler branch covered by the companion test, not by a patched stand-in.

## Security considerations
- No new trust-boundary change: the refusal is a reply, the sampler reads only paths the Writer already owns, and the run directory rules are untouched.

## Rollback considerations
- Revert the commit; the sampler has no persisted state, and a deployed Writer that stops sampling reports no state only if its own row is reverted together.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_server.py -q` — AC-1, AC-3 and AC-5.
- `uv run pytest tests/integration/test_audit_writer_roundtrip.py -q` — the existing roundtrip still passes.
- `uv run ruff check`, `uv run mypy`, `uv run lint-imports`, `uv run bandit -r scripts/ -c pyproject.toml` — no new finding against the Step 5 baseline.
- `uv run python tools/check_module_size.py` — the file stays under the gate.

## Completion criteria
- `status` reports the state and the readings for a request that does not sample on demand, an intent append is refused at critical with `capacity_critical`, a completion append succeeds at critical, a full queue still answers `queue_full`, and the event loop is not blocked by the sampling reads.

## Out of Scope
- The classification thresholds, the client-side accepts-new-operations decision, the dispatch gate, and the maintenance socket.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the sampler task and the worker counters | Completed | 20261207-232426 | 20261207-232426 | Sampling task started before the socket accepts and cancelled on the stop path; the latency window, the counters and the commit time recorded in the worker; status_snapshot extended; the intent refusal and queue_full precedence implemented in _append; is_intent and INTENT_EVENT_TYPES added in this module. Citations corrected by Step 3b. |
| 2 | Add the `status` fields and the intent refusal rule | Completed | 20261207-233132 | 20261207-233132 | status_snapshot adds capacity_state and readings, keeping store_open, queue_depth and protocol_version; _append refuses an intent record with ERR_CAPACITY_CRITICAL only when the published state is critical, after the queue accepted the request, so the queue-full reply keeps precedence (REQ-003, AC-3). The first reading is taken in start() before the socket accepts (AC-1). |
| 3 | Add the cases to the companion test per Validation plan | Completed | 20261207-233132 | 20261207-233132 | tests/audit_store/test_writer_server.py, class TestCapacityState: 6 cases - first reading before accepting, state and readings in status with the AC-5 key set, status reads the published reading rather than sampling, counters and commit time published at the interval, intent refused at critical while its completion record is written, and queue_full still winning at critical. The file-level covers line names the new cases. |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-233132 | 20261207-233132 | ruff format and check pass, mypy clean on the file, bandit reports no finding on the four changed audit_store modules, check_module_size: writer_server.py is 22936 B, under the 32768 B gate. Targeted pytest: 38 passed; tests/integration/test_audit_writer_roundtrip.py 11 passed unchanged. lint-imports runs once at the end of the batch. End of batch run: full suite 18079 passed, 6 skipped; coverage run with the section 7 filter 17962 passed, 4 skipped, diff coverage 97 percent over 248 changed lines, above the 90 gate. Two failures in that parallel run (tests/eventbus/test_eventbus_health.py, tests/audit_store/test_retention.py) did not reproduce in isolation or in a repeated parallel run and match no member's changed-file list, so they are recorded as load-dependent flaky, not as batch failures. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The state names depend on the owner decision recorded in the Plan's Blocker Log; this procedure follows the frozen Plan and does not reuse `scripts/shared/capacity_metrics.py` | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (the sampler inside the Writer), `REQ-003` (the intent refusal at critical), `REQ-005` (the readings reach `status`)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`
