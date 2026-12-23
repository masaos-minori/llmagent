## Goal
- Modify `rotate_log` and `purge_generations` for per-call retention, disk-derived numbering, and a lock.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/http_lifecycle_stderr_log_manager.py`.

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
`scripts/agent/http_lifecycle_stderr_log_manager.py`
### Procedure
- Change the two methods and remove the counter (`REQ-001`, `REQ-002`, `REQ-005`; `scripts/agent/http_lifecycle_stderr_log_manager.py`).
### Method
- Counter and retention are wrong once wired.
### Details
- Counter and retention are wrong once wired.
- `REQ-001`: `rotate_log()` and `purge_generations()` accept the retention count per call; the next generation number is one above the highest suffix on disk, and the in-memory counter is removed.
- `REQ-002`: Concurrent rotations of one manager do not interleave (a lock inside the manager).
- `REQ-005`: A rotation failure never fails a start or a health check.

### Companion test files
- `tests/agent/test_http_lifecycle_stderr_log_manager.py`
  - Procedure: Modify counter assertions and add restart, per-call retention cases.
  - Validation: `uv run pytest tests/agent/test_http_lifecycle_stderr_log_manager.py` passes.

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
- `AC-2` (`REQ-001`, `REQ-002`): After `forget()` or with a new manager instance, the next rotation uses a higher suffix and purge removes the lowest suffixes first.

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005`
- **Source issue**: issues/20261223-002422_startref002_stderr-log-rotation-unwired.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013528_startref002_stderr-log-rotation-unwired.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124010
- **Related target files**: `scripts/agent/http_lifecycle_stderr_log_manager.py`, `tests/agent/test_http_lifecycle_stderr_log_manager.py`
