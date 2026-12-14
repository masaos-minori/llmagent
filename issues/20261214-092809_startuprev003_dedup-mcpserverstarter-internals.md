# Deduplicate guard and health-probe code in McpServerStarter

## Priority
Medium

## Summary
In `scripts/agent/startup_mcp_starter.py`, extract the verbatim-duplicated required-service guard pair into one helper, compute the SUBPROCESS+HTTP server selection once, and reuse `_verify_single_health()` as the first-attempt probe in `verify_health()` instead of an inlined copy of the same request logic.

## Background
`McpServerStarter` owns MCP subprocess startup (`start_servers`) and the post-startup health poll (`verify_health`), each of which grew its own copy of the same preconditions and probe code during the startup separation refactorings. `scripts/agent/shared/retry_helper.py` already consolidated the retry-once-with-delay skeleton for both stages.

## Problem
Three duplications, all Explicit in code (Confidence: High):
1. The same two guards appear once per stage: `if ctx.services_required.tools is None:` / `if ctx.services_required.lifecycle is None:` at lines 61/63 (`start_servers`) and lines 134/136 (`verify_health`).
2. The SUBPROCESS+HTTP selection condition `cfg.startup_mode == StartupMode.SUBPROCESS and cfg.transport == TransportType.HTTP` exists both as a per-iteration inline check (lines 75-78) and as a list-comprehension filter (lines 139-143).
3. `verify_health()` inlines the first health attempt (build `cfg.url.rstrip("/") + "/health"`, open `httpx.AsyncClient` with `get_effective_health_timeout(cfg)` and `cfg.auth_headers()`, call `self._readiness_failure(...)`, log the pass) in lines 152-166, while the retry attempt uses `_verify_single_health()` (lines 200-221) with the same request logic. Two copies of one probe can drift apart on timeout handling or readiness criteria.

## Reason for Change
The duplicated probes are the highest-risk copies: readiness semantics (`required_capability` ok / legacy `ready`, REQ-005 / D-6) already required follow-up fixes (e.g. `issues/done/20261008-165923_mcphealthauth01_send-the-bearer-token-in-the-post-startup-mcp-health-check.md`), and each fix must currently be applied to two code paths in the same method.

## Implementation Intent
Introduce a small private helper for the required-service guards, hoist the subprocess-server selection to a single computation reused by both stages, and make the first-attempt probe call `_verify_single_health()` directly, feeding its failure into the existing `retry_once_with_delay(...)` path. Preserve the current outcome of the stage: a failed first attempt retries once, and persistent failure degrades the readiness outcome rather than aborting startup.

## Target Files or Areas
- `scripts/agent/startup_mcp_starter.py` (`start_servers`, `verify_health`, `_verify_single_health`)
- `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py` (behavior lock for both stages)

## Required Changes
- Extract one private guard helper (e.g. `_require_mcp_services(ctx)`) raising the same errors as today's four guard lines, and call it from both stages.
- Build the `[(key, cfg)]` list of SUBPROCESS+HTTP servers once (or a small helper) and use it in `start_servers`' loop and `verify_health`'s loop.
- Replace the inlined first-attempt probe in `verify_health()` with a call to `_verify_single_health()`, keeping the same `retry_once_with_delay(...)` wiring and `fatal_prefix` behavior.
- Keep the log messages distinguishable where tests or operators depend on them ("Post-startup health check passed" vs the after-retry variant), or unify them with an explicit decision documented in code.

## Constraints
- Behavior-preserving refactor: same exception types, same retry timing, same shutdown-event racing, same readiness criteria (REQ-005 / D-6).
- `services_required.tools is None` / `lifecycle is None` fail-closed guards are tested defensive behavior (`tests/agent/test_startup_mcp_lifecycle.py` sets them to None); they must stay enforced, only deduplicated.
- `PLC0415` stays excluded repo-wide; do not rely on lint to validate the import cleanup (owned by the circular-import issue).

## Acceptance Criteria
- The guard text for tools/lifecycle exists in exactly one method in the file.
- The SUBPROCESS+HTTP condition appears exactly once in the file.
- `verify_health()` contains no inline `httpx.AsyncClient` probe; the health request logic lives only in `_verify_single_health()`.
- All MCP startup/lifecycle tests pass.

## Testing Expectations
- Existing behavior-lock tests: `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py` (including the first-fail-then-retry and degraded-readiness cases) must pass unchanged in outcome.
- Add or keep one test proving a first-attempt failure and a retry failure produce the same outcome record as before the refactor.
- `uv run ruff check` and `uv run mypy --no-namespace-packages` on the file.

## Documentation Impact
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` documents the post-startup health-check behavior; only verify that its described behavior is unchanged. No content change expected.

## Out of Scope
- Removing or weakening the fail-closed None guards (covered by the completed `issues/done/20261004-143009_as010_no_required_validation.md` decision).
- The lazy-import cleanup and `StartupInterrupted` relocation (separate issue).
- Changing retry counts, delays, or stagger behavior.

## Dependencies
- Recommended order: `issues/20261214-092807_startuprev001_remove-startup-circular-import.md` first (it edits the same file's imports); this issue then works on a cycle-free file.

## Unresolved Questions
- Whether the two health-pass log message variants must stay distinct for operators (`Needs confirmation`; default is to keep them distinct).

## AI Implementation Instruction
Pure deduplication: extract helpers with identical semantics; do not merge the two stages' control flow and do not change severity/outcome recording. If the first-attempt and retry probes are unified, keep the readiness judgment in `_readiness_failure()` as the single source.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` startup path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-092809
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py`
