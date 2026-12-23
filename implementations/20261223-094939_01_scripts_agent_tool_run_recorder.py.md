## Goal
- Modify: delete the counters and accessor, turn `_record_serialization_stats()` into a log-only `_log_serialization_impact()`, delete the overhead increment and fix the module docstring. Reason: It owns the process-global store.

## Scope
**Release unit**: single store
- One file: `scripts/agent/tool_run_recorder.py`.

## Assumptions
- Repository evidence (from the Plan): `_serialization_stats`, `get_serialization_stats`, `stat_serialization_total_overhead_ms +=` (checked in Step 2).
- Owner decision (resolved in the issue): options were (a) session scope, (b) process-wide counters. (a) is adopted as the recommended option, matching the other `RuntimeStats` counters and `/clear`; no reader of a process-wide figure exists. Adopted under the owner's written instruction "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。", not as an individually given approval.

## Design decisions
- Keeping the log line: `_log_serialization_impact(events)` sits where `_record_serialization_stats()` is called, so the line keeps its position before execution; it does nothing for an empty tuple.
- Summary: return when the list is empty; `total_events = len(events)`.
- Consumer scan: every non-document use of the removed names is a target row; `_mcp_stubs.py` is not affected: it sets only the event list.
- Module size: all files shrink.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/tool_run_recorder.py`
### Procedure
- Delete `_serialization_stats` and `get_serialization_stats()`.
- Replace `_record_serialization_stats()` with `_log_serialization_impact()`.
- Delete the overhead increment and fix the module docstring.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- `_log_serialization_impact(serialization_events)`: return for an empty tuple; otherwise log the unchanged `Serialization impact: %d tools grouped serially (normally would run in parallel)` line with the sum of `tools_count`.
- Delete `ctx.stats.stat_serialization_total_overhead_ms += elapsed_ms`; keep the event append and the diagnostics record. Remove `elapsed_ms` only if nothing else reads it.

### Companion test files
- `tests/agent/test_tool_run_recorder.py`
  - Procedure: Replace `test_counters_keep_their_meaning` (`TestSerializationCountersUnchanged`) with a case for the log line (non-empty and empty input) and the session list plus diagnostics call.
  - Validation: `uv run pytest tests/agent/test_tool_run_recorder.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_tool_run_recorder.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (REQ-002): A status call with an empty session list prints no serialization line, including after `/clear`.
- `AC-3` (REQ-001, REQ-003): `rg` finds no `get_serialization_stats` or `stat_serialization_total_overhead_ms` in `scripts/`, `tests/` and `docs/`.

## Out of Scope
- Scheduling; the diagnostic `serialization_event` record shape.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261223-003812_mcpcallref004_serialization-stats-single-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020736_mcpcallref004_serialization-stats-single-source.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094939
- **Related target files**: `scripts/agent/tool_run_recorder.py`, `tests/agent/test_tool_run_recorder.py`
