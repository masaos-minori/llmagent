## Goal
- Define the production agent log path once as `AGENT_LOG_PATH` in `scripts/shared/logger.py` and use it at the six startup-path `Logger(__name__, ...)` construction sites, so the startup path no longer repeats the `"/opt/llm/logs/agent.log"` literal.

## Priority
Low

## Scope
- **In-Scope**: the constant in `scripts/shared/logger.py`; the six construction sites `scripts/agent/startup.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/startup_validation.py`, `scripts/agent/startup_component_init.py`, `scripts/agent/startup_reporter.py`, `scripts/agent/shared/retry_helper.py`; one test locking the constant's value.
- **Out-of-Scope**: the runtime-path modules that repeat the literal (`scripts/agent/bg_task_monitor.py`, `scripts/agent/orchestrator.py`, `scripts/agent/services/mcp_health.py`, `scripts/agent/services/routing_drift.py`, `scripts/agent/services/workflow_schema.py`, `scripts/agent/services/tool_validation.py`); the production log location; the two docstring example lines of `scripts/shared/logger.py`; relaxing the "entry-point scripts only" contract of `shared.logger`; handler setup, levels, redaction; moving any logger construction between module and method level.
- **Dependencies**: Land after the dead-validation Plan (startuprev004), so `scripts/agent/startup_validation.py` already has one module-level construction. Land after the `StartupInterrupted` relocation Plan (startuprev001) as well, since it rewrites the imports of `scripts/agent/shared/retry_helper.py` and `scripts/agent/startup_mcp_starter.py` (found in Step 3, not in the Issue).
  - **Depends on**: plans/20261214-174617_startuprev004_remove-dead-startup-validation.md | phase all | the construction in `startup_validation.py` moves to module level first
  - **Depends on**: plans/20261214-174430_startuprev001_remove-startup-circular-import.md | phase all | rewrites the import blocks of `retry_helper.py` and `startup_mcp_starter.py`

## Background
`scripts/shared/logger.py` owns the path relativization (`_PRODUCTION_LOG_PREFIX = "/opt/llm/logs/"`, `:49`; the `LLMAGENT_LOG_DIR` redirect at `:53-62`), but every consumer passes its own copy of the literal.

## Problem
Step 3 (`rg -F '"/opt/llm/logs/agent.log"' scripts`) confirmed 13 occurrences: 12 `Logger(...)` calls under `scripts/agent/` (six startup-path: `startup.py:39`, `startup_mcp_starter.py:41`, `startup_validation.py:245`, `startup_component_init.py:27`, `startup_reporter.py:22`, `shared/retry_helper.py:43`; six runtime-path, out of scope) plus one docstring example at `shared/logger.py:13`. Step 2 corrections to the Issue: (a) its Acceptance Criterion 2 ("the literal appears once in the repository source") cannot hold while the six runtime-path copies stay out of scope; the Plan states it as "zero copies in the six startup modules, and the remaining copies are exactly the six runtime modules, the constant, and the docstring examples". (b) Its Required Changes asks the constant to be used where the literal appears in `shared/logger.py`, but the only occurrence there is a docstring example, which cannot reference a constant; it stays. (c) Its AI Implementation Instruction says "five startup modules" while its list and Summary say six; six is correct.

## Reason for Change
One definition removes the drift risk for a path the operations documentation references (`rules/env.md:36`), and the startup modules are the densest cluster of copies.

## Implementation Intent
Add `AGENT_LOG_PATH = "/opt/llm/logs/agent.log"` next to `_PRODUCTION_LOG_PREFIX`, import it in the six modules (extending the existing `from shared.logger import Logger` line), and substitute only the path argument; construction scope (module or function level) stays as is.

## Requirements
- `REQ-001`: `scripts/shared/logger.py` exports `AGENT_LOG_PATH` equal to `"/opt/llm/logs/agent.log"` and under `_PRODUCTION_LOG_PREFIX`.
- `REQ-002`: The six startup-path modules pass `AGENT_LOG_PATH` and contain no copy of the literal; every construction site keeps its scope.
- `REQ-003`: Log routing is unchanged: the same path reaches `Logger`'s `LLMAGENT_LOG_DIR` relativization.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/logger.py` | Add the `AGENT_LOG_PATH` constant | `REQ-001` | `REQ-001`, `REQ-003` / AC-1, AC-3 | `_PRODUCTION_LOG_PREFIX` at `:49`; relativization `:53-62`; `shared` is a leaf layer (`.importlinter` `shared-is-leaf`) (checked in Step 3) | `tests/shared/test_logger.py` | Verified |
| `scripts/agent/startup.py` | Replace the literal in the `Logger(__name__, ...)` call with `AGENT_LOG_PATH` | `REQ-002` | `REQ-002` / AC-2 | Literal at `:39` (checked in Step 3) | `tests/shared/test_logger.py` | Verified |
| `scripts/agent/startup_mcp_starter.py` | Replace the literal in the `Logger(__name__, ...)` call with `AGENT_LOG_PATH` | `REQ-002` | `REQ-002` / AC-2 | Literal at `:41` (checked in Step 3) | `tests/shared/test_logger.py` | Verified |
| `scripts/agent/startup_validation.py` | Replace the literal in the `Logger(__name__, ...)` call with `AGENT_LOG_PATH` | `REQ-002` | `REQ-002` / AC-2 | Literal at `:245` (becomes module level after the sibling Plan) (checked in Step 3) | `tests/shared/test_logger.py` | Verified |
| `scripts/agent/startup_component_init.py` | Replace the literal in the `Logger(__name__, ...)` call with `AGENT_LOG_PATH` | `REQ-002` | `REQ-002` / AC-2 | Literal at `:27` (checked in Step 3) | `tests/shared/test_logger.py` | Verified |
| `scripts/agent/startup_reporter.py` | Replace the literal in the `Logger(__name__, ...)` call with `AGENT_LOG_PATH` | `REQ-002` | `REQ-002` / AC-2 | Literal at `:22` (checked in Step 3) | `tests/shared/test_logger.py` | Verified |
| `scripts/agent/shared/retry_helper.py` | Replace the literal in the `Logger(__name__, ...)` call with `AGENT_LOG_PATH` | `REQ-002` | `REQ-002` / AC-2 | Literal at `:43` (function-local, with a function-local `Logger` import that is extended) (checked in Step 3) | `tests/shared/test_logger.py` | Verified |
| `tests/shared/test_logger.py` | Add one test: `AGENT_LOG_PATH` equals the literal and starts with the production prefix | `REQ-001`, `REQ-003` | `REQ-001`, `REQ-003` / AC-1, AC-3 | Existing logger tests live here; no test mentions `agent.log` today (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/env.md` | States the production log path as an operational fact (`:36`); the constant must match | `REQ-001` |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | References the production log path; confirm it matches | `REQ-001` |
| `.importlinter` | `shared-is-leaf` forbids `shared` -> `agent`; the constant lives in `shared`, imported downward | `REQ-001` |
| `scripts/agent/orchestrator.py` | Runtime-path copy kept as is; confirms the exact remaining set | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `AGENT_LOG_PATH == "/opt/llm/logs/agent.log"` and starts with `_PRODUCTION_LOG_PREFIX`, pinned by the new test.
- AC-2 (`REQ-002`): `rg -F '"/opt/llm/logs/agent.log"' scripts/agent/startup.py scripts/agent/startup_mcp_starter.py scripts/agent/startup_validation.py scripts/agent/startup_component_init.py scripts/agent/startup_reporter.py scripts/agent/shared/retry_helper.py` matches nothing; the only remaining copies in `scripts/` are the six runtime-path modules, the constant definition and the two docstring examples of `shared/logger.py`.
- AC-3 (`REQ-003`): existing startup tests and `tests/shared/test_logger.py` pass; no handler, level or redaction code is changed (diff of `scripts/shared/logger.py` is the constant only).

## Tests
- T-001 (`REQ-001`, `REQ-003`): new test in `tests/shared/test_logger.py` pinning the value and the prefix.
- T-002 (`REQ-002`): the startup tests (`tests/agent/test_startup.py`, `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_retry_helper.py`, `tests/agent/test_startup_component_init.py`, `tests/agent/test_startup_reporter.py`) pass; the `rg` scan of AC-2 is the structural check.

## Documentation Impact
N/A: `rules/env.md` and `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` state the path as an operational fact that stays true; the generated reference lists the new public constant and is regenerated by the docs gate (`tools/run_validation_gates.py`).

## Assumptions
- The constant stays in `scripts/shared/logger.py` (the Issue's default); a `constants`-style module is not warranted for one value, and agent modules already import `Logger` from that module.
- The two docstring example lines of `scripts/shared/logger.py` stay literal: a docstring cannot reference a constant.
- Overlap judgment (Step 8b): sequencing dependency with the startuprev001 and startuprev004 Plans on `scripts/agent/startup_mcp_starter.py`, `scripts/agent/shared/retry_helper.py` and `scripts/agent/startup_validation.py`; their edits are imports and one logger relocation, this Plan edits the path argument and one import line; no contradiction, and the order is declared in Scope.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `shared/logger.py`'s documented contract ("entry-point scripts only", library modules use `logging.getLogger`) should be relaxed for agent modules logging to `agent.log` | A repository-wide decision outside this Issue (Issue marks it `不明`) | Owner decision in a separate Issue; this Plan changes only the path argument | False |
| UNK-02 | Whether `AGENT_LOG_PATH` is better placed in a constants module | Low impact; Issue marks it `Needs confirmation` | Keep `scripts/shared/logger.py`; revisit if the follow-up extends the constant to the runtime modules | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/logger.py` | Modify | High: imported by every process entry point; the diff is one constant | 2 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/startup.py` | Modify | Low: one argument | 2 | High (99% single author) | not applicable (rsynced) |
| `scripts/agent/startup_mcp_starter.py` | Modify | Low: one argument | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_validation.py` | Modify | Low: one argument | 12 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_component_init.py` | Modify | Low: one argument | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_reporter.py` | Modify | Low: one argument | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/shared/retry_helper.py` | Modify | Low: one argument | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_logger.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |

## Design
**Architecture** (Step 3): the six modules already import `Logger` from `shared.logger`, so the constant adds no new import edge or layer crossing (`shared` is a leaf). **Dependency graph**: `rg "from shared.logger import"` shows the same module is the single source for all six. **Alternatives**: a constant in each package (rejected: still 2+ copies); a `Logger` factory `agent_logger(name)` (rejected: changes construction, out of scope). **Consumer scan**: adding a public constant removes no symbol; the remaining literal copies are the out-of-scope runtime modules. **Predictable fallout**: sizes all far below 32,768 B (`scripts/shared/logger.py` 7,550 B); no pinned count; the docs gate regenerates the reference.

## Implementation steps
1. **Phase 1: Add the constant and its test**
   - [ ] Define `AGENT_LOG_PATH` (`REQ-001`; `scripts/shared/logger.py`)
   - [ ] Add the value-and-prefix test (`REQ-001`, `REQ-003`; `tests/shared/test_logger.py`)
2. **Phase 2: Substitute the six construction sites**
   - [ ] Replace the literal in `scripts/agent/startup.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/startup_validation.py`, `scripts/agent/startup_component_init.py`, `scripts/agent/startup_reporter.py`, `scripts/agent/shared/retry_helper.py` (`REQ-002`)
3. **Phase 3: Validation and deployment hand-off**
   - [ ] Run the validation commands and the AC-2 `rg` scan; commit and push; deploying `scripts/` is a hand-off to `skills/deploy/SKILL.md` and the user's decision (`REQ-001`..`REQ-003`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/logger.py` and the six modules | Static | `uv run ruff check scripts && uv run mypy --no-namespace-packages && lint-imports` | No findings; `shared-is-leaf` kept |
| `tests/shared/test_logger.py` | Unit | `uv run pytest tests/shared/test_logger.py tests/agent/test_startup.py tests/agent/test_startup_mcp_starter.py tests/agent/test_retry_helper.py tests/agent/test_startup_component_init.py tests/agent/test_startup_reporter.py` | All pass; one new node |
| Literal scan | Static | the `rg -F` command of AC-2 | Only the allowed copies remain |

## Risks
- **Risk**: A missed copy keeps writing to the old path after a future relocation → **Mitigation**: AC-2's scan names the exact allowed remainder; a follow-up Issue may extend the constant to the runtime modules
- **Risk**: The function-local import in `retry_helper.py` is mis-edited and shadows the name → **Mitigation**: The edit extends the existing function-local `from shared.logger import Logger` line only; `mypy` and `tests/agent/test_retry_helper.py` cover it
- **Risk**: The three same-file Plans (001, 004 and this one) conflict on merge → **Mitigation**: Order is declared; each later Plan rebases onto the earlier one

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `AGENT_LOG_PATH` and its test | Completed | — | 20261215-081405 | REQ-001, REQ-003 |
| 2 | Substitute the six construction sites | Completed | — | 20261215-081106 | REQ-002 |
| 3 | Validate and hand off deploy | Completed | — | — | REQ-001..003; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-182850_01_scripts_shared_logger.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261214-182850_02_scripts_agent_startup.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-182850_03_scripts_agent_startup_mcp_starter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-182850_04_scripts_agent_startup_validation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-182850_05_scripts_agent_startup_component_init.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-182850_06_scripts_agent_startup_reporter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-182850_07_scripts_agent_shared_retry_helper.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-182850_08_tests_shared_test_logger.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-092811_startuprev005_centralize-agent-log-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-174702
- **Evidence revision**: b36d524a6d3a25928db8fa73336405767b7546ef
- **Related target files**: `scripts/shared/logger.py`, `scripts/agent/startup.py`, `scripts/agent/startup_mcp_starter.py`, `scripts/agent/startup_validation.py`, `scripts/agent/startup_component_init.py`, `scripts/agent/startup_reporter.py`, `scripts/agent/shared/retry_helper.py`, `tests/shared/test_logger.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Implementation Intent`, `Required Changes` row 1 | `scripts/shared/logger.py` | 1 | AC-1, AC-3 | `tests/shared/test_logger.py` | Explicit in issue |
| REQ-003 | Issue `Constraints` rows 2-3, `Acceptance Criteria` row 3 | `scripts/shared/logger.py` | 1 | AC-1, AC-3 | `tests/shared/test_logger.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` rows 2-3; Step 2 corrections (a)-(c) | `scripts/agent/startup.py` | 2 | AC-2 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` rows 2-3; Step 2 corrections (a)-(c) | `scripts/agent/startup_mcp_starter.py` | 2 | AC-2 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` rows 2-3; Step 2 corrections (a)-(c) | `scripts/agent/startup_validation.py` | 2 | AC-2 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` rows 2-3; Step 2 corrections (a)-(c) | `scripts/agent/startup_component_init.py` | 2 | AC-2 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` rows 2-3; Step 2 corrections (a)-(c) | `scripts/agent/startup_reporter.py` | 2 | AC-2 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` rows 2-3; Step 2 corrections (a)-(c) | `scripts/agent/shared/retry_helper.py` | 2 | AC-2 | `tests/shared/test_logger.py` | Confirmed by repository evidence |
| REQ-001 | Issue `Implementation Intent`, `Required Changes` row 1 | `tests/shared/test_logger.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-003 | Issue `Constraints` rows 2-3, `Acceptance Criteria` row 3 | `tests/shared/test_logger.py` | 1 | AC-1, AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-182850 -->
