## Goal
- Modify the stderr log implementation note.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`.

## Assumptions
- Server stderr is produced mainly while requests are handled, which is when the health re-check path runs.
- All subprocess-mode servers reach `ensure_ready` for every tool call that has a lifecycle service.

## Design decisions
- Path B: changes the signatures of two methods and behavior across three modules.
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choices below are adopted under that instruction; they are not individually given approvals.
- Wire or remove: wire (chosen). Removal reverses the approved cliplc009 REQ-006 and leaves growth unbounded.
- During-run trigger: the existing throttled health re-check (chosen). It needs no new task, setting, or shutdown handling. A periodic background task also covers idle servers but adds a task to the bounded shutdown sequence for a low-volume case; restart-only rotation was already rejected by cliplc009 D2.
- Interval: the existing `HEALTH_RECHECK_INTERVAL_SEC` (chosen). A separate interval has no evidence for a value and would add a setting.
- Limits are converted at the call site: `int(cfg.max_stderr_log_size_mb * 1024 * 1024)` and `cfg.max_stderr_log_files`; the log manager imports no config model.
- Calls use `asyncio.to_thread`; the lock is a `threading.Lock` held inside `rotate_log`.
- Constructor limit arguments stay as fallbacks.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`
### Procedure
- Rewrite the note (`REQ-006`; `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`).
### Method
- It does not say what triggers rotation.
### Details
- It does not say what triggers rotation.
- `REQ-006`: The lifecycle document states the two real triggers and that an uncalled server is not rotated until its next check.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-4` (`REQ-006`): The document names both triggers and the idle-server limit; documentation gates pass.

## Out of Scope
- Log format, redaction, file location and mode; a new background task or configuration key; duplicate handle tracking (startref006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261223-002422_startref002_stderr-log-rotation-unwired.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013528_startref002_stderr-log-rotation-unwired.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124010
- **Related target files**: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`
