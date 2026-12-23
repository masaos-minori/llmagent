## Goal
- Modify the import and the call to the log-only function. Reason: It calls the removed updater.

## Scope
**Release unit**: single store
- One file: `scripts/agent/tool_runner.py`.

## Assumptions
- Repository evidence (from the Plan): the call _record_serialization_stats(serialization_events) in `_execute_with_dag` (checked in Step 2). Verified 20261223: one import entry in the `agent.tool_run_recorder` import block and one call in `_execute_with_dag()`, after `_log_dag_buckets()` and before `_run_plan_batches()`; no other `scripts/` caller. The updater name is removed by member 01.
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
`scripts/agent/tool_runner.py`
### Procedure
- Import and call `_log_serialization_impact` (new) in place of the updater _record_serialization_stats.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- The call stays at the same position in `_execute_with_dag()`, before execution.

### Companion test files
- `tests/agent/test_tool_runner.py`
  - Procedure: Delete TestSerializationStatsSnapshot, the get_serialization_stats import and every stat_serialization_total_overhead_ms seeding or assertion. Verified 20261223: the class held only test_stats_are_a_copy_of_the_module_counters, and the four occurrences of the overhead name were all seedings (`= 0.0`) with no assertion on the field.
  - Validation: `uv run pytest tests/agent/test_tool_runner.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_tool_runner.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-3` (REQ-001, REQ-003): `rg` finds no get_serialization_stats or stat_serialization_total_overhead_ms in `scripts/`, `tests/` and `docs/`.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261223-003812_mcpcallref004_serialization-stats-single-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020736_mcpcallref004_serialization-stats-single-source.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094939
- **Related target files**: `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`
