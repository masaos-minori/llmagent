## Goal
- Rewrite "Serialization Statistics" and the "cumulative" sentence for the session-scoped store and name the new proving test. Reason: Canonical description of the removed counters.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`.

## Assumptions
- Repository evidence (from the Plan): Section from "**Serialization Statistics:**" and "`/mcp` shows cumulative serialization statistics" (checked in Step 3). Verified 20261223: the section was a counter table plus a paragraph stating the counters are module-level state, and the closing sentence cited the recorder test test_counters_keep_their_meaning, which the member 01 companion test replaces; the "Log Format" line above the section carries the cumulative sentence.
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
`docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
### Procedure
- Rewrite the `Serialization Statistics` section and the sentence that says `/mcp` shows cumulative statistics.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- State that `ctx.stats.stat_serialization_events` is the only store, that `/mcp status` summarizes the current session, that `/clear` resets it, and that nothing is printed when it is empty.
- Name the replacement test in `tests/agent/test_tool_run_recorder.py` or `tests/agent/commands/test_cmd_mcp.py` after writing it.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-4` (REQ-004): The diagnostics write is unchanged and the reference check passes.

## Out of Scope
- Scheduling; the diagnostic `serialization_event` record shape.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261223-190200 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | 20261223-190200 |  |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261223-003812_mcpcallref004_serialization-stats-single-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020736_mcpcallref004_serialization-stats-single-source.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094939
- **Related target files**: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
