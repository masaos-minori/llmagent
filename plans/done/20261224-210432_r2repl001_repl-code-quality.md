## Goal
- REPL and turn execution code is split into smaller functions and uses Python idiom, unchanged in behavior.

## Priority
Medium

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: none.
- **Dependencies**: N/A: none

## Background
Sites were measured with ruff and an AST line count; see the source Issue.

## Problem
Long functions, idiom gaps, and dropped exception causes listed in the source Issue.

## Reason for Change
The owner asked to split long functions, apply Python idiom and type hints, make error handling explicit, and merge small files.

## Implementation Intent
Extract private helpers, chain causes, apply idiom, name constants; keep behavior.

## Requirements
- `REQ-001`: Each listed site is resolved or recorded as intentionally unchanged, with no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/audit_event_emitter.py` | Refactor audit_event_emitter.py | Annotate the `llm` parameter as `object`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/llm_turn_runner.py` | Refactor llm_turn_runner.py | Extract the tool-round handling from `run` and annotate the stream results as `LLMResponse`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/mode_classification.py` | Refactor mode_classification.py | Merge the nested condition. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/orchestrator.py` | Refactor orchestrator.py | Extract the workflow engine construction from `__init__`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/output_port.py` | Refactor output_port.py | Use `Path.write_text`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/repl_input_loop.py` | Refactor repl_input_loop.py | Extract the per-line processing from `_repl_loop`. Use `contextlib.suppress`; return the `/exit` comparison directly. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/repository_context/loader.py` | Refactor loader.py | Use `extend` with a generator. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/stdin_reader.py` | Refactor stdin_reader.py | Use `contextlib.suppress`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/turn_result.py` | Refactor turn_result.py | Use `extend` with generators. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Refactor workflow_engine_adapter.py | Move the stage callbacks and task start out of `execute_turn`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/audit_event_emitter.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests/agent` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests/agent`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/audit_event_emitter.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/llm_turn_runner.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/mode_classification.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/orchestrator.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/output_port.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/repl_input_loop.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/repository_context/loader.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/stdin_reader.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/turn_result.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/workflow_engine_adapter.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: none.

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor audit_event_emitter.py (`scripts/agent/audit_event_emitter.py`; REQ-001)
   - [x] Refactor llm_turn_runner.py (`scripts/agent/llm_turn_runner.py`; REQ-001)
   - [x] Refactor mode_classification.py (`scripts/agent/mode_classification.py`; REQ-001)
   - [x] Refactor orchestrator.py (`scripts/agent/orchestrator.py`; REQ-001)
   - [x] Refactor output_port.py (`scripts/agent/output_port.py`; REQ-001)
   - [x] Refactor repl_input_loop.py (`scripts/agent/repl_input_loop.py`; REQ-001)
   - [x] Refactor loader.py (`scripts/agent/repository_context/loader.py`; REQ-001)
   - [x] Refactor stdin_reader.py (`scripts/agent/stdin_reader.py`; REQ-001)
   - [x] Refactor turn_result.py (`scripts/agent/turn_result.py`; REQ-001)
   - [x] Refactor workflow_engine_adapter.py (`scripts/agent/workflow_engine_adapter.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/agent -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD fb87250b3 |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A refactor changes behavior → **Mitigation**: keep messages, exception types, and ordering; run the existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refactor | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Deployment and verification | Completed | 2026-12-24 | 2026-12-24 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261224-210433_01_scripts_agent_audit_event_emitter.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210433_02_scripts_agent_llm_turn_runner.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210433_03_scripts_agent_mode_classification.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210433_04_scripts_agent_orchestrator.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210433_05_scripts_agent_output_port.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210433_06_scripts_agent_repl_input_loop.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210433_07_scripts_agent_repository_context_loader.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210433_08_scripts_agent_stdin_reader.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210433_09_scripts_agent_turn_result.py.md | 1 | Procedure | Completed | — | — |
| 20261224-210433_10_scripts_agent_workflow_engine_adapter.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205519_r2repl001_repl-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-210432
- **Evidence revision**: fb87250b3e514dd4ab7751a9de2abe7707bad9a9
- **Related target files**: `scripts/agent/audit_event_emitter.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/mode_classification.py`, `scripts/agent/orchestrator.py`, `scripts/agent/output_port.py`, `scripts/agent/repl_input_loop.py`, `scripts/agent/repository_context/loader.py`, `scripts/agent/stdin_reader.py`, `scripts/agent/turn_result.py`, `scripts/agent/workflow_engine_adapter.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/audit_event_emitter.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/llm_turn_runner.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/mode_classification.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/orchestrator.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/output_port.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/repl_input_loop.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/repository_context/loader.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/stdin_reader.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/turn_result.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/workflow_engine_adapter.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-210433 -->
