---
title: "Agent Turn Processing Flow - Overview"
area: agent
tags:
  - agent
  - turn-processing
  - overview
related:
  - agent_03_02_turn-processing-flow-llm-tool-loop.md
  - agent_03_03_turn-processing-flow-workflow-engine.md
  - agent_00_document-guide.md
  - agent_04_01_state-and-persistence-state-model.md
  - agent_06_01_tool-execution-and-approval-execution.md
  - agent_02_runtime-architecture.md
---
# Agent Turn Processing Flow - Overview

- Runtime Architecture → [agent_02_runtime-architecture.md](agent_02_runtime-architecture.md)

## Purpose

To document the exact sequence of operations in a single conversation turn, including state transitions, error handling paths, and behavior during partial completion.

## Design Intent

Execution via the workflow engine is mandatory. Failure to load workflow definitions is detected at startup as a `RuntimeError`, and there are no fallback paths for direct execution. This design ensures all side-effecting operations are traceable and that workflow state persists across process boundaries.

## Responsibility Boundary

### Single Turn Processing Flow

``` text
User input (line)
   │
   ├─ line.startswith("/")
   │    └─ CommandRegistry.dispatch(line)     — Slash command, no LLM call
   │
   └─ Orchestrator.handle_turn(line)
        │
        ① Turn Start Processing
        │    → Generate current_turn_id
        │    → Issue audit log: turn_start  (start of the Orchestrator._execute_turn bracket)
        │    → Start WorkflowEngine.run(task, plan_fn, execute_fn, verify_fn)
        │         (plan_fn does nothing; turn start processing is already completed here)
        │
        ② Memory Injection and Mode Classification          [Once-per-turn entry step, before WorkflowEngine.run()]
        │    → MemoryInjectionService.on_user_prompt() retrieves relevant memories
        │    → Inject memory snippets as "system" role messages
        │    → classify_and_inject_mode(): Classifies query into MDQ/RAG and injects hints as "_ephemeral" system messages
        │
        ③ User Message Addition
         │    → Sync system prompt
         │    → Add user message to history
         │    → AgentSession.save("user", content)
         │
        ④ History Compression
         │    → HistoryManager.compress(history)
         │    → If character/token limit exceeded, replace oldest turns with LLM summary
         │
         ⑤ LLM Turn Processing                    [WorkflowEngine's execute stage — per-attempt, retried per policy]
          │    → LlmTurnExecutor.handle_llm_turn(llm_url)
         │         → per-turn loop body delegated to a fresh LLMTurnRunner (created per turn, not retained)
         │         ├─ LLMClient.stream(url, history, tool_defs)
         │         │    → SSE streaming → on_token callback → CLIView.write_token()
         │         │    → Collect content_parts + tool_calls_map
         │         │
         │         └─ Tool Loop (internal, up to max_tool_turns):
         │              → execute_all_tool_calls()
         │                   → scheduler decides serial vs parallel groups (agent_06_01)
         │                   → ToolExecutor.execute(tool_name, args)
         │                   → Add tool results to history as "tool" role
         │                        (Denied tool calls are added via extend_messages())
         │              → Re-send history to LLM
         │              → ToolLoopGuard: Guards against duplication/cycles/retries/consecutive errors
         │
        ⑥ Turn End Processing                    [Within the Orchestrator's _execute_turn bracket]
             → Issue audit log: turn_end on every exit path  (same _execute_turn bracket)
             → Set current_turn_id = None
```

### Implementation note: Always goes through the workflow engine

A workflow definition load failure makes `Orchestrator` construction fail, so `handle_turn()` always has a definition. Steps ②③④ are the once-per-turn entry step and run before the engine; step ⑤ is the `execute` stage callback (per-attempt, retried per the policy); `plan_fn` and `verify_fn` are placeholder callbacks that do no work; turn-end work belongs to the `_execute_turn` bracket. For stage composition, see [agent_03_03_turn-processing-flow-workflow-engine.md](agent_03_03_turn-processing-flow-workflow-engine.md).

### Background Task Failure Threshold Notification

The session title generation task scheduled on the first turn manages consecutive failure counts upon completion.

- When the consecutive failure threshold is reached, `BgTaskMonitor.notify_bg_failure_threshold()` is called exactly once.
- `BgTaskMonitor.notify_bg_failure_threshold()` guarantees notification to the user. If an exception occurs, it falls back to `logger.critical()` and does not propagate the exception.

## Key Constraints

### Memory Injection

- Triggered in step ② if `AgentConfig.use_memory_layer=True`.
- `/undo` removes these injected messages and mode classification hints.
- Memory injection is added via `append_message(msg, source="memory_injection")` with validation.

### MDQ/RAG Mode Classification

- `classify_and_inject_mode()` runs in the once-per-turn entry step (with memory injection), before the user message is added and before the engine runs.
- If `ctx.cfg.mdq_rag_mode` is `"mdq"` or `"rag"` (default `"auto"`, read at startup from `agent.toml`; an agent restart applies a change), that setting is used as is and is not second-guessed by the keyword validation; otherwise keyword heuristics decide MDQ vs RAG.
- Even if identified as MDQ mode, if an MCP server with the `search_docs` tool is unavailable, it falls back to RAG.
- A hint string is added as a `"system"` role message with `_ephemeral: true` based on the classification result.

### System Prompt Sync

- The conversation state manager's system-prompt sync runs when the user message is appended in step ③, before the message is added.
- If `ctx.conv.history[0]` is already in the `"system"` role, its `content` is overwritten.
- New system messages are validated before insertion.

### History Compression

- Triggered every turn in step ④ (does nothing if below threshold).
- Selects the oldest turns based on importance scores.
- The most recent `history_protect_turns` pair of turns is protected from compression.
- On success: displays a compression notification.
- If LLM call fails while exceeding character limits: discards messages starting from the lowest importance.

## Operational Notes

- Partial content is separated from regular conversation history so as not to pollute subsequent LLM context.

## Keywords

- one-turn processing flow
- memory injection detail
- mdq/rag mode classification
- system prompt sync detail
- validated history append/insert
- validated tool result/denied-message append
- workflow engine mandatory execution path
- history compression detail
