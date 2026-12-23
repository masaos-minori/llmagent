---
title: "Agent Tool Execution and Approval - Execution"
area: agent
tags:
  - agent
  - tool-execution
related:
  - agent_00_document-guide.md
  - agent_06_02_tool-execution-and-approval-approval.md
  - agent_06_03_tool-execution-and-approval-concurrency-safety.md
  - agent_06_04_tool-execution-and-approval-canonical.md
  - agent_04_01_state-and-persistence-state-model.md
  - security_02_high-risk-tool-common-policy.md
  - agent_03_01_turn-processing-flow-overview.md
  - mcp_03_01_dispatch-and-routing.md
---

# Agent Tool Execution and Approval

- Turn Flow → [agent_03_01_turn-processing-flow-overview.md](agent_03_01_turn-processing-flow-overview.md)
- MCP Routing → [mcp_03_01_dispatch-and-routing.md](../22_mcp/mcp_03_01_dispatch-and-routing.md)
- GitHub Change Approval/GitOps Control → [agent_06_02_tool-execution-and-approval-approval.md](agent_06_02_tool-execution-and-approval-approval.md)

## Purpose

Documents the responsibility division of `ToolExecutor`, design decisions for parallel/sequential execution, and DAG scheduling.

## Design Intent

### ToolExecutor Responsibility Division

Dispatch path of `ToolExecutor.execute(tool_name, args)` (single path, no fallback chain):
1. MCP server dispatch via `ToolRouteResolver.resolve()` → `McpServerHealthRegistry` → `LifecycleProtocol.ensure_ready()` → `HttpTransport`

### Parallel vs Sequential Execution

`execute_all_tool_calls()` always delegates to a single execution path (`agent/tool_runner.py::_execute_with_dag()`). `ctx.cfg.tool.serial_tool_calls` does not select an engine; it is passed as the `force_serial` input to `agent/tool_scheduler.py::build_execution_groups()`, so `True` yields individual serial phases in calling order and `False` uses phase construction plus the conflict graph.

### DAG Tool Scheduler Design Decisions

#### Rules (Traverse calls in input order to construct phases)

1. **`requires_serial=True`** — An in-place barrier. Closes all currently accumulated phases, issues a single serial phase at the original position of the current call, and starts a new phase for subsequent calls (does not pull up to the start of the batch).
2. **Calls with overlapping `resource_scopes` (where at least one is `is_write=True`)** — Grouped as connected components within the same phase, and serialization occurs within that group (in addition to exact matches, filesystem scopes are considered overlapping if they have ancestor/descendant relationships. See `shared/resource_scope.py::_scopes_conflict()`).
3. **`resource_scopes` is empty AND `is_write=True`** — Treated as a synthetic scope `("global:write",)` and joins the same conflict graph as Rule 2. Non-scoped writes also detect conflicts and are serialized (unless they do not conflict with other calls, in which case they are pooled into a normal parallel execution group).
4. **Calls not matching rules 1–3 within the same phase** — Pooled into a single parallel execution group.
5. **`force_serial=True`** (supplied from `ctx.cfg.tool.serial_tool_calls`) — Bypasses all the above and generates individual serial phases in calling order.

Grouping is performed by `agent/tool_scheduler.py::build_execution_groups()` using `call_id` as the key for each `ToolSpec` (constructed per call via `agent/tool_runner.py::_execute_with_dag()`'s `RuntimeToolRegistry.tool_spec_for_call()`) — not on a per-tool-name basis. Even different calls to the same tool name can be executed in parallel within the same batch if their `resource_scopes` do not overlap. As defense-in-depth behind the preparation duplicate-id check, `build_execution_groups()` raises `DuplicateToolCallIdError` when the same `call_id` appears more than once among the raw calls it walks, instead of resolving the duplicates to a single `ToolSpec`.

#### Execution Order

`build_execution_groups()` returns an execution plan of batches plus serialization events. Batches run sequentially; groups within a batch run in parallel, and calls within a `sequential` group run in order.

### Argument Validation

Argument parsing, resolution, and validation are performed collectively in a dedicated preparation phase before the approval phase (via `agent/tool_preparation.py::prepare_tool_calls()` within `execute_all_tool_calls()` before `_run_approval_gate()`).

For each call, the following steps are performed in order; failure in any step results in a fail-closed outcome (no `PreparedToolCall` is created, preventing it from reaching approval, scheduling, or execution, and returning a composite error immediately):
- Existence check for `id`/`function.name`
- JSON parsing of `arguments` (once only) and dict type check
- Resolution via `RuntimeToolRegistry` — rejected without fallback if disconnected or if the target tool is unregistered
- For registered tools: schema validation via `agent/tool_arg_validator.py::validate_tool_arguments()` + custom hooks
- Metadata construction via `RuntimeToolRegistry.tool_spec_for_call()`
- Uniqueness of `id` across the batch (post-pass over the prepared calls): a call id appearing more than once in one round rejects every occurrence before the approval gate with failure kind `duplicate_id` (`agent/tool_preparation.py::_move_duplicate_ids()`) — each rejected occurrence is answered with its own tool row carrying the rejection reason

Only calls that pass the preparation phase are passed to approval, execution, and scheduling as a `PreparedToolCall` (`call_id`/`name`/`args`/`spec`/`original_call`). `execute_one_tool_call()` and `_execute_with_dag()` only reference the `PreparedToolCall.spec` (resolved during the preparation phase) and do not perform their own argument validation or registry lookups.

A preparation rejection is answered, not fatal: the rejected call contributes one `tool` message at its batch position carrying the rejection reason (a missing or empty `id` is answered with `tool_call_id == ""`), and the round completes for the remaining calls. A malformed provider tool call never aborts a turn.

### Result Reflection in History

Uses verified methods via `ConversationState.append_message()` / `extend_messages()`.

A round answers every tool call the assistant message declared: when `execute_all_tool_calls()` ends normally, or by raising any exception other than cancellation, history and the saved batch hold exactly one `role='tool'` row per declared call, in the original call order. A cancelled round (`asyncio.CancelledError`) is the one exception to that invariant: completion is skipped, no row is synthesized, and the cancellation propagates unchanged. A repeated id is answered by one rejection row per occurrence (see Argument Validation), and a synthesized row is added only for a declared id that has no answer yet. A call the round did not complete is answered by a synthesized row whose text reflects the stop reason and that call's dispatch state (`ToolCallStopReason`): a loop-guard stop, and an incomplete round where the call had never been dispatched, get a not-executed text — such a call provably never reached the transport; a call whose request had already been dispatched when the round stopped gets an outcome-unknown text instead, because its server-side execution is not observable from the agent side: the call may have run, so the row tells the LLM to verify before repeating it. The dispatched case mirrors the transport's fail-closed write precedent (ADR-004, [Platform Environment Failure Handling Policy](../10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md)): once a request may have reached the server, "did not execute" is no longer an assertable fact. A synthesized row changes neither `ctx.stats` nor `out_failed_keys`, and it is never fed to the empty-result guard. The in-flight (outcome-unknown) wording is part of the stop-reason vocabulary and is reachable only when a `BaseException` other than `CancelledError` ends the round while ids that entered the dispatch path have no result yet; no `ToolCallStopReason` member is added or removed. The exception that ended a failing round still propagates unchanged.

### Tool Call State Recording

Every dispatched call writes one `tool_call_state` row (see [MCP Dedup and Execution Snapshot](../41_db/db_09_mcp_dedup_and_execution_snapshot.md)) in the workflow DB: `pending` before the executor runs, finalized to `completed` (success) or `failed` (captured execution failure) once the result row exists. A call aborted by a `BaseException` (e.g. cancellation) never reaches the finalize step, so its row stays at the last state it recorded: `pending` or `dispatch_starting` (the request never reached the wire, so the call is replayable as `interrupted`), or `dispatched` or `response_received` (the outcome is unknown). Stale rows of both groups are classified workflow-side (`classify_stale_pending`) across every task of the session and surfaced to the next turn (`build_turn_control_message`); a row of another task that has already ended is classified at turn entry, without waiting for `pending_timeout_minutes` — that consumption is owned by the workflow, not the tool runner. The stale row and the dispatched-case outcome-unknown synthesized row, which exists only when a non-cancellation exception ends the round, are independent accounts of the same in-flight call: the workflow consumes the stale row, the history row keeps the human/LLM-facing text.

The row key is the logical call id generated by `scripts/agent/tool_preparation.py::_new_logical_call_id` and read by `scripts/agent/tool_call_identity.py::_logical_call_id` from the prepared call's execution context (`context.call_id`) — the same uuid7 the MCP transport sends as the `X-Idempotency-Key` header for the same call. Nothing is derived: one id per logical call flows into both layers. The recorded `retry_class` comes from the registered tool's declared `retry_policy` (`shared/tool_metadata.RetryPolicy`, the sole authority); `RETRYABLE_TOOLS` in `shared/tool_constants.py` is reference data only, drift-checked against the declarations in tests, and there is no dispatcher-side `[retry_class]` config mirror. Recording is fail-closed for side-effecting calls: a missing logical call id, an unwired recorder or task, or a recorder write failure raises `IntentRecordUnavailableError` and the call is never dispatched. Read-only calls keep the logged best-effort path, and a flow with no recorder wired (everything outside an active workflow turn) skips the step entirely. The recorder is the `WorkflowEngineAdapter`'s own state store, injected per turn via `AgentContext.workflow.tool_call_recorder` and cleared on every turn exit route.

Recovery of an interrupted call is Agent-managed. At turn entry the persisted `interrupted` rows for the current session (the current task's rows only when its `session_id` is empty) are read from the store, and a reissued call is matched against them by tool name plus the canonical argument hash recorded on the row. Each directive is consumed at most once, and consumption is recorded by the row leaving the replayable states, so a call that has already been answered produces no directive. A reissued call keeps its original key, and its row moves to the task that reissued it. After a turn that completes, an offered row still `interrupted` moves to `reconciliation_required` and is not offered again; after a halted, failed, or cancelled turn it is offered again. A match that is not unique — more than one row for the same tool and hash — is rejected at preparation rather than resolved by picking one, so an ambiguous reissue never reaches dispatch. The control text `build_turn_control_message` builds names only the tool name and the canonical argument hash: the logical call id stays Agent-side, so the LLM cannot copy or alter an identity value, and a matched reissue carries the id the row was written with.

### Dynamic Availability Hints and the Unavailable-Repeat Bound

A tool result from MCP transport that signals server unavailability may carry a dynamic availability hint: a normalized reason code, the circuit breaker state, and an optional retry-after time in seconds (the same vocabulary as [Health Reasons and Error Kinds](../22_mcp/mcp_06_10_health-reasons-and-error-kinds.md)). The hint is advisory metadata, never a routing input: it changes neither tool registration nor LLM tool visibility nor static availability, and it never changes the tool definitions presented to the LLM (ADR-003 Decision 17). The hint is constructed only from runtime health state; server-supplied free text is not part of the bounded-hint signal.

Repeated selection of tools returning the same server-unavailable hint within one turn is bounded by its own configuration (`tool_unavailable_repeat_max_repeats`), independent of `tool_empty_result_max_repeats`; the bound is off when it is 0. At the bound the turn ends with an observable system hint. A result that does not carry a server-unavailable hint — including a successful call to that server — clears the accumulated count, so recovery requires no explicit removal.

## Responsibility Boundary

- **Source of Truth**: `shared/tool_executor.py`, `agent/tool_scheduler.py`, `agent/tool_preparation.py` (including preparation phase with argument validation/registry resolution)
- **Routing Authority**: `ToolRouteResolver.resolve()` ([04_mcp Routing Source of Truth](../22_mcp/mcp_03_01_dispatch-and-routing.md))

## Key Constraints

- `_execute_with_dag()` is the only execution path; `serial_tool_calls=True` only changes the scheduler input and never selects another engine.
- A trip of the empty-result guard observed while a round runs ends the remaining calls of the sequential group and the remaining batches of the plan; those ids are answered by synthesized rows, and the post-round check remains the only place that records the guard hint.
- Preparation phase is fail-closed: if any issue exists (missing id, invalid JSON, unregistered tool, registry disconnected, schema violation, metadata construction failure), it is rejected before reaching approval, execution, or scheduling.
- The `tool_call_state` row key written during execution is byte-identical to the transport-layer idempotency key: both read the same logical call id (`context.call_id`), so the producer row and the transport dedup layers represent one key per logical call.
- Tool-call state recording is fail-closed for side-effecting calls: `IntentRecordUnavailableError` blocks the dispatch when the durable intent row cannot be written. For read-only calls a recorder error is logged, not converted into a tool error, and an unwired recorder makes the step a no-op.

## Known Limitations

- Structurally invalid schemas from MCP servers may raise `jsonschema.SchemaError`, which `_check_type_validation()` does not catch.
- A result whose `tool_call_id` is empty can only be paired positionally: it is matched to the batch entry lacking an id in declared order.

## Keywords

- ToolExecutor
- parallel vs sequential execution
- DAG tool scheduler
- tool argument validation
- tool call preparation phase
- PreparedToolCall
- fail-closed
- validated history append/extend
- ExecutionPlan
- ScheduledGroup
- force_serial
- global:write scope
- dynamic availability hint
- unavailable-repeat bound
- retry_after
- tool_call_state
- idempotency_key
- retry_class
