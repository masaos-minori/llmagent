## Goal
- `ctx.stats` is the only store of serialization statistics, so `/mcp status` shows session-scoped numbers that `/clear` resets.

## Priority
Low

## Scope
- **In-Scope**: Remove the module counters, their accessor and updater, the unread overhead metric and the unused `reason` fallback; compute the status line from the session list; rewrite the documented section; update the tests.
- **Out-of-Scope**: Scheduling; the diagnostic `serialization_event` record shape.
- **Dependencies**: N/A: none. `tool_runner.py` and `test_tool_runner.py` are also edited by earlier Plans (on other lines).

## Background
The module counters are documented in `mcp_06_06`; no other reader than `cmd_mcp` exists.

## Problem
`tool_run_recorder._serialization_stats` is process-global while `RuntimeStats.reset_session()` clears only the session list, so after a reset `/mcp status` prints the old event count with average 0.0.

## Reason for Change
The status command reports numbers that do not belong to the current session.

## Implementation Intent
Session scope, matching the other `RuntimeStats` counters and `/clear` (resolved in the issue).

## Requirements
- `REQ-001`: The module counters, `get_serialization_stats()` and `_record_serialization_stats()` are removed; the "Serialization impact" log line stays.
- `REQ-002`: The `/mcp status` summary is computed from `stat_serialization_events` only and prints nothing when the list is empty.
- `REQ-003`: `stat_serialization_total_overhead_ms` and the `reason` fallback key are removed.
- `REQ-004`: Diagnostic `serialization_event` records are still written, and `mcp_06_06` and the generated references describe the session-scoped store.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_run_recorder.py` | Modify: delete the counters and accessor, turn `_record_serialization_stats()` into a log-only `_log_serialization_impact()`, delete the overhead increment and fix the module docstring. | It owns the process-global store. | REQ-001, REQ-003 / AC-1, AC-3 | `_serialization_stats`, `get_serialization_stats`, `stat_serialization_total_overhead_ms +=` (checked in Step 2) | `tests/agent/test_tool_run_recorder.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify the import and the call to the log-only function. | It calls the removed updater. | REQ-001 / AC-3 | `_record_serialization_stats(serialization_events)` in `_execute_with_dag` (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/commands/cmd_mcp.py` | Modify `_write_serialization_stats()` to use only the session list and the `serial_reason` key. | It gates on the global counter. | REQ-002, REQ-003 / AC-2 | `get_serialization_stats()` gate and `e.get("reason", ...)` fallback (checked in Step 2) | `tests/agent/commands/test_cmd_mcp.py` | Verified |
| `scripts/agent/context.py` | Modify `RuntimeStats`: delete `stat_serialization_total_overhead_ms` and its reset. | No production reader. | REQ-003 / AC-3 | Lines 285 and 302 (checked in Step 2) | `tests/agent/services/test_session_transition.py` | Verified |
| `tests/agent/test_tool_run_recorder.py` | Modify: replace `test_counters_keep_their_meaning` with a case for the log line and the session list. | It tests the removed counters. | REQ-001, REQ-004 / AC-3, AC-4 | `TestSerializationCountersUnchanged` (checked in Step 3) | itself | Verified |
| `tests/agent/test_tool_runner.py` | Modify: delete `TestSerializationStatsSnapshot`, its import and the overhead assertions. | They use removed names. | REQ-001, REQ-003 / AC-3 | Import at line 35 and `class TestSerializationStatsSnapshot` (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_cmd_mcp.py` | Modify: remove the `get_serialization_stats` patches and add the after-reset case. | They patch a removed name. | REQ-002 / AC-2 | Patches at lines 653 and 682 (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_session_transition.py` | Modify: remove the overhead seeding and assertion. | The field is removed. | REQ-003 / AC-3 | Lines 133 and 145 (checked in Step 2) | itself | Verified |
| `tests/agent/test_session_persister.py` | Modify: remove the overhead seeding. | The field is removed. | REQ-003 / AC-3 | Line 967 (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Rewrite "Serialization Statistics" and the "cumulative" sentence for the session-scoped store and name the new proving test. | Canonical description of the removed counters. | REQ-004 / AC-4 | Section from "**Serialization Statistics:**" and "`/mcp` shows cumulative serialization statistics" (checked in Step 3) | `tools/run_validation_gates.py` (gate) | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate the manifest. | It lists the accessor. | REQ-004 / AC-4 | Entry `get_serialization_stats` (checked in Step 3) | `tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify: regenerate the guarded block. | It lists the accessor. | REQ-004 / AC-4 | Row `get_serialization_stats` (checked in Step 3) | `tools/generate_reference_table.py --check` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/commands/_mcp_stubs.py` | Provides the session list to the command tests. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-002): A status call with an empty session list prints no serialization line, including after `/clear`.
- `AC-2` (REQ-002): With events in the list, the line shows their count and average.
- `AC-3` (REQ-001, REQ-003): `rg` finds no `get_serialization_stats` or `stat_serialization_total_overhead_ms` in `scripts/`, `tests/` and `docs/`.
- `AC-4` (REQ-004): The diagnostics write is unchanged and the reference check passes.

## Tests
- `REQ-002`: events present; empty list; list cleared by `RuntimeStats.reset_session()`.
- `REQ-001`, `REQ-004`: the log line and the diagnostics call.

## Documentation Impact
Required: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` and the regenerated reference block.

## Assumptions
- Owner decision (resolved in the issue): options were (a) session scope, (b) process-wide counters. (a) is adopted as the recommended option, matching the other `RuntimeStats` counters and `/clear`; no reader of a process-wide figure exists. Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not as an individually given approval.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_run_recorder.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Low | 10 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_mcp.py` | Modify | Low | 7 | High (98% single author) | not applicable (rsynced) |
| `scripts/agent/context.py` | Modify | Medium | 16 | High (96% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_run_recorder.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_session_transition.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_persister.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 39 | High (100% single author) | not applicable (rsynced) |

## Design
- Keeping the log line: `_log_serialization_impact(events)` sits where `_record_serialization_stats()` is called, so the line keeps its position before execution; it does nothing for an empty tuple.
- Summary: return when the list is empty; `total_events = len(events)`.
- Consumer scan: every non-document use of the removed names is a target row; `_mcp_stubs.py` is not affected: it sets only the event list.
- Module size: all files shrink.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Remove the counters and add the log-only function (REQ-001, REQ-003; `scripts/agent/tool_run_recorder.py`)
   - [ ] Update the call (REQ-001; `scripts/agent/tool_runner.py`)
   - [ ] Rewrite the summary (REQ-002; `scripts/agent/commands/cmd_mcp.py`)
   - [ ] Delete the field (REQ-003; `scripts/agent/context.py`)
2. **Phase 2: Tests**
   - [ ] Update the five modules (REQ-001 to REQ-003; `tests/agent/test_tool_run_recorder.py`, `tests/agent/test_tool_runner.py`, `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/test_session_persister.py`)
3. **Phase 3: Documentation**
   - [ ] Rewrite the section (REQ-004; `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`)
   - [ ] Run the generator (REQ-004; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`)
4. **Phase 4: Deployment & Verification**
   - [ ] Run the validation plan (REQ-001 to REQ-004)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push (user decision)

### Release units
**Unit**: single store | **Phases**: 1, 2 | **Reason**: phase 1 removes names the tests import.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Five test modules | Unit | `uv run pytest tests/agent/test_tool_run_recorder.py tests/agent/test_tool_runner.py tests/agent/commands/test_cmd_mcp.py tests/agent/services/test_session_transition.py tests/agent/test_session_persister.py` | All pass | 270 passed |
| Generated reference | Check | `uv run python tools/generate_reference_table.py --check` | No drift | Not run at plan time; run after regeneration |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A remaining reader of the removed field or accessor → **Mitigation**: mypy and `rg` before and after
- **Risk**: `mcp_06_06` cites a test that no longer exists → **Mitigation**: name the replacement test in the rewritten section

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Make the session list the only store | Completed | 20261223-185247 | 20261223-190801 |  |
| 2 | Update the tests of the removed names | Completed | 20261223-185247 | 20261223-190801 |  |
| 3 | Rewrite the section and regenerate | Completed | 20261223-185247 | 20261223-190801 |  |
| 4 | Verify and hand off deployment | Completed | — | — | deployed to /opt/llm at 23ac5565c (binaries rebuilt, agent restarted, all MCP health checks ok) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-094939_01_scripts_agent_tool_run_recorder.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094939_02_scripts_agent_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094939_03_scripts_agent_commands_cmd_mcp.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094939_04_scripts_agent_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094939_09_tests_agent_test_session_persister.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094939_10_docs_22_mcp_mcp_06_06_end-to-end-tool-call-tracing.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-094939_11_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-094939_12_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003812_mcpcallref004_serialization-stats-single-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-020736
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/tool_run_recorder.py`, `scripts/agent/tool_runner.py`, `scripts/agent/commands/cmd_mcp.py`, `scripts/agent/context.py`, `tests/agent/test_tool_run_recorder.py`, `tests/agent/test_tool_runner.py`, `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_session_transition.py`, `tests/agent/test_session_persister.py`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: remove counters | `scripts/agent/tool_run_recorder.py` | 1 | AC-1, AC-3 | `tests/agent/test_tool_run_recorder.py` | Explicit in issue |
| REQ-003 | Required Changes: overhead and fallback key | `scripts/agent/tool_run_recorder.py` | 1 | AC-1, AC-3 | `tests/agent/test_tool_run_recorder.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: remove counters | `scripts/agent/tool_runner.py` | 1 | AC-3 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-002 | Required Changes: summary from the session list | `scripts/agent/commands/cmd_mcp.py` | 1 | AC-2 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: overhead and fallback key | `scripts/agent/commands/cmd_mcp.py` | 1 | AC-2 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: overhead and fallback key | `scripts/agent/context.py` | 1 | AC-3 | `tests/agent/services/test_session_transition.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: remove counters | `tests/agent/test_tool_run_recorder.py` | 2 | AC-3, AC-4 | `tests/agent/test_tool_run_recorder.py` | Explicit in issue |
| REQ-004 | Constraints and Documentation Impact | `tests/agent/test_tool_run_recorder.py` | 2 | AC-3, AC-4 | `tests/agent/test_tool_run_recorder.py` | Explicit in issue |
| REQ-001 | Required Changes: remove counters | `tests/agent/test_tool_runner.py` | 2 | AC-3 | `tests/agent/test_tool_runner.py` | Explicit in issue |
| REQ-003 | Required Changes: overhead and fallback key | `tests/agent/test_tool_runner.py` | 2 | AC-3 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: summary from the session list | `tests/agent/commands/test_cmd_mcp.py` | 2 | AC-2 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: overhead and fallback key | `tests/agent/services/test_session_transition.py` | 2 | AC-3 | `tests/agent/services/test_session_transition.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: overhead and fallback key | `tests/agent/test_session_persister.py` | 2 | AC-3 | `tests/agent/test_session_persister.py` | Confirmed by repository evidence |
| REQ-004 | Constraints and Documentation Impact | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 3 | AC-4 | Reference check | Explicit in issue |
| REQ-004 | Constraints and Documentation Impact | `registry/manifests/agent_api.yaml` | 3 | AC-4 | Reference check | Explicit in issue |
| REQ-004 | Constraints and Documentation Impact | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-4 | Reference check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-094939 -->
