## Goal
- Modify `_write_serialization_stats()` to use only the session list and the `serial_reason` key. Reason: It gates on the global counter.

## Scope
**Release unit**: single store
- One file: `scripts/agent/commands/cmd_mcp.py`.

## Assumptions
- Repository evidence (from the Plan): the get_serialization_stats() gate and the e.get("reason", ...) fallback (checked in Step 2). Verified 20261223: `_write_serialization_stats()` is a method of the status mixin, its body was the local import, the `total_events` gate, `total_events = len(events) or stats["total_events"]`, the reason/trigger/affected loop and the three output lines; the only `ctx.stats` read in the module is the event list. The accessor name is removed by member 01.
- Owner decision (resolved in the issue): options were (a) session scope, (b) process-wide counters. (a) is adopted as the recommended option, matching the other `RuntimeStats` counters and `/clear`; no reader of a process-wide figure exists. Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not as an individually given approval.

## Design decisions
- Keeping the log line: `_log_serialization_impact(events)` sits where the round updater was called, so the line keeps its position before execution; it does nothing for an empty tuple.
- Summary: return when the list is empty; `total_events = len(events)`.
- Consumer scan: every non-document use of the removed names is a target row; `_mcp_stubs.py` is not affected: it sets only the event list.
- Module size: all files shrink.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/commands/cmd_mcp.py`
### Procedure
- Rewrite `_write_serialization_stats()` to use only `ctx.stats.stat_serialization_events`.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Delete the local import and the global gate; return when the list is empty; `total_events = len(events)`.
- `reason = e.get("serial_reason") or "unknown"`; drop the `reason` fallback key. Output format is unchanged. Verification note (20261223): the Plan wrote `e.get("serial_reason", "unknown")`, but the production writer stores `serial_reason` as `se.reason`, which is `""` for an unannotated trigger, so a default-argument form would print an empty reason label instead of the current `unknown`. The `or` form keeps the printed label identical while still removing the legacy `reason` key fallback, which is what `REQ-003` asks for.

### Companion test files
- `tests/agent/commands/test_cmd_mcp.py`
  - Procedure: Remove the two get_serialization_stats patches and add a case: after `RuntimeStats.reset_session()` (or an empty list) no serialization line is printed. Verified 20261223: the patches were in `test_serialization_stats_shown_when_events_present` and `test_serialization_stats_hidden_when_no_events`; the second already covers the empty list, so the added case must seed the session list, call `RuntimeStats.reset_session()` on a real `RuntimeStats` instance and assert no serialization line (AC-1). The added case is `test_serialization_stats_hidden_after_session_reset` (new).
  - Validation: `uv run pytest tests/agent/commands/test_cmd_mcp.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/commands/test_cmd_mcp.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-2` (REQ-002): With events in the list, the line shows their count and average.

## Out of Scope
- Scheduling; the diagnostic `serialization_event` record shape.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261223-190200 |  |
| 2 | Add or update tests per Validation plan | Completed | — | 20261223-190200 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261223-190200 |  |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-003812_mcpcallref004_serialization-stats-single-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020736_mcpcallref004_serialization-stats-single-source.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094939
- **Related target files**: `scripts/agent/commands/cmd_mcp.py`, `tests/agent/commands/test_cmd_mcp.py`
