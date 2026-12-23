## Goal
- A process retained after a failed `getpgid()` is re-terminated, not reused as running, by the next `start()`, and no manual stop command names a missing pgid.

## Priority
High

## Scope
- **In-Scope**: Failed-start marking on the `getpgid()` failure path; manual stop command for a record without a pgid; tests; the matching sentence in the lifecycle document.
- **Out-of-Scope**: Release of the stderr handle and log tracking on this path; poll timings, readiness rules, termination semantics and outcome classification; startup retry policy; how `ensure_ready()` treats a retained record.
- **Dependencies**: N/A: none

## Background
An unconfirmed startup failure retains the process record with `failed_start` set, so `start()` re-terminates the process before launching. The `getpgid()` failure path was left out of the startup-teardown consolidation (Plan startref004).

## Problem
- `handle_getpgid_failure()` retains an unconfirmed record without `failed_start`, both for an unconfirmed outcome and when the terminator raises.
- `HttpServerLifecycleManager.start()` reuses a live record whose `failed_start` is false, without launching or polling `/health`.
- `McpServerStarter` catches the `OSError` and retries once; the retry reuses the retained process and counts as success.
- Two error logs format `kill -TERM -<pgid>`, which reads `kill -TERM -None` for such a record.

## Reason for Change
A process the agent tried to terminate can be accepted as a successful start, and the documented rule for unconfirmed startup failures does not hold on this path. No known production occurrence.

## Implementation Intent
Reuse the existing failed-start contract and the existing re-termination in `start()`. Keep the record ownership rules unchanged. Put the manual-command text in one place on the record.

## Requirements
- `REQ-001`: A record retained by the `getpgid()` failure path is flagged `failed_start`, so the next `start()` re-terminates it and launches only after a confirmed exit.
- `REQ-002`: The manual stop command in startup and shutdown error logs names the process group when the pgid is known and the pid otherwise.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_process_record.py` | Modify `ManagedProcessRecord`: add `manual_stop_command()` returning the group kill command when `pgid` is set and the pid command otherwise. | Two log sites build the command from a possibly missing `pgid`. | REQ-002 / AC-3 | `ManagedProcessRecord` has `pid: int` and `pgid: int \| None` (checked in Step 3) | `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Verified |
| `scripts/agent/http_lifecycle_subprocess_launcher.py` | Modify `handle_getpgid_failure()`: set `failed_start=True` on the record it creates, before the termination attempt. | The retained record is otherwise reused as running. | REQ-001 / AC-1, AC-2 | the record is built with `pgid=None` and no `failed_start` (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle.py` | Modify `_raise_startup_failure_unconfirmed()`: log the command from `manual_stop_command()`. | It formats `kill -TERM -%s` with `pgid`. | REQ-002 / AC-3 | `_raise_startup_failure_unconfirmed` passes `pgid` into `kill -TERM -%s` (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle_shutdown_coordinator.py` | Modify the unconfirmed-outcome error log: use `manual_stop_command()`. | It formats `kill -TERM -%s` with `pgid`. | REQ-002 / AC-3 | the log call after `record.settle(outcome)` passes `pgid` twice (checked in Step 2) | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Verified |
| `tests/agent/test_lifecycle.py` | Add tests for the retained flag, the following `start()` in both outcomes, and the pid-based command. | The Issue requires these tests. | REQ-001, REQ-002 / AC-1, AC-2, AC-3, AC-4 | `test_getpgid_failure_releases_stderr_and_retains_record` and the undeliverable-signal test do not assert `failed_start` (checked in Step 3) | itself | Verified |
| `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Add a test that a record without `pgid` is reported with the pid command. | The coordinator log text changes for such a record. | REQ-002 / AC-3 | the unconfirmed-exit test asserts `kill -TERM -` only for a record with `pgid` (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify the Process Ownership paragraph: state that the manual action is `kill -TERM <pid>` when the record has no pgid. | It documents only the process-group form. | REQ-002 / AC-5 | the paragraph names `kill -TERM -<pgid>` as the manual action (checked in Step 3) | `tools/check_stale_references.py` via validation gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/http_lifecycle_process_terminator.py` | `terminate_with_timeout` resolves the pgid again on each call, so a later attempt can confirm the exit | REQ-001 |
| `scripts/agent/startup_mcp_starter.py` | The retry that calls `start()` again after the `OSError` | REQ-001 |
| `scripts/agent/lifecycle_router.py` | `ensure_ready()` checks liveness and health without calling `start()` | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): After an unconfirmed `getpgid()` failure, including a terminator exception, the retained record has `failed_start` set.
- `AC-2` (`REQ-001`): A following `start()` over the live retained process launches a new process only after a confirmed exit, and otherwise raises `HttpStartupError`.
- `AC-3` (`REQ-002`): For a record without a pgid, both error logs contain `kill -TERM <pid>` and no log contains `kill -TERM -None`; with a pgid the text stays `kill -TERM -<pgid>`.
- `AC-4` (`REQ-001`): A confirmed exit on the `getpgid()` failure path releases the record as before, and the original `OSError` still propagates.
- `AC-5` (`REQ-002`): The lifecycle document describes both command forms.

## Tests
- `REQ-001`: in `tests/agent/test_lifecycle.py`, assert `failed_start` after the unconfirmed, undeliverable-signal and terminator-raises cases.
- `REQ-001`: in `tests/agent/test_lifecycle.py`, a second `start()` with a confirmable exit launches a new process; with an unconfirmable exit it raises `HttpStartupError` without a second launch and logs the pid command.
- `REQ-001`: in `tests/agent/test_lifecycle.py`, a confirmed exit leaves no record.
- `REQ-002`: in `tests/agent/test_http_lifecycle_shutdown_coordinator.py`, a record without a pgid is reported with `kill -TERM <pid>`; the existing pgid assertion stays.

## Documentation Impact
Update the Process Ownership paragraph of `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` (`REQ-002`): the manual action uses the pid when no pgid is known. The failed-start rule it states already matches `REQ-001`.

## Assumptions
- `os.getpgid()` failing for a child that has not been reaped is very rare on Linux; the change does not depend on how often it occurs.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How often `os.getpgid()` can fail for an unreaped child | No observed occurrence | Not needed for implementation; affects only the practical severity | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_process_record.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_subprocess_launcher.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/http_lifecycle.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_shutdown_coordinator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_lifecycle.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- **Flag placement**: set `failed_start=True` when the record is created. A confirmed exit removes the record, so the flag has no effect there; every retaining path, including a terminator exception or cancellation, is covered by one line. Setting it in each failure branch was rejected as easy to miss.
- **Command text**: one method on `ManagedProcessRecord`, used by both log sites. A missing record in `_raise_startup_failure_unconfirmed()` logs that no process record is available.
- **Following start**: `_reterminate_recorded_failed_start()` is unchanged. On this path the log tracking is already released, so the failure it raises carries an empty stderr tail.
- **Limit**: `ensure_ready()` does not consult `failed_start` for a live process; it accepts one that answers `/health`. This applies to every failed start, not only this path, and is out of scope.
- **Consumer scan** (`failed_start`, `ManagedProcessRecord`): `docs/23_agent/agent_02_runtime-architecture.md` not affected: record fields and release rules do not change; `docs/23_agent/agent_13_reference-api-generated.md` not affected: it lists classes, not methods; test fakes build real records, so no mock needs the new method.
- **Module size**: every `scripts/` target stays under the 32768 B gate (largest is `scripts/agent/http_lifecycle.py` at 21147 B).

## Implementation steps
1. **Phase 1: Command text helper**
   - [ ] Add `manual_stop_command()` to the record (`REQ-002`; `scripts/agent/http_lifecycle_process_record.py`)
2. **Phase 2: Core logic**
   - [ ] Set `failed_start=True` on the record built for the `getpgid()` failure (`REQ-001`; `scripts/agent/http_lifecycle_subprocess_launcher.py`)
   - [ ] Replace the formatted command in the startup-failure log (`REQ-002`; `scripts/agent/http_lifecycle.py`)
   - [ ] Replace the formatted command in the shutdown log (`REQ-002`; `scripts/agent/http_lifecycle_shutdown_coordinator.py`)
3. **Phase 3: Tests and documentation**
   - [ ] Add the retained-flag, following-start and command tests (`REQ-001`, `REQ-002`; `tests/agent/test_lifecycle.py`)
   - [ ] Add the no-pgid shutdown log test (`REQ-002`; `tests/agent/test_http_lifecycle_shutdown_coordinator.py`)
   - [ ] Update the manual-action sentence (`REQ-002`; `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`)
4. **Phase 4: Deployment and verification**
   - [ ] Run the validation gates and the agent tests (`REQ-001`, `REQ-002`; `tests/agent/test_lifecycle.py`)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after the commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/http_lifecycle_subprocess_launcher.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Unit | `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_shutdown_coordinator.py tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_integration.py tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_mcp_starter.py -q` | All pass, new tests included | 235 passed (with the four related lifecycle and starter test files) |
| Changed `scripts/` lines | Coverage | `rules/toolchain.md` section 7 | diff-cover at least 90 | `git diff master -- scripts` empty at plan time, so no changed lines to measure |
| Changed files | Gates | `uv run python tools/run_validation_gates.py --base origin/master` | Exit 0 | Exit 0 before the Plan was written |

## Risks
- **Risk**: A following `start()` now raises `HttpStartupError` where it reported success, so agent startup can fail on this path (low likelihood). → **Mitigation**: Intended; the log gives the pid command to stop the process.
- **Risk**: A persistent `getpgid()` failure makes the re-termination unconfirmed every time (low likelihood). → **Mitigation**: The outcome is reported as a startup failure and the record stays visible to status and shutdown.
- **Risk**: Changing the log text breaks the existing assertion on `kill -TERM -` (low likelihood). → **Mitigation**: The group form is unchanged when a pgid is known; `AC-3` pins both forms.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Command text helper | Completed | — | 20261223-171139 |  |
| 2 | Core logic | Completed | — | 20261223-171139 |  |
| 3 | Tests and documentation | Completed | — | 20261223-171139 |  |
| 4 | Deployment and verification | Completed | — | 20261223-171139 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-170234_1_scripts_agent_http_lifecycle_process_record.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-170234_2_scripts_agent_http_lifecycle_subprocess_launcher.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-170234_3_scripts_agent_http_lifecycle.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-170234_4_scripts_agent_http_lifecycle_shutdown_coordinator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-170234_5_tests_agent_test_lifecycle.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261223-170234_6_tests_agent_test_http_lifecycle_shutdown_coordinator.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-170234_7_docs_22_mcp_mcp_03_04_tool-call-tracing-and-lifecycle.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-144714_startref015_getpgid-failure-process-reuse.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-150127
- **Evidence revision**: e4139f3b670d0caf68d5f08de5b0593fae259a76
- **Related target files**: `scripts/agent/http_lifecycle_process_record.py`, `scripts/agent/http_lifecycle_subprocess_launcher.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_shutdown_coordinator.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle_shutdown_coordinator.py`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Problem; Required Changes (manual stop command) | `scripts/agent/http_lifecycle_process_record.py` | 1 | AC-3 | `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Explicit in issue |
| REQ-001 | Problem; Required Changes (failed_start) | `scripts/agent/http_lifecycle_subprocess_launcher.py` | 2, 4 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Problem; Required Changes (manual stop command) | `scripts/agent/http_lifecycle.py` | 2 | AC-3 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-002 | Problem; Required Changes (manual stop command) | `scripts/agent/http_lifecycle_shutdown_coordinator.py` | 2 | AC-3 | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Explicit in issue |
| REQ-001 | Problem; Required Changes (failed_start) | `tests/agent/test_lifecycle.py` | 3, 4 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Problem; Required Changes (manual stop command) | `tests/agent/test_lifecycle.py` | 3, 4 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-002 | Problem; Required Changes (manual stop command) | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | 3 | AC-3 | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Explicit in issue |
| REQ-002 | Problem; Required Changes (manual stop command) | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | 3 | AC-5 | `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle_shutdown_coordinator.py` command-text tests | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-170234 -->
