## Goal
- Keep one copy of the best-effort diagnostic write and of the control-entry validation in `LLMTurnRunner`, and reduce `_span_ctx` to what production uses.

## Priority
Low

## Scope
- **In-Scope**: Add the two private helpers, use them at the five sites, drop the unused `_span_ctx` parameters, and retarget their tests.
- **Out-of-Scope**: Budget enforcement, loop guard logic, and `WorkflowEngine._span_ctx`.
- **Dependencies**: The budget gate extraction (replref005) and the budget-reason wiring (sessref008) edit the same module and run after this Plan. No open dependency precedes it.

## Background
Verification on 2026-12-23 confirmed three best-effort `to_thread` diagnostic writes, two `validate_message` blocks, and a production `_span_ctx` call that passes only the name.

## Problem
`_handle_llm_error` repeats the same save, catch, and warning three times; `_build_control_entry` and `_finalize_after_guard` each import and handle `validate_message` the same way; `_span_ctx` accepts six attributes no production caller passes.

## Reason for Change
The repetition hides what differs and makes the error path long.

## Implementation Intent
Refactor only: one helper for diagnostic writes, one for entry validation, and a name-only `_span_ctx`.

## Requirements
- `REQ-001`: One private coroutine runs a diagnostic writer in a worker thread and logs the same warning text, with its kind label, on failure; the three writes use it.
- `REQ-002`: One private method validates an ephemeral or control entry and logs the caller's rejection or exception message; both sites use it and keep their fallbacks.
- `REQ-003`: `_span_ctx` takes only the span name.
- `REQ-004`: Behavior, log messages, and fallbacks are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/llm_turn_runner.py` | Add `_save_diagnostic(kind, write, *args, **kwargs)` and `_entry_passes_validation(entry, rejected_msg, raised_msg)` (keeping the function-local import), replace the five blocks, and reduce `_span_ctx` to `name`. | The same blocks are copied and parameters are unused. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` / `AC-1`, `AC-2` | `scripts/agent/llm_turn_runner.py` `Failed to persist mid_turn_error diagnostic`, `Control message validation raised`, `def _span_ctx(`, `with self._span_ctx("final_answer"):` (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `tests/agent/test_llm_turn_runner.py` | Modify the span ownership cases to call `_span_ctx` with the name only and assert the recorded span without attributes. | They pass the removed parameters. | `REQ-003` / `AC-2` | `tests/agent/test_llm_turn_runner.py` `class TestLLMTurnRunnerSpanOwnership`, `runner._span_ctx("final_answer", task_id="t1", model_url="http://m")` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/workflow_engine.py` | Has its own `_span_ctx`, left unchanged. | `REQ-003` |
| `tests/agent/test_llm_partial_completion.py` | Exercises the partial-completion writes on the runner. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `rg -c "Failed to persist|validate_message\(" scripts/agent/llm_turn_runner.py` shows one warning format and one `validate_message` call.
- `AC-2` (`REQ-003`, `REQ-004`): The turn runner, executor, and partial-completion tests pass.

## Tests
- `REQ-001`, `REQ-002`, `REQ-004`: Existing error, guard, and control-message cases, including the `kind=` assertions and the `validate_message` patch.
- `REQ-003`: Updated span cases.

## Documentation Impact
N/A: private members only; the generated reference lists the class only.

## Assumptions
- The local import of `validate_message` stays inside the helper, so the existing patch of `agent.message_schema.validate_message` still applies.
- The overlap with the bulk-write removal Plan (sessref003) on the test module is compatible: it deletes one mock line.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/llm_turn_runner.py` | Modify | Low | 4 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/test_llm_turn_runner.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: the Issue's review finding changes more than the two helpers' call sites and two later Plans build on this module.
- The warning is formatted with the kind twice, so the rendered text equals today's.
- The validation helper receives the two message formats because the two sites word them differently and the Issue requires the labels kept.
- Consumer scan by `rg`: `_span_ctx` of the runner is used by the runner and its tests only.
- Module size: the runner shrinks (23050 B against the 32768 B gate).

## Implementation steps
1. **Phase 1: Refactor**
   - [ ] Replace the blocks and the signature (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; `scripts/agent/llm_turn_runner.py`)
2. **Phase 2: Tests**
   - [ ] Update the span cases (`REQ-003`; `tests/agent/test_llm_turn_runner.py`)
3. **Phase 3: Verification**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`, and deploying is the user's decision after commit and push (`REQ-004`; `scripts/agent/llm_turn_runner.py`)

### Release units
**Unit**: span-signature | **Phases**: 1, 2 | **Reason**: the existing span cases pass the removed parameters

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/llm_turn_runner.py` | Unit | `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/test_llm_partial_completion.py` | All pass | 86 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A log message changes and hides a kind label. → **Mitigation**: Keep the format strings; the existing `caplog` assertions check `kind=`.
- **Risk**: A caller other than tests passes span attributes. → **Mitigation**: `rg` shows the single production call; `mypy` covers the rest.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helpers and reduce _span_ctx | Completed | — | 20261223-123359 |  |
| 2 | Update the span cases | Completed | — | 20261223-123359 |  |
| 3 | Run validation and deployment check | Completed | — | 20261223-123359 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093842_01_scripts_agent_llm_turn_runner.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002438_replref004_llm-runner-repeated-blocks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-015409
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/llm_turn_runner.py`, `tests/agent/test_llm_turn_runner.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/agent/llm_turn_runner.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `scripts/agent/llm_turn_runner.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `scripts/agent/llm_turn_runner.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-004 | Issue Constraints | `scripts/agent/llm_turn_runner.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-003 | Issue Required Changes | `tests/agent/test_llm_turn_runner.py` | 2 | AC-2 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093842 -->
