---
title: "Agent Turn Processing Flow - LLM and Tool Loop"
area: agent
tags:
  - agent
  - turn-processing
  - llm-tool-loop
related:
  - agent_03_01_turn-processing-flow-overview.md
  - agent_03_03_turn-processing-flow-workflow-engine.md
  - agent_00_document-guide.md
  - agent_04_01_state-and-persistence-state-model.md
  - agent_02_runtime-architecture.md
---
# Agent Turn Processing Flow - LLM and Tool Loop

- Runtime Architecture → [agent_02_runtime-architecture.md](agent_02_runtime-architecture.md)

## Purpose

To document the processing flow for LLM invocation and the tool loop. This includes collecting streaming responses, handling multiple tool calls, and describing the guard mechanisms.

## Design Intent

### Role and Design of ToolLoopGuard

Within the tool loop, an LLM may potentially call the same tool infinitely. To prevent this, `ToolLoopGuard` sequentially executes the following guards:

1. **Cycle Detection** — If the same set of tool calls is repeated within the last N rounds.
2. **Deduplication** — If the same `(name, args)` is detected more than a certain number of times.
3. **Retry Suppression** — If a failed tool call is invoked again with the same arguments.
4. **Consecutive Errors** — If all tools in a round fail consecutively for a certain number of rounds.
5. **Empty Result Repeat** — If the same tool returns empty results repeatedly within a single turn.
6. **Progress Stagnation** — If the same set of two or more tools keeps being invoked over `progress_stagnation_window` rounds.
7. **Unavailable Repeat** — If one server reports unavailable `tool_unavailable_repeat_max_repeats` times in a row.

If any guard is triggered, subsequent checks are skipped and the loop terminates. Cycle, stagnation, deduplication and retry guards run before the round executes, and a fallback attempt is then made to generate a final answer without calling any further tools. Consecutive errors, empty result repeat and unavailable repeat end the turn as a failure with no fallback.

### Two-Layer Retry Landscape

The turn loop has two independent retry mechanisms at different granularities:

| Layer | Config field | Scope | Relationship to other layers |
|---|---|---|---|
| ToolLoopGuard retry suppression | `tool_error_retry_max` | Per-turn, per-(tool, args) pair within a single LLM turn's tool loop | Independent from WorkflowEngine retry; prevents same (tool, args) from being retried within one turn |
| WorkflowEngine stage-level retry | `retry_policy.max_attempts` of the workflow definition | Stage-level within one turn's workflow run; re-runs a retryable stage (`execute` by default) after a failed attempt | Independent from ToolLoopGuard; operates at the workflow level |

**Key distinction**: These mechanisms do not compose. A ToolLoopGuard retry block does not reduce the WorkflowEngine retry budget; they operate at orthogonal levels of the stack.

No retry spans turns: a turn whose workflow run ends incomplete is not resumed automatically, and a `halted` task is not resumed without explicit user action (see [agent_03_03](agent_03_03_turn-processing-flow-workflow-engine.md#resuming-existing-tasks)). Resubmitting a request starts a new turn.

### Isolation of Incomplete Outputs

If a transport error occurs during LLM streaming resulting in a partial completion, that output is isolated from the regular conversation history. This prevents polluting subsequent LLM context. Partial content is stored in the `session_diagnostics` table and can be inspected via the `/stats` command.

## Responsibility Boundary

### LLM Invocation and Tool Loop

The single `LlmTurnExecutor` instance (created once by the `Orchestrator` and held by the WorkflowEngine side) executes each turn; its `handle_llm_turn(llm_url)` entry point delegates the loop body to a fresh `LLMTurnRunner` instance created per turn. The runner holds no independent authority and is not retained after the turn:

- Constructs payload: `history + tool_definitions + temperature + max_tokens + stream=True`
- Sends to LLM via SSE streaming.
- Collects `content_parts` (text) and `tool_calls_map` (function calls).
- If `finish_reason == "tool_calls"`: Execute tools → Add results → Re-send to LLM.
  - Repeats up to `max_tool_turns` times.
- If `finish_reason != "tool_calls"` or there are no tool calls: Return final answer.
- If `max_tool_turns` is exhausted: Return failure (`Maximum tool turns reached.`).

### Adding to History

`ctx.conv.append_message()` is a validated method; history must only be modified through this method rather than raw `list.append()` (the method validates the message and, on failure, sanitizes it or drops it) (Explicit in code — `scripts/agent/context.py::append_message`).

### Final Answer Fallback on Guard Trigger

When a pre-execution guard (cycle, stagnation, deduplication, retry) is triggered, the system attempts to re-invoke the LLM by injecting a temporary system message:

- The injected system message instructs the model to answer using only information already in the conversation history.
- Executes LLM call with `tool_defs=[]`.
- If `finish_reason != "tool_calls"`: Returns the answer text.
- If `finish_reason == "tool_calls"`: Returns failure.

A guard trip before the assistant message is persisted writes nothing: the unexecuted assistant message is not persisted. A round that fails after the persist leaves a complete round: the assistant message plus one `role='tool'` row per declared `tool_call_id`, the missing ones synthesized by `execute_all_tool_calls()`.

### Hints on Guard Triggering

Upon each guard trigger (cycle, stagnation, dedup, retry, empty_result_repeat, unavailable_repeat), a hint describing the detected pattern is saved to `session_diagnostics` with `kind='guard_hint'`.

These hints are stored exclusively for offline diagnostics and are NOT injected into `ctx.conv.history`. They are distinct from the short messages displayed to the user at the end of the loop.

## Key Constraints

### Message Type Whitelist

Messages constructed by the LLM client's streaming aggregation logic consist only of `role`/`content`/`tool_calls`, ensuring validation always succeeds. The saved content remains consistent with previous raw `.append()` calls.

### Handling Incomplete Outputs

- When a transport error occurs, if `partial_text` is not empty, it is persisted to `session_diagnostics` with an `[INCOMPLETE: {kind}]` prefix.
- It is NOT added to `ctx.conv.history`.
- After each turn, the REPL compares `stat_partial_completions`; if it has increased, a warning is issued.

### Consecutive Tool Errors

- If all tools in a round fail `tool_error_max_consecutive` times consecutively, the tool loop exits.
- For partial failures (only some tools fail), the counter is maintained and reset upon a fully successful round.

### Result Values the Tool Loop Reads

One result object per call (`ToolCallResult`, `scripts/shared/transport_dto.py`) carries the values as
separate fields, so the loop reads them as fields and not from the message text:

- **Code** (`error_type`): the machine-readable fact, read at two points and never from the message
  text. The audit record reads it through `record_tool_exec()` (`scripts/agent/tool_result_audit.py`),
  which derives the recorded outcome from it, and the transport-failure diagnostic is recorded only when
  the code names `transport` (`scripts/agent/tool_result_audit.py::record_transport_failure()`). The retry
  decision reads the outcome, not the code. Text that names a code is display content and reports
  nothing; the field is what the audit record and the ledger read. When no code is reported, `tool`,
  `transport`, and `routing` are the classes the audit record uses, and the vocabulary is defined once in
  [mcp_02_03](../22_mcp/mcp_02_03_audit-logging-and-errors.md#common-error-formats).
- **Write outcome** (`write_outcome`): the value the retry decision reads.
  `ToolLoopGuard.record_no_auto_retry()` records membership in `NO_AUTO_RETRY_OUTCOMES`
  (`scripts/agent/tool_runner.py`, `scripts/agent/tool_loop_guard.py`), and `check_retry()`
  tests that key before the failed-call set (`scripts/agent/tool_loop_guard.py`), so the guard
  decides from the classified outcome rather than from `is_error`. The gate reads the set as a whole,
  so a member added to the vocabulary is refused by this same branch without naming members here; the
  vocabulary and the rule are defined in
  [mcp_02_03](../22_mcp/mcp_02_03_audit-logging-and-errors.md#write-outcomes). An outcome outside the
  set records nothing, so a call with no classified outcome keeps the failed-call behavior, and the
  declared `RetryPolicy` is not consulted at that point.
- The recorded outcome and the failed-call set share one canonical `(tool, args)` key, so the outcome
  override applies to the same pair as the counter in Consecutive Tool Errors above, which stays the
  `is_error`-based counter.

## Operational Notes

- Guard-trigger fallback, incomplete-output inspection via `/stats`, and the opt-in thresholds are described in Final Answer Fallback on Guard Trigger, Isolation of Incomplete Outputs, and Known Limitations.

## Known Limitations

- Cycle detection is fingerprint-based, so tool calls that are functionally equivalent but have different orderings might not be detected as the same pattern.
- Retry suppression is effective only if `tool_error_retry_max > 0`, and empty result repeat detection only if `tool_empty_result_max_repeats > 0`. The tool loop guard logs the effective on/off state of both once at startup (`agent.tool_loop_guard startup diagnostic`). See `scripts/agent/tool_loop_guard.py`.

## Keywords

- LLM invocation and tool loop
- TurnLoopState
- guard methods
- error handling
- validated history append
- append_message
- result values read by the loop
- no-auto-retry outcome set
