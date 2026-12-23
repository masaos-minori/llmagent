## Goal
- A running subprocess MCP server's stderr log is rotated in production with that server's configured size and retention limits, without overwriting newer generations after a restart.

## Priority
Medium

## Scope
- **In-Scope**: Call rotation at spawn and on the throttled health re-check; per-call retention count; disk-derived generation numbers; tests and the lifecycle document.
- **Out-of-Scope**: Log format, redaction, file location and mode; a new background task or configuration key; duplicate handle tracking (startref006).
- **Dependencies**: The duplicate-tracking cleanup (startref006) touches the same manager and launcher and follows this Plan.

## Background
The approved cliplc009 design (archived Plan, D2, D6, REQ-006) requires copy-and-truncate rotation with configured limits, rejects restart-only rotation, and added the method without a production caller. The lifecycle document says a rotation runs when the limit is exceeded.

## Problem
`rotate_log()` has no production caller, the manager is constructed without the configured limits, `max_log_files` is one instance-wide value shared by all servers, and the in-memory generation counter is dropped by `forget()`, so a later rotation would overwrite `.1` and purge newer files.

## Reason for Change
Server stderr files grow without bound although the settings and documentation say they are limited.

## Implementation Intent
Wire rotation at the two places that already hold the server configuration, pass plain limit values per call, and derive the next generation number from the files on disk.

## Requirements
- `REQ-001`: `rotate_log()` and `purge_generations()` accept the retention count per call; the next generation number is one above the highest suffix on disk, and the in-memory counter is removed.
- `REQ-002`: Concurrent rotations of one manager do not interleave (a lock inside the manager).
- `REQ-003`: The launcher rotates an over-limit log right after `open_log()`, with the server's configured limits, off the event loop.
- `REQ-004`: The non-throttled branch of `HttpServerLifecycleManager.verify_running_async()` rotates an over-limit log with the server's configured limits, off the event loop, before the health request.
- `REQ-005`: A rotation failure never fails a start or a health check.
- `REQ-006`: The lifecycle document states the two real triggers and that an uncalled server is not rotated until its next check.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_stderr_log_manager.py` | Modify `rotate_log` and `purge_generations` for per-call retention, disk-derived numbering, and a lock. | Counter and retention are wrong once wired. | `REQ-001`, `REQ-002`, `REQ-005` / `AC-2` | `scripts/agent/http_lifecycle_stderr_log_manager.py` `self._generations: dict[str, int] = {}`, `def rotate_log(`, `self._max_log_files` (checked in Step 2) | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Verified |
| `scripts/agent/http_lifecycle_subprocess_launcher.py` | Modify `create_and_validate_proc` to rotate after `open_log()`. | A large log left by an earlier run is not limited at spawn. | `REQ-003`, `REQ-005` / `AC-1` | `scripts/agent/http_lifecycle_subprocess_launcher.py` `stderr_fh = self._stderr_log_manager.open_log(server_key, cfg)` (checked in Step 2) | `tests/agent/test_http_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle.py` | Modify `verify_running_async` to rotate in its non-throttled branch. | A server that keeps running is never rotated. | `REQ-004`, `REQ-005` / `AC-1`, `AC-3` | `scripts/agent/http_lifecycle.py` `async def verify_running_async(`, `HEALTH_RECHECK_INTERVAL_SEC`; reached from `_ServerLifecycleRouter.ensure_ready` (checked in Step 2) | `tests/agent/test_http_lifecycle.py` | Verified |
| `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Modify counter assertions and add restart, per-call retention cases. | Existing tests assert the removed counter. | `REQ-001`, `REQ-002` / `AC-2` | `tests/agent/test_http_lifecycle_stderr_log_manager.py` `mgr._generations == {}` (checked in Step 2) | itself | Verified |
| `tests/agent/test_http_lifecycle.py` | Add rotation cases through `HttpServerLifecycleManager`. | No test reaches rotation through the manager. | `REQ-003`, `REQ-004`, `REQ-005` / `AC-1`, `AC-3` | `tests/agent/test_http_lifecycle.py` has `verify_running_async` cases and no rotation case (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify the stderr log implementation note. | It does not say what triggers rotation. | `REQ-006` / `AC-4` | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` `A rotation runs when the active file exceeds` (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_config.py` | Defines and validates `max_stderr_log_size_mb` and `max_stderr_log_files`. | `REQ-003`, `REQ-004` |
| `scripts/agent/lifecycle_router.py` | Calls `verify_running_async` from `ensure_ready`. | `REQ-004` |
| `plans/done/20261126-210258_cliplc009_redaction-stderr-diagnostics.md` | Approved rotation design. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-003`, `REQ-004`): Through `HttpServerLifecycleManager`, a log above a configured per-server limit is rotated at spawn and on a health re-check of a running server, keeping the configured number of generations.
- `AC-2` (`REQ-001`, `REQ-002`): After `forget()` or with a new manager instance, the next rotation uses a higher suffix and purge removes the lowest suffixes first.
- `AC-3` (`REQ-004`, `REQ-005`): A within-window call does not rotate, and an `OSError` during rotation leaves start and health results unchanged.
- `AC-4` (`REQ-006`): The document names both triggers and the idle-server limit; documentation gates pass.

## Tests
- `REQ-001`, `REQ-002`: Log manager cases for numbering after `forget()`, a fresh instance, and per-call retention.
- `REQ-003`, `REQ-004`, `REQ-005`: Manager-level cases with a small `max_stderr_log_size_mb`.
- `REQ-006`: Documentation gates.

## Documentation Impact
Update the "Implementation Note (Stderr Log Files)" in `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` (`REQ-006`), in English.

## Assumptions
- Server stderr is produced mainly while requests are handled, which is when the health re-check path runs.
- All subprocess-mode servers reach `ensure_ready` for every tool call that has a lifecycle service.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_stderr_log_manager.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_subprocess_launcher.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle.py` | Modify | Low | 8 | High (97% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: changes the signatures of two methods and behavior across three modules.

### Owner decisions
- The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choices below are adopted under that instruction; they are not individually given approvals.
- Wire or remove: wire (chosen). Removal reverses the approved cliplc009 REQ-006 and leaves growth unbounded.
- During-run trigger: the existing throttled health re-check (chosen). It needs no new task, setting, or shutdown handling. A periodic background task also covers idle servers but adds a task to the bounded shutdown sequence for a low-volume case; restart-only rotation was already rejected by cliplc009 D2.
- Interval: the existing `HEALTH_RECHECK_INTERVAL_SEC` (chosen). A separate interval has no evidence for a value and would add a setting.

### Change
- Limits are converted at the call site: `int(cfg.max_stderr_log_size_mb * 1024 * 1024)` and `cfg.max_stderr_log_files`; the log manager imports no config model.
- Calls use `asyncio.to_thread`; the lock is a `threading.Lock` held inside `rotate_log`.
- Constructor limit arguments stay as fallbacks.
- Consumer scan: `rotate_log` and `purge_generations` have callers only in the log manager and its tests.
- Predictable fallout check: `http_lifecycle.py` (20388 B) stays under the 32768 B gate; no public top-level symbol changes, so the generated API reference is unaffected.

## Implementation steps
1. **Phase 1: Log manager**
   - [ ] Change the two methods and remove the counter (`REQ-001`, `REQ-002`, `REQ-005`; `scripts/agent/http_lifecycle_stderr_log_manager.py`).
2. **Phase 2: Wiring**
   - [ ] Add the call after `open_log()` (`REQ-003`, `REQ-005`; `scripts/agent/http_lifecycle_subprocess_launcher.py`).
   - [ ] Add the call in the non-throttled branch (`REQ-004`, `REQ-005`; `scripts/agent/http_lifecycle.py`).
3. **Phase 3: Tests and documentation**
   - [ ] Update and add log manager cases (`REQ-001`, `REQ-002`; `tests/agent/test_http_lifecycle_stderr_log_manager.py`).
   - [ ] Add manager-level cases (`REQ-003`, `REQ-004`, `REQ-005`; `tests/agent/test_http_lifecycle.py`).
   - [ ] Rewrite the note (`REQ-006`; `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-005`; `tests/agent/test_http_lifecycle.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-004`; `scripts/agent/http_lifecycle.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Lifecycle and log manager | Unit / Integration | `uv run pytest tests/agent/test_http_lifecycle_stderr_log_manager.py tests/agent/test_http_lifecycle.py tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_integration.py` | All pass | Pass (519 passed across the lifecycle, starter, and factory test modules) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: Lines written between the copy and the truncate are lost. → **Mitigation**: Accepted property of the approved copy-and-truncate design; the window is one file copy.
- **Risk**: A server that writes stderr while receiving no calls exceeds the limit until its next check. → **Mitigation**: Documented; file a follow-up only if idle growth is observed.
- **Risk**: Copying a large file delays the tool call that triggers it. → **Mitigation**: Run it with `asyncio.to_thread`; it happens at most once per interval per server.
- **Risk**: Tests pass a mock configuration whose limit converts to a tiny number. → **Mitigation**: The manager-level cases use a real `McpServerConfig`, and rotation is a no-op for an unregistered path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Per-call retention, disk numbering, lock | Completed | — | 20261223-131130 |  |
| 2 | Call rotation at spawn and health re-check | Completed | — | 20261223-131130 |  |
| 3 | Cover rotation and describe the triggers | Completed | — | 20261223-131130 |  |
| 4 | Validate and hand off | Completed | — | 20261223-131130 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-124010_01_scripts_agent_http_lifecycle_stderr_log_manager.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-124010_02_scripts_agent_http_lifecycle_subprocess_launcher.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124010_03_scripts_agent_http_lifecycle.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-124010_05_tests_agent_test_http_lifecycle.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261223-124010_06_docs_22_mcp_mcp_03_04_tool-call-tracing-and-lifecycle.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002422_startref002_stderr-log-rotation-unwired.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013528
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/http_lifecycle_stderr_log_manager.py`, `scripts/agent/http_lifecycle_subprocess_launcher.py`, `scripts/agent/http_lifecycle.py`, `tests/agent/test_http_lifecycle_stderr_log_manager.py`, `tests/agent/test_http_lifecycle.py`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Acceptance Criteria | `scripts/agent/http_lifecycle_stderr_log_manager.py` | 1 | AC-2 | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `scripts/agent/http_lifecycle_stderr_log_manager.py` | 1 | AC-2 | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Derived from confirmed evidence |
| REQ-005 | Constraints | `scripts/agent/http_lifecycle_stderr_log_manager.py` | 1 | AC-2 | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes | `scripts/agent/http_lifecycle_subprocess_launcher.py` | 2 | AC-1 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-005 | Constraints | `scripts/agent/http_lifecycle_subprocess_launcher.py` | 2 | AC-1 | `tests/agent/test_http_lifecycle.py` | Derived from confirmed evidence |
| REQ-004 | Implementation Intent; Unresolved Questions | `scripts/agent/http_lifecycle.py` | 2, 4 | AC-1, AC-3 | `tests/agent/test_http_lifecycle.py` | Derived from confirmed evidence |
| REQ-005 | Constraints | `scripts/agent/http_lifecycle.py` | 2, 4 | AC-1, AC-3 | `tests/agent/test_http_lifecycle.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes; Acceptance Criteria | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | 3 | AC-2 | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | 3 | AC-2 | `tests/agent/test_http_lifecycle_stderr_log_manager.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes | `tests/agent/test_http_lifecycle.py` | 3, 4 | AC-1, AC-3 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-004 | Implementation Intent; Unresolved Questions | `tests/agent/test_http_lifecycle.py` | 3, 4 | AC-1, AC-3 | `tests/agent/test_http_lifecycle.py` | Derived from confirmed evidence |
| REQ-005 | Constraints | `tests/agent/test_http_lifecycle.py` | 3, 4 | AC-1, AC-3 | `tests/agent/test_http_lifecycle.py` | Derived from confirmed evidence |
| REQ-006 | Documentation Impact | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | 3 | AC-4 | Documentation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-124010 -->
