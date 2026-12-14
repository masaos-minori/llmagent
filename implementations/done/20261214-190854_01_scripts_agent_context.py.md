## Goal
`REQ-001`, `REQ-002`: delete the two unread `AppServices` attributes `serialization_events` and `serialization_tools_affected`, leaving the required-service validation untouched.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Overlap judgment (Plan Assumptions): compatible overlap with the startuprev007 Plan on this file; that Plan edits `AgentContext.__init__`, this one edits `AppServices.__init__`, so no ordering is needed. Cite statements, not line numbers, because either edit shifts lines.
- No reader or writer of the two attributes exists in `scripts/`, `tests/`, `tools/`, `docs/` (checked in the Plan, including `getattr` and string keys); re-run the scan before deleting.
- `ctx.stats.stat_serialization_events` (the `RuntimeStats` field) and `ExecutionPlan.serialization_events` are unrelated live names and must not be touched.

## Design decisions
- Delete only; no replacement owner. If `mypy` or the scan finds a hidden reference, stop and report instead of inventing one.

## Alternatives considered
N/A: a delete-only change; no alternative applies.

## Implementation
### Target file
`scripts/agent/context.py`

### Procedure
Remove two assignments from `AppServices.__init__` in `scripts/agent/context.py`.

### Method
1. Run `rg "services\.serialization_events|services\.serialization_tools_affected|self\.serialization_tools_affected" scripts tests tools docs`; expect only the definition site. Stop and report on any other hit.
2. In `AppServices.__init__`, delete the statements `self.serialization_events: int = 0` and `self.serialization_tools_affected: int = 0`, which follow the `self.session_intent_close` assignment.
3. Leave the required-service `None` validation loop, `session_intent_close` and `repository_context` handling as they are.

### Details
- Do not touch `RuntimeStats.stat_serialization_events`, `scripts/agent/tool_run_recorder.py`, or `scripts/agent/tool_scheduler.py`.
- If a comment above the deleted lines only described them, remove it too; otherwise leave comments alone.

## Compatibility considerations
Removing a public-looking attribute breaks only code that references it; the scan found none. The `TestAppServicesValidation` tests construct `AppServices` with the same arguments and are unaffected.

## Security considerations
N/A: no input, credential or permission handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent/context.py && uv run mypy --no-namespace-packages` (flags any hidden attribute access); `uv run pytest tests/agent/test_context.py tests/agent/test_tool_run_recorder.py tests/agent/test_tool_runner.py`; the scan of Method 1 matches nothing afterwards.

## Completion criteria
- `AppServices` defines neither attribute; `rg "self.serialization_events|self.serialization_tools_affected" scripts/agent/context.py` matches nothing.
- mypy is clean and the three test files pass unchanged; the required-service validation is unchanged.

## Out of Scope
The `None` validation loop and consumer-side guards, the serialization scheduler and recorder, `AgentContext.__init__` (startuprev007).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run the reference scan, delete the two assignments (Method 1-3) in `scripts/agent/context.py` | Completed | 20261215-082104 | 20261215-082104 | REQ-001, REQ-002 scan re-run: the Method 1 pattern matches only the serialization_tools_affected definition site, because it never matches self.serialization_events, so its expectation of seeing the definition site of both attributes cannot hold as written; the broader scan of both names found only the two definitions plus the unrelated live names, so the delete proceeded; the two assignments are at the end of AppServices.__init__ after session_intent_close, with no comment that described only them, so no comment was removed |
| 2 | Run the validation sequence (`rules/toolchain.md`) and the scan; no test change is required | Completed | 20261215-082104 | 20261215-082915 | ruff format/check, mypy, bandit, module size, run_validation_gates pass; the post-change scan of both names matches nothing in scripts tests tools docs; tests/agent/test_context.py, test_tool_run_recorder.py and test_tool_runner.py 166 passed unchanged; the required-service None validation loop, session_intent_close and repository_context handling are untouched, the diff is the two deleted lines only the full suite reported one failure, tests/audit_store/test_writer_server.py::TestCapacityState::test_the_counters_and_the_commit_time_reach_the_published_reading, which passed three solo re-runs and is labelled passes alone by compare_test_baseline.py --rerun-alone; this is its second recorded occurrence, so it is recorded in issues/20261215-064740_flaky001_flaky-full-suite-nodes.md rather than in tools/known_test_failures_baseline.txt |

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
- **Requirement ID**: `REQ-001` (fields removed), `REQ-002` (no references; validation unchanged)
- **Source issue**: issues/20261214-092812_startuprev006_remove-appservices-dead-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174736_startuprev006_remove-appservices-dead-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-190854
- **Related target files**: `scripts/agent/context.py`
