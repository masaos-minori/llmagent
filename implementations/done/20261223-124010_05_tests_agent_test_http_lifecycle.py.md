## Goal
- Add rotation cases through `HttpServerLifecycleManager`.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tests/agent/test_http_lifecycle.py`.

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
`tests/agent/test_http_lifecycle.py`
### Procedure
- Add manager-level cases (`REQ-003`, `REQ-004`, `REQ-005`; `tests/agent/test_http_lifecycle.py`).
- Run the Validation plan commands (`REQ-005`; `tests/agent/test_http_lifecycle.py`).
### Method
- No test reaches rotation through the manager.
### Details
- No test reaches rotation through the manager.
- `REQ-003`: The launcher rotates an over-limit log right after `open_log()`, with the server's configured limits, off the event loop.
- `REQ-004`: The non-throttled branch of `HttpServerLifecycleManager.verify_running_async()` rotates an over-limit log with the server's configured limits, off the event loop, before the health request.
- `REQ-005`: A rotation failure never fails a start or a health check.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_http_lifecycle_stderr_log_manager.py tests/agent/test_http_lifecycle.py tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_integration.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (`REQ-003`, `REQ-004`): Through `HttpServerLifecycleManager`, a log above a configured per-server limit is rotated at spawn and on a health re-check of a running server, keeping the configured number of generations.
- `AC-3` (`REQ-004`, `REQ-005`): A within-window call does not rotate, and an `OSError` during rotation leaves start and health results unchanged.

## Out of Scope
- Log format, redaction, file location and mode; a new background task or configuration key; duplicate handle tracking (startref006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261223-002422_startref002_stderr-log-rotation-unwired.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013528_startref002_stderr-log-rotation-unwired.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124010
- **Related target files**: `tests/agent/test_http_lifecycle.py`
