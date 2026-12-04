## Goal
- Create the data-only budget model: the category definitions, the deterministic reduction order, the protected set, and the fail-closed evaluation that returns aggregate counts only (`REQ-001` define the budget categories, `REQ-002` define the reduction order and protected set, `REQ-003` define the fail-closed conditions, `REQ-010` keep diagnostics aggregate-only).

## Scope
**Release unit**: Contract and enforcement

- In scope: `scripts/agent/context_budget.py` (new) only.

## Assumptions
- The final category set is the plan's list (System, Developer, current user input, tool schemas, tool results, Repository Context, Episodic Memory, conversation history, response reserve, safety margin); the maintainer has not confirmed it as a contract (UNK-01). Needs confirmation, non-blocking: this module is where the confirmed set is recorded.
- The model is data-only, so no field may hold a content string; the protected and prohibited sets are enforced by that shape (plan Assumptions).
- The module does not read configuration and does not call the tokenizer: it takes effective values and per-category counts as arguments, so the enforcement point (row 10) and the display view (row 17) are its only readers.

## Design decisions
- New module rather than growth in `scripts/agent/context.py` (21,082 B, display-oriented) or a place in `scripts/shared/` (rejected: `shared` is a leaf layer and must not know agent categories; `agent → shared` is the permitted direction).
- Public API: `evaluate_budget` (new) taking the effective window, reserve, margin and the per-category counts, and returning a frozen `BudgetResult` (new) with the per-stage reductions and the reason codes the diagnostics display.
- The reduction order is expressed as data (a tuple of `ReductionStage` (new) entries in plan order: low-ranked Episodic Memory, low-ranked Repository Context, old conversation history, non-required tool result details), so both the enforcement point and `/debug verbose` read the same order.

## Alternatives considered
- Adding the model to `scripts/agent/context.py`: rejected by the module-size gate and by the display responsibility of that file.
- Representing the protected set as a boolean flag per message: rejected, the model carries counts only and cannot see message content.

## Implementation
### Target file
`scripts/agent/context_budget.py` (created by this procedure)

### Procedure
1. Define `BudgetCategory` (new) as a frozen dataclass holding one aggregate count, and `BudgetCounts` (new) as the frozen mapping of the plan's categories to counts. Verified against source: the plan's categories have no numeric payload, only identity, so `BudgetCategory` is a `StrEnum` of the ten names and `BudgetCounts` is the frozen dataclass that holds the counts; the frozen shape is kept on `BudgetCounts`, `ReductionStage`, `StageReduction` and `BudgetResult`. `BudgetCounts` also carries `mandatory_parts`, the protected sub-count the caller supplies, because REQ-002 protects only the mandatory canonical part of Repository Context and a counts-only model cannot see which entries are mandatory.
2. Define the protected set as a constant tuple of category names that no stage may reduce.
3. Define `ReductionStage` (new) with the stage name and its category, in the plan's order, and the deterministic order as module-level data.
4. Define `BudgetResult` (new) as a frozen dataclass with the effective window, the effective limit, the per-category counts, the reductions applied per stage, and the reason codes; no content field.
5. Define `evaluate_budget` (new): sum the mandatory categories, subtract the protected total from the window, and either return the reductions needed per stage or report the irreducible-overflow condition with the reason code.
6. Define the fail-closed reason codes as constants: irreducible mandatory overflow, tokenizer failure, model-limit failure, inconsistent calculation.

### Method
- Add only `agent`-layer imports (`shared.types` and the standard library); do not import `agent.history`, `agent.memory`, or `agent.repository_context`, so no new import edge is created (`lint-imports` contracts must stay KEPT, and `tests/agent/repository_context/test_selector.py` pins that module's import list).
- Keep the file well under the 32,768 B module-size gate.

### Details
- No string field may hold text from a category; reason codes are short constants, not excerpts.
- The evaluation must be pure: same input, same result, so the retry-recalculation test in row 10 can assert determinism.
- Verified during implementation and added: the fail-closed checks run in the order tokenizer failure, model-limit failure, inconsistent calculation, then the reduction evaluation, so a decision is never made on an untrusted count. An unresolved window (the `None` automatic-value marker from row 1) is reported as `model_limit_failure`, because there is no ceiling to enforce and the model must not invent one. `evaluate_budget` is keyword-only; a fail-closed result carries no reductions.
- A category count reported for the response reserve or the safety margin is an inconsistent calculation: the effective limit already accounts for them, so counting them as content would double-count.

## Compatibility considerations
- No existing caller changes; the new readers are row 10 (`scripts/agent/llm_turn_runner.py`), row 17 (`scripts/agent/services/context_view.py`) and the command rows that display the reason codes.

## Security considerations
- The aggregate-only shape is the control for REQ-010: repository text, Episodic contents, secrets, personal data and raw tool results cannot enter a dataclass that has no content field.

## Rollback considerations
- Delete the new file and the test module together; the readers are separate rows, so rollback is a single commit revert.

## Validation plan
- `uv run pytest tests/agent/test_context_budget.py` (new, test work per plan Phase 6): one unit test per reduction stage asserting the order and that protected categories are never reduced; the mandatory-overflow test asserting the fail-closed outcome when the protected categories alone exceed the window; the assertion that the model exposes no content field (plan Tests).
- `uv run python tools/check_module_size.py` reports the new file inside the gate; `lint-imports` stays KEPT.
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- The category set, the reduction order, the protected set and the fail-closed reason codes exist as data in one module, and `evaluate_budget` (new) returns aggregate counts and reason codes only.
- The stage tests and the mandatory-overflow test pass.

## Out of Scope
- Raising the typed error (row 8), the enforcement call (row 10), the display model and percentages (rows 16, 17), the command output (rows 20-22), the reduction behavior inside the memory, repository-context and history modules (rows 12-14), prose documentation of the categories (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `scripts/agent/context_budget.py` with the categories, order, protected set, result and evaluation | Completed | 20261204-123815 | 20261204-123815 | Category set unconfirmed (UNK-01) File: scripts/agent/context_budget.py (new, 11 KB). BudgetCategory is a StrEnum of the ten plan categories (identity data); BudgetCounts is the frozen mapping plus mandatory_parts for the partially protected Repository Context. Stage names, protected set, order and reason codes are module-level data. Category set still unconfirmed (UNK-01). |
| 2 | Add `tests/agent/test_context_budget.py` (new) with the stage and overflow tests | Completed | 20261204-123815 | 20261204-123815 | tests/agent/test_context_budget.py (new, 25 tests, contract marker): one case per stage asserting the order and that protected categories contribute nothing, the protected-total overflow case, the four fail-closed conditions, the no-content-field shape assertion, determinism. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261204-123822 | — | Fast gates pass (module size OK, lint-imports 10 kept, mypy, bandit, reference-table check after --manifests regenerated agent_api.yaml and the generated API doc for the new public symbols); targeted run 25 passed. --full not run per batch mode: one full-suite run at the end of the release unit. Release-unit close numbers: full suite 18065 passed, 6 skipped, 1 flaky failure outside this plan (tests/mcp_servers/test_mcp_dispatch_concurrency.py TestLeaseHeartbeat test_lease_renewed_while_the_handler_runs, passes on isolated and module re-run), diff coverage 100 percent over 319 diff lines against the 90 percent threshold. Fast gates pass on the target files. |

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
- **Requirement ID**: `REQ-001` (budget categories), `REQ-002` (reduction order and protected set), `REQ-003` (fail-closed conditions), `REQ-010` (aggregate-only diagnostics) / `AC-1`, `AC-3`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/context_budget.py`
