# Keep tool serialization statistics in one per-session store

## Priority
Low

## Summary
Serialization statistics live both in a module-level counter in tool_run_recorder and in ctx.stats. /clear resets only one of them, so /mcp status shows stale numbers.

## Background
The module counters are documented: docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md "Serialization Statistics" (moved there by plans/done/20261202-142205_healthdocs003, a documentation-only move) lists total_events, total_tools_affected and tools_affected_last_round and states that they reset on agent restart.
Verification (2026-12-23, adversarial re-check): Corrected. The stale output is confirmed from the code; the scope missed the canonical document and several tests. No done issue or plan requires process-wide counters; the only statement is the descriptive section above. rg finds no reader of the counters other than cmd_mcp._write_serialization_stats(), and no reader of stat_serialization_total_overhead_ms outside tests. Priority lowered: diagnostic display only.

## Problem
- Explicit in code: tool_run_recorder._serialization_stats is process-global; RuntimeStats.reset_session() clears ctx.stats.stat_serialization_events only.
- Explicit in code: cmd_mcp._write_serialization_stats() gates on the global total_events and computes total_events = len(events) or stats['total_events'], so after a reset it prints the old event count with an average of 0.0.
- Explicit in code: only total_events of the global counters is read; total_tools_affected and tools_affected_last_round have no production reader.
- Explicit in code: stat_serialization_total_overhead_ms adds the whole round time once per event and has no production reader.
- Explicit in code: the event dicts carry serial_reason, and the reader's fallback key reason is never written.

## Reason for Change
The status command reports numbers that do not belong to the current session.

## Implementation Intent
Make ctx.stats the only store (session scope, matching the other RuntimeStats counters and /clear), remove the module counters and their accessor, drop the unread overhead metric, and rewrite the documented section to describe the session-scoped store.

## Target Files or Areas
- scripts/agent/tool_run_recorder.py
- scripts/agent/tool_runner.py
- scripts/agent/commands/cmd_mcp.py
- scripts/agent/context.py
- docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md
- docs/23_agent/agent_13_reference-api-generated.md (regenerate)
- registry/manifests/agent_api.yaml
- tests/agent/test_tool_run_recorder.py
- tests/agent/test_tool_runner.py
- tests/agent/commands/test_cmd_mcp.py
- tests/agent/services/test_session_transition.py
- tests/agent/test_session_persister.py

## Required Changes
- Remove _serialization_stats, get_serialization_stats() and _record_serialization_stats() and its call in tool_runner (keep the "Serialization impact" log line).
- Compute the /mcp status summary from stat_serialization_events only, and print nothing when the list is empty.
- Remove stat_serialization_total_overhead_ms and the unused "reason" fallback key.
- Remove or rewrite TestSerializationStatsSnapshot, test_counters_keep_their_meaning (cited by mcp_06_06), and the get_serialization_stats patches and overhead assertions in the other tests.

## Constraints
Diagnostic serialization_event records must keep being written.

## Acceptance Criteria
- After /clear, /mcp status shows no serialization line until a new event occurs.
- rg finds no get_serialization_stats or stat_serialization_total_overhead_ms in scripts/, tests/ and docs/.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Required: rewrite "Serialization Statistics" in mcp_06_06 (it names the removed function, the counters, the restart scope and the proving test), and regenerate the reference tables.

## Out of Scope
Changing scheduling or the diagnostic record shape.

## Dependencies
N/A: none

## Unresolved Questions
Resolved (recommended option, proceed): the summary is session-scoped. A process-wide cumulative figure has no reader other than this line, which already derives its breakdown from the session list.

## AI Implementation Instruction
Refactor plus the stale-display fix only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003812
- **Related target files**: scripts/agent/tool_run_recorder.py, scripts/agent/tool_runner.py, docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md, scripts/agent/commands/cmd_mcp.py, scripts/agent/context.py, tests/agent/test_tool_runner.py, tests/agent/commands/test_cmd_mcp.py
