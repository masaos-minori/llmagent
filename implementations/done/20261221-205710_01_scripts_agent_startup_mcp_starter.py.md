## Goal
- Make `McpServerStarter.verify_health` log exactly one secret-masked warning naming the server key when the first post-startup `/health` probe fails, mirroring the spawn path, so `agent.log` distinguishes a clean startup from one that needed the delayed retry (REQ-001, REQ-006).

## Scope
**Release unit**: N/A: no release unit (Plan: Phase 1 and Phase 2 are validated by the same targeted run)

## Assumptions
- Issue Unresolved Question 1 is resolved as an oversight to fix and Question 2 as the call-site warning (Plan Assumptions; owner-confirmation policy: proceed with the recommended proposal).
- Re-verification 2026-12-21 at HEAD `7a742b4be`: the unbound `except Exception:` handler in `verify_health` (`scripts/agent/startup_mcp_starter.py:152-164`) and the spawn-path analogue (`:112-117`) are unchanged at the quoted lines.
- `StartupInterrupted` cannot arise from `_verify_single_health` (it makes no lifecycle call), so no re-raise branch is added (Plan Design handler shape).

## Design decisions
- Call-site warning, not helper-side logging: delegating both attempts to `retry_once_with_delay` would give both attempts the same `after_retry` value and break the pinned plain-versus-"(after retry)" message distinction unless the helper gained attempt awareness — exactly the helper change the Issue bans (Plan Design Route decision; REQ-003).
- Log shape `logger.warning("First attempt failed for MCP subprocess %r health check: %s", server_key, mask_secrets(str(e)))`: the `First attempt failed` anchor matches the spawn path so both startup paths grep identically; the `health check` qualifier keeps the failure class distinguishable in `agent.log` (Plan Design log shape).

## Alternatives considered
- Drop the inline probe and let the helper own both attempts: rejected — breaks the per-attempt message contract pinned by `tests/agent/test_startup_mcp_starter.py:593-637` and requires the forbidden `scripts/agent/shared/retry_helper.py` change.

## Implementation
### Target file
`scripts/agent/startup_mcp_starter.py`

### Procedure
1. In `verify_health` (`:152-164`): change `except Exception:` to `except Exception as e:` keeping the existing `noqa: BLE001` comment and its explanatory comment line unchanged (REQ-001, REQ-002).
2. Immediately after the handler line, before the `retry_once_with_delay` call, add the single masked warning exactly as the Plan's log shape: `logger.warning("First attempt failed for MCP subprocess %r health check: %s", server_key, mask_secrets(str(e)))` (REQ-001, REQ-006; mirrors the spawn path at `:113-117`).
3. Change nothing else: the `retry_once_with_delay` arguments (`skip_first_attempt=True`, delay, shutdown wiring, `fatal_prefix`), the trailing "retry succeeded" comment, the `lambda: self._verify_single_health(server_key, cfg)` call, and `scripts/agent/shared/retry_helper.py` stay untouched (REQ-002, REQ-003; AC-003).

### Method
- Surgical edit of one handler line plus one added log statement in one branch; no signature, control-flow, or helper change.

### Details
- `mask_secrets` is already imported and used by the spawn path in the same module; no new import (REQ-006).
- The helper's own `logger.error` line on two-failure runs names the retry failure (a different event); the first failure gets exactly one warning, the same shape the spawn path already ships (Plan Risk mitigation).

### Companion test files
- `tests/agent/test_startup_mcp_starter.py`
  - Procedure: extend `test_verify_health_first_fail_then_retry_pass_logs_after_retry` (`:614-637`) with `warning_calls = [c for c in patched_logger.warning.call_args_list if c.args]`, `len(warning_calls) == 1`, and containment of the anchor `First attempt failed`, the server key `srv`, and the reason `refused` in `warning_calls[0]` (assertion shape copied from the spawn-path test at `:519-525`); extend `test_verify_health_first_attempt_pass_logs_plain_message` (`:593-611`) with the empty-warning assertion pinning "no second log site" (REQ-004). No new fixture: `_verify_ctx` already sets key `srv` and the first-probe `httpx.ConnectError("refused")` reason flows straight into the warning.
  - Validation: `uv run pytest tests/agent/test_startup_mcp_starter.py -v` — extended tests pass; all existing probe-count (`:276-347`), after-retry, readiness, timeout, and shutdown tests pass unchanged.

## Compatibility considerations
- Predictable fallout (Plan Design check): the new warning flows through the module-level `logger` only on the health failure branch; the caplog-based test at `:138-172` exercises `_verify_single_health` directly (no warning branch), the parametrized two-failure tests (`:256-347`) assert only probe counts and raises with no logger patching, and the spawn-path tests keep their own assertions; `retry_helper.py` has no other `skip_first_attempt=True` call sites (search record: both are in this module) (REQ-002).
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` contains no statement about what the health check logs on failure (Plan Documentation Impact search record), so no documentation file changes in this procedure.

## Security considerations
- The failure reason is server-visible text (e.g. `HTTP 503: ready not proven`) and any httpx error string; masking goes through the module's existing `mask_secrets` exactly as the spawn path does (REQ-006; AC-005).

## Rollback considerations
- Revert the single commit; the change is one log statement plus test assertions, no persisted state.

## Validation plan
- `uv run pytest tests/agent/test_startup_mcp_starter.py -v` — extended fail-then-pass test asserts exactly one warning (anchor, `srv`, `refused`) and keeps its "(after retry)" info assertion; clean-pass test asserts no warning; all existing contract tests pass (REQ-004, REQ-005; AC-001, AC-002, AC-004).
- `git diff` scope check: only the two target files changed; `scripts/agent/shared/retry_helper.py` diff empty (AC-003).
- `uv run python tools/run_validation_gates.py` — exit 0 (fast mode; full suite only if a gate selects one) (REQ-005; AC-005).

## Completion criteria
- A fail-then-retry-pass health run produces exactly one masked warning naming `srv` with reason `refused` and the `First attempt failed` anchor; the clean-pass run logs no warning; probe-count, `[fatal]` raise, and shutdown tests pass unchanged; `retry_helper.py` is untouched; targeted run and fast gates exit 0 (AC-001..AC-005).

## Out of Scope
- `scripts/agent/shared/retry_helper.py` (any edit banned; REQ-003), the spawn path (already logs), health timeout configuration, attempt count, retry delay, and shutdown-race behavior (explicitly preserved), the repo-wide logging-port decision (startuprev003, separate plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-21 21:35 | 2026-12-21 21:36 | `scripts/agent/startup_mcp_starter.py`: `except Exception as e:` (noqa kept), one masked warning with the `health check` qualifier added before the `retry_once_with_delay` call; nothing else changed |
| 2 | Add or update tests per Validation plan (companion test file) | Completed | 2026-12-21 21:36 | 2026-12-21 21:38 | `tests/agent/test_startup_mcp_starter.py`: fail-then-retry-pass test gained exactly-one-warning + anchor/`srv`/`refused` assertions; clean-pass test gained the no-warning assertion |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-21 21:38 | 2026-12-21 21:40 | `pytest tests/agent/test_startup_mcp_starter.py`: 24 passed; ruff format/check pass; mypy (`scripts/agent/startup_mcp_starter.py`) clean; `git diff scripts/agent/shared/retry_helper.py` empty; `run_validation_gates.py` fast: all gates pass, no full-suite selection |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-006 (code row); REQ-004, REQ-005 via companion and verification steps
- **Source issue**: `issues/20261220-235027_startuprev001_health-retry-failure-log.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-084700_startuprev001_health-retry-failure-log.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-205710
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`
