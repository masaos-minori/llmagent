## Goal
- Make the post-startup MCP health path log its first failed probe once, with the server key and the secret-masked reason, so `agent.log` distinguishes a clean startup from one that needed the delayed retry, and pin that behavior with a test parallel to the spawn path's visible-first-failure test.

## Priority
High

## Scope
- **In-Scope**: the first-failure handling in `McpServerStarter.verify_health` (`scripts/agent/startup_mcp_starter.py:152-164`) — bind the swallowed exception and add one masked warning before the retry-helper call; `tests/agent/test_startup_mcp_starter.py` (warning assertions on the existing fail-then-retry-pass test and the clean-pass test)
- **Out-of-Scope**: `scripts/agent/shared/retry_helper.py` (Issue Constraint and AI Implementation Instruction: semantics unchanged, behavior reference only); the spawn-path logging that already exists; the repo-wide logging-port decision (filed separately); health timeout configuration; attempt count, retry delay, and shutdown-race behavior (explicitly preserved)
- **Dependencies**: N/A: none (the landed predecessor recorded in Background is context, not an ordering dependency)

## Background
- Fact (HEAD `6177a79e2`, verified 2026-12-21): `scripts/agent/startup_mcp_starter.py:152-164` — `verify_health` calls `_verify_single_health(server_key, cfg, after_retry=False)` inline, catches the failure with `except Exception:` (`:154`) that binds nothing and logs nothing, then calls `retry_once_with_delay(..., skip_first_attempt=True, ...)` (`:156-163`). `scripts/agent/shared/retry_helper.py:49-53` logs its masked "First attempt failed" warning only when the helper itself makes the first attempt (the `not skip_first_attempt` branch), so with `skip_first_attempt=True` neither side logs the first failure.
- Fact: the spawn path in the same module already has the target shape — `start_servers` `:112-117` logs `logger.warning("First attempt failed for MCP subprocess %r: %s", key, mask_secrets(str(e)))` before calling the helper with `skip_first_attempt=True` (`:119-126`); a module-wide search shows these two are the only `skip_first_attempt=True` call sites in `scripts/`.
- Fact: `_verify_single_health` raises `RuntimeError(reason)` for an unproven body (`:204-205`) and lets httpx errors propagate; the inline handler therefore sees either class. The reason strings are server-visible text (e.g. `HTTP 503: ready not proven`), so the new warning must pass through `mask_secrets` like the spawn path does.
- History (re-verified per the Issue's Dependency note): `issues/done/20261219-215116_startuprev004_retry-silent-first-failure.md` fixed the swallowing inside the helper (its first-attempt warning at `retry_helper.py:53` exists today) and recorded the skip-at-call-site case as out of scope; `implementations/done/20261116-094712_01_scripts_agent_shared_retry_helper.py.md` describes the skip option as serving a caller that has "already made, and lost" the first attempt. The helper's own docs (`retry_helper.py:8`) promise first-failure visibility only on the helper-owned-attempt path — consistent with the current code; the health call site provides neither.
- Fact: `plans/done/20261115-215900_startrev002_mcp-start-retry-attempts.md` defines the exactly-two-attempt contract; the tests already pin the probe counts (`tests/agent/test_startup_mcp_starter.py:276-347` assert `route.call_count == 2` for two-failure runs, with comments naming the startrev002 contract).
- Fact (test landscape): `test_verify_health_first_fail_then_retry_pass_logs_after_retry` (`tests/agent/test_startup_mcp_starter.py:614-637`) already builds the target scenario — first probe raises `httpx.ConnectError("refused")`, retry passes, patched-logger asserts the "(after retry)" info — but asserts nothing about warnings, so today's silence passes it. `test_verify_health_first_attempt_pass_logs_plain_message` (`:593-611`) patches the same logger and asserts no "(after retry)" on the clean path. The spawn path's analogue is `TestStartupRetryWithRealRouter::test_two_failures_abort_with_named_error_and_visible_first_failure` (`:490-525`), which asserts a `warning` call carrying the anchor `First attempt failed`, the server key, and the failure reason. The module's logger-patch idiom is `patch("agent.startup_mcp_starter.logger")` with helpers `_verify_ctx()` (server key `srv`, token `s3cret`) and `_info_messages` (`:589-590`).
- Documentation search record: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` describes health probes and token behavior (`:49`) but contains no statement about what the post-startup health check logs on failure, so the Issue's conditional documentation clause is not triggered.
- Size record: `scripts/agent/startup_mcp_starter.py` is 10091 B with no entry in `tools/check_module_size_baseline.txt` (default ceiling 32768 B); `tests/` files are not size-gated.

- Re-verification (2026-12-21, HEAD `7a742b4be`, adversarial pass): the unbound `except Exception:` handler in `verify_health` and the spawn-path analogue are unchanged at the quoted lines.
## Problem
When a subprocess MCP server's first `/health` probe fails during warmup and the delayed retry succeeds, `agent.log` records only the post-retry success line: the inline handler around the first probe discards the exception without logging, and the helper logs nothing under `skip_first_attempt=True`. Operators cannot distinguish a clean startup from one that needed a retry on the very log the operations documentation points them to.

## Reason for Change
The same module already warns on the equivalent spawn-path first failure, so the health-path silence is an unexplained asymmetry, not a documented choice (Issue Reason for Change). The predecessor issue fixed the helper-side swallowing and explicitly left this call-site case open; this Plan closes it.

## Implementation Intent
Keep the exactly-two-attempt design untouched and mirror the spawn path at the call site: bind the caught exception in `verify_health`, log one masked warning naming the server key before the `retry_once_with_delay` call, and extend the existing fail-then-retry-pass test to assert that exactly one such warning exists (anchor text, server key, failure reason), plus a no-warning assertion on the clean-pass test.

## Requirements
- `REQ-001`: A failed first health probe produces exactly one `logger.warning` naming the server key and carrying the secret-masked failure reason (Issue Required Changes and Acceptance Criteria), logged before the retry-helper call.
- `REQ-002`: The exactly-two-attempt semantics, the retry delay, the shutdown race, and the `StartupInterrupted` behavior during the delay are unchanged (Issue Constraints); the post-retry "(after retry)" info line stays as it is and no second log site for the same failure is added.
- `REQ-003`: `retry_helper.py` is not edited; the fix is entirely at the `verify_health` call site (Issue Constraints and AI Implementation Instruction); the spawn path is not edited.
- `REQ-004`: `tests/agent/test_startup_mcp_starter.py` gains the health-path visible-first-failure assertions: the fail-then-retry-pass test asserts exactly one warning call carrying the anchor, `srv`, and the failure reason; the clean-pass test asserts no warning; all existing probe-count and after-retry tests pass unchanged.
- `REQ-005`: The targeted run (`uv run pytest tests/agent/test_startup_mcp_starter.py -v`) and the fast validation gates (`uv run python tools/run_validation_gates.py`, which runs the ruff and CI-form mypy checks for the changed files plus the module-size gate) pass; a full-suite run is only required if a gate selects one (Issue Testing Expectations).
- `REQ-006`: The log text is English and the reason stays secret-masked (Issue Constraints); the masked value goes through the module's existing `mask_secrets` import the same way the spawn path does.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Modify `verify_health` (`:152-164`): bind the caught exception and add one `logger.warning` with the server key and `mask_secrets(str(e))` before the `retry_once_with_delay` call; change nothing else | The unbound, unlogged inline handler is the only place the first health failure is lost | REQ-001, REQ-002, REQ-003, REQ-006; AC-001..AC-003 | Handler `:152-164` and spawn analogue `:112-117` quoted in Background; 10091 B, no baseline entry (checked in Step 3) | `tests/agent/test_startup_mcp_starter.py` | Verified |
| `tests/agent/test_startup_mcp_starter.py` | Extend `test_verify_health_first_fail_then_retry_pass_logs_after_retry` with the exactly-one-warning assertions (anchor, `srv`, `refused`) and `test_verify_health_first_attempt_pass_logs_plain_message` with the no-warning assertion | The existing fail-then-pass test never asserted warnings, so today's silence passes it | REQ-004; AC-001, AC-004 | Test bodies `:593-637` and spawn analogue `:490-525` quoted in Background | the module itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Behavior reference for `skip_first_attempt` and the helper's own first-attempt warning; must stay unedited | REQ-002, REQ-003 |
| `tests/agent/test_startup_mcp_starter.py` probe-count tests | `:276-347` pin the two-probe contract the change must not disturb (read with the target file) | REQ-002 |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | The Issue's conditional documentation check; search record shows no logging statement to keep accurate | Documentation Impact |

## Acceptance Criteria
- `AC-001` (REQ-001): a health run that fails the first probe and passes the retry produces exactly one warning call whose text contains the anchor `First attempt failed`, the server key `srv`, and the failure reason; the existing "(after retry)" info assertion keeps passing in the same test.
- `AC-002` (REQ-002): the two-failure tests keep their `route.call_count == 2` and `[fatal]` raise assertions; the shutdown-related tests pass unchanged; the clean-pass run logs no warning.
- `AC-003` (REQ-003): the diff touches only the two target files; `git diff` on `scripts/agent/shared/retry_helper.py` is empty.
- `AC-004` (REQ-004): `uv run pytest tests/agent/test_startup_mcp_starter.py -v` passes in full.
- `AC-005` (REQ-005, REQ-006): `uv run python tools/run_validation_gates.py` exits `0`; the warning passes the masked value through `mask_secrets` (asserted in code by construction at the call site, mirroring `:116`).

## Tests
- Extended unit tests in `tests/agent/test_startup_mcp_starter.py` (`REQ-004`): fail-then-retry-pass asserts one masked warning (anchor, key, reason); clean-pass asserts no warning.
- Regression: all existing probe-count, after-retry, readiness-decision, timeout, and shutdown tests in the module pass unchanged (`REQ-002`).
- Targeted run plus fast gates (`REQ-005`): `uv run pytest tests/agent/test_startup_mcp_starter.py -v`, then `uv run python tools/run_validation_gates.py` (fast mode; a full-suite run only if a gate selects one, per the Issue's Testing Expectations).

## Documentation Impact
N/A: no doc requires updating. The Issue's conditional clause applies only if `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` states what the startup health check logs; the Background search record shows it describes probe/token behavior only, so there is no statement to keep accurate and no log-line catalog to add.

## Assumptions
- Issue Unresolved Question 1 (intentional or oversight) is resolved as an oversight and fixed: the asymmetry against the spawn path is unexplained, the predecessor issue explicitly left this case open for a follow-up, and the Issue's own framing ("unexplained asymmetry rather than a documented choice") is the owner-decision direction per the memo instructions.
- Issue Unresolved Question 2 (log-site route) is resolved as the call-site warning: the Issue Constraint already states "the fix belongs at the call site", and the helper-owned-attempt alternative would need per-attempt `after_retry` wiring (the inline call uses `after_retry=False`, the helper's call the default `True`) that the helper cannot express without the semantics change the Issue forbids — recorded in Design.
- `mask_secrets(str(e))` on the warning is sufficient masking coverage because the reason strings come from server responses and httpx errors, the same inputs the spawn-path warning already masks.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | No blocking unknown remains: the two Issue questions are resolved above (owner-decision directions recorded in Assumptions and Design) | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Modify | TODO: author judgment | TODO | TODO | TODO |
| `tests/agent/test_startup_mcp_starter.py` | Modify | TODO: author judgment | TODO | TODO | TODO |

## Design
Path A classification: two target files, one log statement plus test assertions, inside an already-documented retry contract; the only real decision (the log-site route) is settled by the Issue's own constraint and a hard technical blocker recorded below.

- Route decision: call-site warning. The helper-owned-attempt alternative (dropping the inline probe) fails the per-attempt message contract: `_verify_single_health` logs the plain pass message when called with `after_retry=False` (inline probe) and the "(after retry)" message on the helper's call (default `after_retry=True`, `scripts/agent/startup_mcp_starter.py:188-212`); delegating both attempts to the helper would give both attempts the same `after_retry` value and break `REQ-003`'s pinned message distinction (`tests/agent/test_startup_mcp_starter.py:593-637`) unless the helper gained attempt awareness — exactly the helper change the Issue bans. The call-site route mirrors the spawn path one-for-one and adds no new semantics.
- Log statement shape: `logger.warning("First attempt failed for MCP subprocess %r health check: %s", server_key, mask_secrets(str(e)))`, placed immediately after binding the exception and before the `retry_once_with_delay` call. The anchor matches the spawn path's `First attempt failed` phrasing so both startup paths grep identically; the `health check` qualifier keeps the failure class distinguishable from a spawn failure when reading `agent.log`. English text, masked reason (`REQ-006`).
- Handler shape: `except Exception as e:` keeps the existing `noqa: BLE001` comment and comment line (the catch-all is the shipped design: any health-check failure retries rather than aborting startup); `StartupInterrupted` cannot arise from `_verify_single_health` (it makes no lifecycle call), so no re-raise branch is added — matching the current code and keeping the shutdown contract untouched.
- Test design: extend the two existing patched-logger tests instead of adding new scenarios — `test_verify_health_first_fail_then_retry_pass_logs_after_retry` gains `warning_calls = [c for c in patched_logger.warning.call_args_list if c.args]`, `len(warning_calls) == 1`, anchor/`srv`/`refused` containment on `warning_calls[0]` (the same assertion shape as the spawn path's test at `:519-525`); the clean-pass test gains the empty-warning assertion that also pins "no second log site". No new fixture is needed: `_verify_ctx` already sets key `srv` and token `s3cret`, and the first-probe `httpx.ConnectError("refused")` reason flows straight into the warning.
- Predictable fallout check (Step 3): the new warning flows through the module-level `logger` only on the failure branch; the caplog-based test at `:138-172` exercises `_verify_single_health` directly (no warning branch), the parametrized two-failure tests (`:256-347`) assert only probe counts and raises with no logger patching, and the spawn-path tests keep their own warning assertions; `retry_helper.py` has no other skip call sites (search record: the only two `skip_first_attempt=True` users are both in this module, spawn already logged and health now logged); tool inventory and generated blocks `not affected`; no Frozen Plan targets either file (checked before writing this row order).
- Validation quality baseline: unit — the two extended tests plus the module's existing contract tests; integration — none added (the module has no integration marker and the Issue caps the run at targeted-plus-gates); production — none required beyond normal deployment (the fix is a log statement; deployment follows the standard `deploy/deploy.sh` rsync of `scripts/` and `tests/`).

## Implementation steps
1. **Phase 1: Health-path first-failure warning**
   - [ ] Change `verify_health` to bind the caught exception and add the single masked warning before the retry-helper call (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-006`; File Path `scripts/agent/startup_mcp_starter.py`)
2. **Phase 2: Test assertions**
   - [ ] Extend the fail-then-retry-pass test with the exactly-one-warning assertions and the clean-pass test with the no-warning assertion (`REQ-004`; File Path `tests/agent/test_startup_mcp_starter.py`)
3. **Phase 3: Verification**
   - [ ] Run `uv run pytest tests/agent/test_startup_mcp_starter.py -v`, then `uv run python tools/run_validation_gates.py` (fast; full suite only if a gate selects one) (`REQ-005`, `AC-004`, `AC-005`; verification)

### Release units
N/A: no release unit (Phase 1 and Phase 2 are validated by the same targeted run; Phase 3 is the gate run)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Unit, first-failure visibility | `uv run pytest tests/agent/test_startup_mcp_starter.py -v` | Exactly one warning (anchor, `srv`, `refused`) on fail-then-pass; no warning on clean pass |
| `scripts/agent/startup_mcp_starter.py` | Regression, attempt/shutdown contracts | the same targeted run | Two-probe counts, `[fatal]` raises, and shutdown tests pass unchanged |
| `scripts/agent/shared/retry_helper.py` | Regression, untouched | `git diff` scope check inside the gate run | Empty diff |
| Changed files | Fast gates (ruff, CI-form mypy, module size) | `uv run python tools/run_validation_gates.py` | Exit `0` |

## Risks
- **Risk**: the new warning double-logs with the helper's own error line on two-failure runs → **Mitigation**: the helper's `logger.error` line names the retry failure, a different event; the first failure gets exactly one warning (pinned by `len(warning_calls) == 1`), the same shape the spawn path already ships.
- **Risk**: masking changes the reason text tests assert → **Mitigation**: the asserted reason `refused` contains no masked pattern; the assertion mirrors the spawn-path test that already passes with masking in place.
- **Risk**: binding `e` reopens a lint or typing finding on the broad catch → **Mitigation**: `e` is used (masking), the existing `noqa: BLE001` stays, and the fast gates run ruff and CI-form mypy over the changed files (`REQ-005`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Health-path first-failure warning | Completed | — | 20261221-211518 |  |
| 2 | Test assertions | Completed | — | 20261221-211518 |  |
| 3 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-205710_01_scripts_agent_startup_mcp_starter.py.md | 1, 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-235027_startuprev001_health-retry-failure-log.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-084700
- **Evidence revision**: 7a742b4be3288f7ebb170dc145557e930b2f0f0c
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Required Changes (one masked first-failure warning naming the server) | `scripts/agent/startup_mcp_starter.py` | 1 | AC-001, AC-002, AC-003 | `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-002 | Issue Constraints (attempt count, delay, shutdown race, after-retry line unchanged) | `scripts/agent/startup_mcp_starter.py` | 1 | AC-001, AC-002, AC-003 | `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-003 | Issue Constraints and AI Implementation Instruction (fix at the call site; retry_helper.py untouched) | `scripts/agent/startup_mcp_starter.py` | 1 | AC-001, AC-002, AC-003 | `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-006 | Issue Constraints (English log text, secret-masked reason) | `scripts/agent/startup_mcp_starter.py` | 1 | AC-001, AC-002, AC-003 | `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and Testing Expectations (health-path test parallel to the spawn path) | `tests/agent/test_startup_mcp_starter.py` | 2 | AC-001, AC-004 | `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-005 | Issue Acceptance Criteria and Testing Expectations (targeted run plus fast validation gates) | N/A: verification only, no file row | 3 | AC-005 |  | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-205710 -->
