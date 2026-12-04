## Goal
- Be the single enforcement point: recalculate the final payload immediately before each `llm.stream()` call and raise the typed error when it does not fit, recalculating after each reduction and on retry (`REQ-006` enforcement, `REQ-007` single point / `AC-1`).

## Scope
**Release unit**: Contract and enforcement

- In scope: `scripts/agent/llm_turn_runner.py` only.

## Assumptions
- The two call sites are `scripts/agent/llm_turn_runner.py:314` (`_stream_llm_final_answer()`, `:310`) and `:374` (`_stream_llm()`, `:354`); both must pass through one helper so there is a single enforcement point.
- Recalculation on retry means no cached budget state survives an attempt (plan Assumptions); no retry is added here (`REQ-008`).
- The per-category counts come from the model in `scripts/agent/context_budget.py` (row 7); this module supplies the outgoing message list and the exact token count, and adds no content field.

## Design decisions
- One helper, `_check_final_payload_budget` (new), called at both sites immediately before the await, so the enforcement decision has one owner and the executor stays the mapping owner (row 9).
- Import `agent.context_budget` inside the `agent` layer and `shared.token_counter` for the exact count; both directions are permitted by `.importlinter` (plan Import contract).
- The exact-tokenizer outcome is consumed as a distinct failure (row 11), so the helper does not accept an estimated count for a budget decision.

## Alternatives considered
- Enforcing inside `scripts/agent/history.py`: rejected, that module reduces only the history category and cannot see tool schemas or tool results.
- Enforcing in `scripts/agent/llm_turn_executor.py`: rejected, the executor returns the result shape and does not build the outgoing payload; the plan names the runner as the enforcement point.

## Implementation
### Target file
`scripts/agent/llm_turn_runner.py`

### Procedure
1. Add `_check_final_payload_budget` (new): take the message list about to be sent, compute the per-category counts, call `evaluate_budget` (new) with the effective window, reserve and margin from `ctx.cfg.llm`, and raise `ContextBudgetExceededError` (new) when the payload does not fit after the reduction stages are applied.
2. Call it at both `llm.stream()` sites (`:314` and `:374`) immediately before the await.
3. Call it again after each reduction result is applied in the turn loop, so post-reduction counts feed the decision rather than a count captured earlier in the attempt.

### Method
- Add the helper and the two call sites; do not change the streaming, span, or compensation behavior, and do not add a fallback that sends an oversized payload.

### Details
- Tool schemas and tool results are counted from the payload the module already assembles (`REQ-006`); the guard's hint text is not content for the decision.
- Keep the module inside the 32,768 B gate (15,550 B at HEAD).

## Compatibility considerations
- `tests/agent/workflow/test_no_workflow_bypass.py` pins `execute_all_tool_calls` to this module; enforcement inside the runner creates no call path outside the engine (plan Consumer scan).
- The runner's existing return of `TurnResult` for transport errors is unchanged; the new raise is a distinct outcome mapped by row 9.

## Security considerations
- The raised error carries aggregate metadata only (row 8), so nothing from the payload text enters logs or diagnostics here (REQ-010).

## Rollback considerations
- Revert the commit together with rows 7, 8 and 9 (one release unit).

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_runner.py` — the test proving no oversized request reaches the LLM client with the client stubbed at the `stream()` boundary, the retry-recalculation test asserting no cached budget state across attempts, and the tool schema and tool result accounting test (plan Tests, `REQ-007` / `AC-1`).
- `uv run python tools/check_module_size.py` reports the file inside the gate; `lint-imports` stays KEPT.
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- Both `llm.stream()` call sites are guarded by the single helper, and an oversized payload raises the typed error before any request is sent.
- A reduction inside an attempt changes the decision input for the next call, and no oversized request reaches the stubbed client in the test.

## Out of Scope
- The budget model and its order (row 7), the exception definition (row 8), the mapping to the turn result (row 9), the tokenizer outcome (row 11), the reduction stages in the memory, selector and history modules (rows 12-15), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_check_final_payload_budget` (new) and the imports | Pending | — | — | Needs rows 7 and 8 first |
| 2 | Call the helper at `:314` and `:374` and after each reduction in the loop | Pending | — | — | |
| 3 | Add the runner cases in `tests/agent/test_llm_turn_runner.py` (no oversized request reaches the client, retry recalculation, schema and result accounting) | Pending | — | — | |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-006` (final-payload token calculation), `REQ-007` (single enforcement point before `llm.stream()`, recalculation on retry), `REQ-008` (no model-switching fallback) / `AC-1`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/llm_turn_runner.py`
