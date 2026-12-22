## Goal
- Make a failed first MCP health-check probe during startup post-startup verification write exactly one warning naming the server key and carrying the secret-masked failure reason, and lock that behavior with a test.

## Priority
Medium

## Scope
- **In-Scope**: one first-failure log site in `McpServerStarter.verify_health`; one new health-path test in `tests/agent/test_startup_mcp_starter.py`.
- **Out-of-Scope**: the repo-wide logging-port decision filed by `startuprev003`; the retry helper's own attempt semantics; the spawn-path logging that already exists; health timeout configuration.
- **Dependencies**: both are closed, so no ordering dependency exists. `startuprev004` (archived, landed) fixed the swallowing inside the helper and listed the `skip_first_attempt` semantics as out of scope, which is what left this call-site case open; `startrev002` (archived, landed) defines the exactly-two-attempt semantics this Plan must preserve.

## Background
`scripts/agent/shared/retry_helper.py` documents that a first-attempt failure is logged as a masked warning before the retry delay, but that log exists only where the helper itself makes the first attempt (`retry_helper.py:8` docstring, `:53` warning, active only when `skip_first_attempt` is False; confirmed in Step 2). `McpServerStarter.verify_health` makes the first probe inline, discards the exception, and calls the helper with `skip_first_attempt=True` (`startup_mcp_starter.py:152-163`), so neither side logs it. The spawn path in the same module logs its first failure (`:113-117`), so the asymmetry is real in current source. The archived issue `startuprev004` fixed the identical swallowing inside the helper while recording the skip-at-call-site case as out of scope (`issues/done/20261219-215116_startuprev004_retry-silent-first-failure.md:43`), and the archived procedure `implementations/done/20261116-094712_01_scripts_agent_shared_retry_helper.py.md` describes the skip option as serving a caller that has "already made, and lost" the first attempt.

## Problem
When the first `/health` probe of a subprocess MCP server fails during warmup and the delayed retry succeeds, `agent.log` records only the post-retry success line. `_verify_single_health` raises `RuntimeError` without logging the reason (`startup_mcp_starter.py:205`), and the inline handler around the first probe logs nothing (`:154`), so the failed attempt leaves no evidence in `agent.log` or the startup report.

## Reason for Change
An operator reading `agent.log` cannot distinguish a clean startup from one that needed a retry, on the startup path the operations documentation tells operators to read. The same module already treats the equivalent spawn-path first failure as worth a warning, so the silence on the health path is an unexplained asymmetry rather than a documented choice.

## Implementation Intent
Keep the exactly-two-attempt retry semantics already decided for the startup path, and give the health path the same single first-failure log site the spawn path has. The route is decided by this Plan's own constraints: the helper-owned-attempts route would require changing `retry_helper.py` semantics (out of scope) and the helper's warning line does not name the server key, so only a call-site warning mirroring `start_servers` can satisfy the acceptance criteria. Exactly one site logs the first failure.

## Requirements
- `REQ-001`: A failed first health probe in `McpServerStarter.verify_health` logs exactly one warning naming the server key and carrying the secret-masked failure reason, mirroring the spawn-path warning site.
- `REQ-002`: The attempt count (exactly two, inline first plus one delayed retry), the retry delay, the shutdown race, `StartupInterrupted` behavior when shutdown fires during the retry delay, and the post-retry "(after retry)" info line stay unchanged; no second log site for the same failure.
- `REQ-003`: A test asserts the first-failure warning line on the health path, and the existing startup MCP tests still pass.

## Implementation Target Files
**Freeze status**: Draft

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Modify: add one first-failure warning in the except block around the inline health probe | REQ-001 requires the failure reason to become visible; the block at `verify_health` (`:152-163`) currently discards the exception without logging | REQ-001; REQ-002 | `scripts/agent/startup_mcp_starter.py` `McpServerStarter.verify_health` `:154` logs nothing, `:159` calls the helper with `skip_first_attempt=True`; spawn-path mirror `start_servers` `:113-117` (checked in Step 2) | `tests/agent/test_startup_mcp_starter.py` | Verified |
| `tests/agent/test_startup_mcp_starter.py` | Modify: add a health-path first-failure test parallel to the spawn-path visible-first-failure test | REQ-003 locks the new log line; the existing health-path retry test asserts only the post-retry info line, not a warning | REQ-003 | `tests/agent/test_startup_mcp_starter.py` `test_two_failures_abort_with_named_error_and_visible_first_failure` asserts the warning at `:519-524`; `test_verify_health_first_fail_then_retry_pass_logs_after_retry` `:615-637` asserts only `_info_messages` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Documents the first-attempt warning it performs only when not skipping (`:8`, `:53`); the fix must not change its semantics, so the call site must own the warning | REQ-001; REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001): A health check that fails on the first probe and succeeds after the retry writes exactly one warning that names the server and carries the masked reason.
- AC-2 (REQ-003): A test in `tests/agent/test_startup_mcp_starter.py` asserts that line, and the existing startup MCP tests still pass.
- AC-3 (REQ-001, REQ-002): `uv run ruff check` and the CI mypy form report no finding on the changed files.

## Tests
- REQ-003: targeted pytest on `tests/agent/test_startup_mcp_starter.py` (the new first-failure case plus the existing probe-count cases), then the fast validation gates for the changed module. No full-suite run is needed for a single call-site change unless the gates select one.
- REQ-003: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.

## Documentation Impact
N/A: no documentation change is required. The task-mapped startup-health page describes the health request's token behavior (`agent_10_01 :49`), not what the health path logs, so nothing becomes inaccurate; the existing statement that a failed first start attempt is logged (`:100`) covers the spawn path and stays true. No log-line catalog is added.

## Assumptions
- The silent first attempt on the health path is treated as an oversight, not as an intentional design choice (judgment; the recorded assumption stands unless the owner overrides — see UNK-01).
- The call-site route is the only route this Plan can take: the Issue constraint "do not change `retry_helper.py` semantics" plus the requirement that the warning names the server key exclude the helper-owned route.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the silent first attempt in `verify_health` was an intentional design or an oversight (Issue Unresolved Questions; carried from Step 2 as `Needs confirmation`) | No ADR or doc records a deliberate choice; `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` does not describe health-path log output | Owner decision. Recommended: treat as oversight per the spawn-path asymmetry, which does not change any target row, so this Plan proceeds on the recorded recommendation. Resolved in this pass without owner action: the landed code implements the call-site warning with the helper untouched, which matches the recommendation; the Issue's two-route question is moot because only the call-site route exists in source. Doc citations drift only: `:49`->`:50`, `:100`->`:102` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_starter.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- One first-failure log site only: the warning is added at the call site in `verify_health`, mirroring `start_servers` (`key` in the message, `mask_secrets(str(e))` on the reason), so `skills/DESIGN.md` No secrets in output holds and the helper stays untouched.
- The exactly-two-attempt contract of `startrev002` is preserved: the inline probe stays, the helper is still called with `skip_first_attempt=True`, and the shutdown race inside the helper is unchanged.
- Log text in English, per `rules/coding.md`.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Add one masked first-failure warning naming the server key in the except block of `McpServerStarter.verify_health` (REQ-001; `scripts/agent/startup_mcp_starter.py`).
2. **Phase 2: Tests**
   - [ ] Add a health-path test asserting exactly one warning that names the server and carries the masked reason after first-probe failure plus successful retry (REQ-003; `tests/agent/test_startup_mcp_starter.py`).
3. **Phase 3: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run targeted pytest on `tests/agent/test_startup_mcp_starter.py` and the fast validation gates for the changed files (REQ-003; `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Unit | `uv run pytest tests/agent/test_startup_mcp_starter.py` | New first-failure case passes; existing probe-count cases still pass |
| `tests/agent/test_startup_mcp_starter.py` | Unit (self) | `uv run python tools/run_validation_gates.py` | ruff and mypy clean on the changed files; diff-cover reaches `--fail-under=90` on the changed `scripts/` lines |

## Risks
- **Risk**: a second log site appears for the same failure (double logging) → **Mitigation**: the acceptance criterion states exactly one warning; the new test asserts the warning-call count, and the post-retry info line stays as it is.
- **Risk**: the new warning leaks an unmasked reason → **Mitigation**: reuse `mask_secrets` as the spawn-path site does; `check_mock_patch_targets` and the secrets-masker guard remain in place.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add one masked first-failure warning in `verify_health` | N/A | — | — | N/A for this pass: already landed before it. The except block at scripts/agent/startup_mcp_starter.py:154-160 now warns with the server key (:158) and the masked reason; the plan's claim ':154 logs nothing' was accurate only at generation time, stale at re-verification. Warning added by commit fc0798cf9 (2026-12-21, unrelated startup-diagnostics fix). Citation drift: helper call :159->:166, _verify_single_health raise :205->:212; spawn mirror :113-117 confirmed |
| 2 | Add the health-path first-failure test | N/A | — | — | N/A for this pass: already landed. test_verify_health_first_fail_then_retry_pass_logs_after_retry (def :618, cited :615-637) asserts exactly one first-failure warning (:642-643) naming the server (:646) with the masked reason (:648); the claim 'asserts only _info_messages' is stale. Clean-startup no-warning guard at :612-613. Added by commit c19f7c47b (2026-12-21) |
| 3 | Deploy hand-off and targeted verification | Completed | — | 20261222-161136 | Verification run this pass: targeted pytest tests/agent/test_startup_mcp_starter.py 24 passed; ruff format/check and mypy Pass on the two target files. diff-cover N/A (no implementation diff in this pass). Deploy hand-off N/A: nothing new to deploy. No procedure generated: both rows were already resolved at HEAD bc9f94d6c |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-235027_startuprev001_health-retry-failure-log.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-092855
- **Evidence revision**: {sha} — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem + Required Changes; asymmetry verified at `scripts/agent/startup_mcp_starter.py:154` vs `:113-117`; the asymmetry is closed by the warning landed at `:157-160` (commit fc0798cf9), re-verified this pass | `scripts/agent/startup_mcp_starter.py` | Phase 1 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Constraints; two-attempt contract verified at `scripts/agent/shared/retry_helper.py:49-63`; preserved unchanged by the landed call-site code (`skip_first_attempt=True` at `scripts/agent/startup_mcp_starter.py:166`), single-site rule held (one warning, one post-retry info line) | `scripts/agent/startup_mcp_starter.py` | Phase 1 | AC-1 | Validation plan row 1 | Explicit in issue |
| REQ-003 | Testing Expectations; existing health-path test asserts only the info line (`tests/agent/test_startup_mcp_starter.py:615-637`); that same test now asserts the warning (`:642-648`, commit c19f7c47b), re-verified this pass | `tests/agent/test_startup_mcp_starter.py` | Phase 2 | AC-2 | Validation plan row 2 | Confirmed by repository evidence |
