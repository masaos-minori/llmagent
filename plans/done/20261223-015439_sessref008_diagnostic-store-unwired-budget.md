## Goal
- Record a context-budget refusal in `session_diagnostics` through `DiagnosticStore.save_budget_reason`, and remove the unread `session_id` constructor parameter.

## Priority
Low

## Scope
- **In-Scope**: Call the writer at the two raising branches that have an evaluation result, off the event loop and failure-contained; remove `session_id` from the constructor; document the kind.
- **Out-of-Scope**: Encryption and retention of diagnostics, `fetch`, `/debug` output, the schema, and budget rules.
- **Dependencies**: Runs after the budget gate extraction (replref005), which moves the call site. The trimming-stage Plan (memref002) concerns the same budget path but edits other files.
  - **Depends on**: plans/20261223-015413_replref005_context-budget-gate-extraction.md | phase all | the enforcement point moves to the gate module

## Background
The budget plan (amem007 `REQ-009`, `REQ-010`) added the writer to persist budget reasons as aggregate content; the follow-up to call it was never filed. Verification confirmed no production caller.

## Problem
A budget fail-closed leaves no record in `session_diagnostics`, and the constructor's `session_id` parameter and attribute have no effect.

## Reason for Change
A required post-mortem record is missing.

## Implementation Intent
Wire the writer at the enforcement point (owner decision, see Design) and delete the unread attribute.

## Requirements
- `REQ-001`: When the evaluation fails closed or would need a reduction, one `budget_reason` row is written with the reason, per-category counts, and stage reductions before `ContextBudgetExceededError` is raised.
- `REQ-002`: The write runs off the event loop; a write failure logs a warning and the same typed error is raised.
- `REQ-003`: A missing `ctx.diagnostics` changes nothing, and a payload that fits writes no row.
- `REQ-004`: `DiagnosticStore` has no `session_id` parameter or attribute.
- `REQ-005`: The monitoring page lists the `budget_reason` kind.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/diagnostic_store.py` | Modify: delete the `session_id` constructor parameter, attribute, and its docstring sentences. | It is never read. | `REQ-004` / `AC-4` | `scripts/agent/diagnostic_store.py` `self.session_id = session_id` (checked in Step 2) | `tests/agent/test_regression_diagnostic_persist.py` | Verified |
| `scripts/agent/context_budget_gate.py` | Modify the gate module (new): add a private coroutine that calls `ctx.diagnostics.save_budget_reason` with `asyncio.to_thread` inside a warning-only failure boundary, and await it before each of the two raises that follow `evaluate_budget`. | No production caller records the evaluation. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | The module is created by the gate extraction Plan from `scripts/agent/llm_turn_runner.py` `if result.fail_closed:`, `raise ContextBudgetExceededError(`; `scripts/agent/diagnostic_store.py` `def save_budget_reason(` (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `tests/agent/test_llm_turn_runner.py` | Add cases for the recorded row, the failing write, the fitting payload, and the absent store. | No production-path test covers the record. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `tests/agent/test_llm_turn_runner.py` `class TestPayloadBudgetEnforcement`, `ctx = MagicMock()` in `_make_ctx` (checked in Step 2) | itself | Verified |
| `tests/agent/test_regression_diagnostic_persist.py` | Modify the constructions to drop the `session_id` argument; the `save` and `fetch` calls keep theirs. | They pass the removed parameter. | `REQ-004` / `AC-4` | `tests/agent/test_regression_diagnostic_persist.py` `store = DiagnosticStore(` followed by `session_id=1,` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Add a `budget_reason` row to the Diagnostic Kinds table. | The kind is not listed. | `REQ-005` / `AC-5` | `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` `### Diagnostic Kinds`, `| `partial_completion` |` (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context_budget.py` | `BudgetResult` carries the reason, counts, and reductions. | `REQ-001` |
| `tests/agent/test_diagnostic_store_security.py` | Covers the writer's filter, guard, and encryption. | `REQ-001` |
| `tests/agent/test_diagnostic_store.py` | Constructs the store without `session_id`; unchanged. | `REQ-004` |
| `plans/done/20261204-090845_amem007_context-budget-diagnostics.md` | `REQ-009`, `REQ-010`: the persistence requirement. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A refused payload through the stream path leaves exactly one writer call with the session id, reason, counts, and reductions; the would-need-reduction branch records `REASON_IRREDUCIBLE_OVERFLOW`.
- `AC-2` (`REQ-002`): With a writer that raises, the same `ContextBudgetExceededError` propagates and a warning is logged.
- `AC-3` (`REQ-003`): A fitting payload and a `None` store make no writer call.
- `AC-4` (`REQ-004`): `mypy` passes and the diagnostic store test modules pass.
- `AC-5` (`REQ-005`): The table has a `budget_reason` row naming the gate module and the doc gates pass.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`: New runner-level cases.
- `REQ-004`: Existing diagnostic store and security tests.
- `REQ-005`: Doc gates.

## Documentation Impact
Required: the Diagnostic Kinds table of `agent_10_05` (`REQ-005`).

## Assumptions
- The owner decision to wire was adopted under the standing instruction quoted in Design; it is not an individually given approval.
- A tokenizer failure or unresolved window raises before any evaluation result exists, so those paths write no row, as the Issue scopes the two branches.
- The counts are aggregate integers, so the sensitive-content guard of `save()` does not refuse them.
- The overlaps with the runner repeated-block (replref004), bulk-write removal (sessref003), and gate extraction Plans on the runner test module are compatible: new cases only.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/diagnostic_store.py` | Modify | Low | 3 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/context_budget_gate.py` | Modify | Low | N/A: no history | N/A: no history | not applicable (rsynced) |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_regression_diagnostic_persist.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: a constructor signature changes and more than three files.
- **Owner decision** (Issue Unresolved Question: wire, or drop the amem007 persistence requirement). Adopted under the owner's written instruction: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" This is not an individually given approval.
  - Wire: **chosen**. It meets a requirement of a done plan, needs one call and no schema change, and the Issue recommends it.
  - Drop the requirement and delete the writer: rejected. It removes the only post-mortem record of a refused turn, and the Issue says not to delete without an explicit owner decision.
- The call lives in the gate module, not the runner, so the runner helper for diagnostic writes is not reused across modules.
- No `/debug` row (removed by cmdrev001).
- Consumer scan: `DiagnosticStore(` in `scripts/` passes no `session_id`; only the regression test does. `session_transition.py`, `repl.py`, `orchestrator.py`: not affected.

## Implementation steps
1. **Phase 1: Store signature**
   - [ ] Delete `session_id` (`REQ-004`; `scripts/agent/diagnostic_store.py`)
2. **Phase 2: Recording**
   - [ ] Add the recorder and await it at both branches (`REQ-001`, `REQ-002`, `REQ-003`; `scripts/agent/context_budget_gate.py`)
3. **Phase 3: Tests**
   - [ ] Add the cases (`REQ-001`, `REQ-002`, `REQ-003`; `tests/agent/test_llm_turn_runner.py`)
   - [ ] Update the constructions (`REQ-004`; `tests/agent/test_regression_diagnostic_persist.py`)
4. **Phase 4: Documents**
   - [ ] Add the table row (`REQ-005`; `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`)
5. **Phase 5: Verification**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`, and deploying is the user's decision after commit and push (`REQ-001`; `scripts/agent/context_budget_gate.py`)

### Release units
**Unit**: store-signature | **Phases**: 1, 3 | **Reason**: the existing regression test passes the removed parameter

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Runner and diagnostic store | Unit | `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_diagnostic_store.py tests/agent/test_diagnostic_store_security.py tests/agent/test_regression_diagnostic_persist.py` | All pass | 157 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A storage failure replaces the budget error. → **Mitigation**: Warning-only boundary and a test with a raising writer.
- **Risk**: The write purges old rows inside `save()` and adds latency to a failing turn. → **Mitigation**: It runs in a worker thread and only on refusal.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the unread parameter | Completed | — | 20261223-123716 |  |
| 2 | Record the refusal at the gate | Completed | — | 20261223-123716 |  |
| 3 | Add and update tests | Completed | — | 20261223-123716 |  |
| 4 | Document the kind | Completed | — | 20261223-123716 |  |
| 5 | Run validation and deployment check | Completed | — | 20261223-123716 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-123447_1_scripts_agent_diagnostic_store.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-123447_2_scripts_agent_context_budget_gate.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261223-123447_5_docs_23_agent_agent_10_05_operations-and-observability-monitoring.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003107_sessref008_diagnostic-store-unwired-budget.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-015439
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/diagnostic_store.py`, `scripts/agent/context_budget_gate.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_regression_diagnostic_persist.py`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Issue Required Changes | `scripts/agent/diagnostic_store.py` | 1 | AC-4 | `tests/agent/test_regression_diagnostic_persist.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/agent/context_budget_gate.py` | 2, 5 | AC-1, AC-2, AC-3 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-002 | Issue Constraints | `scripts/agent/context_budget_gate.py` | 2, 5 | AC-1, AC-2, AC-3 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `scripts/agent/context_budget_gate.py` | 2, 5 | AC-1, AC-2, AC-3 | `tests/agent/test_llm_turn_runner.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes | `tests/agent/test_llm_turn_runner.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-002 | Issue Constraints | `tests/agent/test_llm_turn_runner.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `tests/agent/test_llm_turn_runner.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/test_llm_turn_runner.py` | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes | `tests/agent/test_regression_diagnostic_persist.py` | 3 | AC-4 | `tests/agent/test_regression_diagnostic_persist.py` | Explicit in issue |
| REQ-005 | Issue Documentation Impact | `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | 4 | AC-5 | doc gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-123447 -->
