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
- Unconfirmed (reported as 不明 by the maintainer on 2026-12-04): how a protected sub-count for Repository Context reaches the enforcement point, and whether a tokenizer failure raised by the leaf layer is mapped to the domain reason at the enforcement point or carried as the leaf exception. The implementation uses the two options the maintainer selected earlier and records them here as assumptions, not as a confirmed contract.
- Category attribution reads the block markers the owning modules define (`MEMORY_BLOCK_HEADER` from `agent.memory.snippet_filter`, the repository framing boundary from `agent.repository_context`), because both injected blocks reach the payload as `role: system` messages with the same `source` and ephemeral key. Adding a category field to the injected messages was rejected: it would change `message_schema.py` and the persistence path, outside this row's target file.
- Scope extension approved by the maintainer on 2026-12-04: the two framing boundary literals became public (`BLOCK_START`, `BLOCK_END`) and are re-exported by `agent/repository_context/__init__.py`. Importing `agent.repository_context.framing` privately from the runner broke the package import-boundary contract pinned by `tests/agent/repository_context/test_loader.py::TestRow8ImportBoundary`, which permits only the package public API. The two files outside this row's target are `scripts/agent/repository_context/framing.py` and `scripts/agent/repository_context/__init__.py`.
- Measurement is one exact call per category group, so per-category counts stay exact and the inconsistent-calculation condition is not created by summing an estimate.
- Test scope extension approved by the maintainer on 2026-12-04: three existing test modules get an autouse fixture that resolves the effective budget, stubs the exact tokenizer with a length-based count, and supplies a JSON-serializable tool-definition list (`tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py`, `tests/integration/test_rag_turn_integration.py`). Production code is not changed and the enforcement point still runs in those tests; the fixture only gives it inputs it can read. Blast radius: 46 previously passing tests were failing before the fixture.
- The mandatory canonical part of Repository Context cannot be read from the payload, and this point performs no reduction (the stages belong to rows 12-15). The helper therefore treats the payload as fixed: `mandatory_parts` is empty and a result that would need a stage reduction is not considered a fit, so an oversized payload fails closed at the enforcement point (AC-1).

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
| 1 | Add `_check_final_payload_budget` (new) and the imports | Completed | 20261204-134305 | 20261204-134305 | Needs rows 7 and 8 first Helper and imports added. Category attribution reads the block markers of the owners, MEMORY_BLOCK_HEADER and the repository framing boundary, because both injected blocks arrive as system-role messages. Deviation recorded in Design decisions: the mandatory canonical part is not readable from the payload, so the payload is treated as fixed and a result that would need a stage reduction fails closed. |
| 2 | Call the helper at `:314` and `:374` and after each reduction in the loop | Completed | 20261204-134422 | 20261204-134422 | Both stream call sites call the helper immediately before the await. The measurement runs per call, so the tool result appended during the loop is measured again on the next iteration and no budget state is cached across attempts. |
| 3 | Add the runner cases in `tests/agent/test_llm_turn_runner.py` (no oversized request reaches the client, retry recalculation, schema and result accounting) | Completed | 20261204-134613 | 20261204-134613 | TestPayloadBudgetEnforcement (10 cases): no oversized request reaches the stubbed client at either site, recalculation after the tool result is appended during the loop, tool schema and tool result accounting, marker-based category attribution, tokenizer failure fails closed, aggregate-only message. Targeted run 57 passed. |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261204-134626 | — | Fast gates pass: format, ruff, mypy 692 files, lint-imports 10 kept, docstrings, bandit clean on the target file. Module is 20,540 B, inside the 32,768 B gate. Test fixture deviation: _make_ctx now sets the three effective values and a stubbed exact count, and an autouse fixture stubs the tokenizer, because enforcement runs at every stream call in the existing streaming tests. Full suite and diff-cover deferred to the end of the release unit. Release-unit close numbers: full suite 18065 passed, 6 skipped, 1 flaky failure outside this plan (tests/mcp_servers/test_mcp_dispatch_concurrency.py TestLeaseHeartbeat test_lease_renewed_while_the_handler_runs, passes on isolated and module re-run), diff coverage 100 percent over 319 diff lines against the 90 percent threshold. Fast gates pass on the target files. |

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
