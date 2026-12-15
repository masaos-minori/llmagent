## Goal
- Delete the five pure pass-through private methods of `StartupOrchestrator` (`_start_servers`, `_verify_mcp_health`, `_display_pipeline_results`, `_report_readiness`, `_setup_prompt`) in `scripts/agent/startup.py`, call the collaborators directly at the stage call sites, and repoint the tests that call or patch the wrappers, with unchanged stage order and rollback behavior.

## Priority
Low

## Scope
- **In-Scope**: the five wrapper definitions (`scripts/agent/startup.py:167-225`) and their call sites (`:80`, `:82`, `:86`, `:196`, `:198`); the test call and patch sites in `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup_mcp_lifecycle.py` (a file the Issue omits) and `tests/agent/test_startup.py`; stale comments and docstrings that name the removed wrappers.
- **Out-of-Scope**: reordering stages or changing rollback or shutdown-event semantics; removing the collaborators; any change to `McpServerStarter` internals (sibling Plan startuprev003); the `_check_config` and `_check_services` methods of `StartupOrchestrator`, which are not pass-throughs; historical narrative mentions in `tests/agent/test_repl.py:6` and `tests/agent/test_startup_prompt_setup.py:6`.
- **Dependencies**: The prompt-setup merge Plan (startuprev009) also edits `scripts/agent/startup.py` and `tests/agent/test_startup.py`; this Plan lands first and that Plan rebases (the Issue allows either order). The `StartupInterrupted` relocation Plan (startuprev001) edits import lines of `scripts/agent/startup.py` and `tests/agent/test_startup_rollback.py`; this Plan lands after it.
  - **Depends on**: plans/20261214-174430_startuprev001_remove-startup-circular-import.md | phase all | edits the import block of `startup.py` and `test_startup_rollback.py`; this Plan rebases onto it

## Background
The startup collaborators (`McpServerStarter`, `StartupValidationPipeline`, `ReadinessReporter`, `PromptSetup`) were extracted from `startup.py` over several refactorings and the delegating wrappers were left behind. The precedent for removing such a leftover is the earlier removal of `_classify_memory_failure`.

## Problem
Confirmed in Step 3: the five wrappers hold one delegation statement each (`_start_servers` `:167`, `_verify_mcp_health` `:174`, `_display_pipeline_results` `:215`, `_report_readiness` `:219`, `_setup_prompt` `:223`). Step 2 correction: the Issue lists two test files, but `rg` over `tests/` finds the wrappers used in four files: `tests/agent/test_startup_rollback.py` (`_start_servers` 24, `_verify_mcp_health` 10, `_setup_prompt` 19 references), `tests/agent/test_startup_mcp_lifecycle.py` (`_start_servers` 16, `_verify_mcp_health` 11), `tests/agent/test_startup.py` (`_report_readiness` 4, `_setup_prompt` 2) and a historical docstring in `tests/agent/test_repl.py`. The Issue's open question about outside callers is answered: no module outside `scripts/agent/startup.py` calls the wrappers (`rg` over `scripts/` finds only `startup.py`; `scripts/agent/shared/retry_helper.py:5-6` mentions them in a docstring as history). `docs/` and `rules/` quote none.

## Reason for Change
Pass-through wrappers carry no behavior; they hide which module owns each stage and force every stage test to know both names.

## Implementation Intent
Replace each `self._<wrapper>(...)` call with the collaborator call (`self._mcp_starter.start_servers()`, `self._mcp_starter.verify_health()`, `self._reporter.display_pipeline_results(pipeline)`, `self._reporter.report_readiness(pipeline)`, `self._prompt_setup.setup_prompt()`), delete the definitions, and in the tests call or patch the same collaborator attribute on the orchestrator instance.

## Requirements
- `REQ-001`: `StartupOrchestrator` defines none of the five wrappers and calls the collaborators directly; stage order, shutdown-event checks and rollback are unchanged.
- `REQ-002`: Every test that called or patched a wrapper targets the collaborator method instead and still injects its failure at the same point of the sequence; no test is deleted.
- `REQ-003`: No test comment or docstring that describes current behavior names a removed wrapper; the rollback tests still prove `shutdown_all()` runs when a stage after server startup fails.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup.py` | Call the collaborators directly in `run()` and `_finish_validation_stage()`; delete the five wrappers | `REQ-001` | `REQ-001` / AC-1 | Wrappers `:167-225`; call sites `:80`, `:82`, `:86`, `:196`, `:198`; no caller outside the file (checked in Step 3) | `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup.py`, `tests/agent/test_startup_mcp_lifecycle.py` | Verified |
| `tests/agent/test_startup_rollback.py` | Patch `orch._mcp_starter.start_servers`, `orch._mcp_starter.verify_health`, `orch._prompt_setup.setup_prompt` instead of the wrappers; update the module docstring | `REQ-002`, `REQ-003` | `REQ-002`, `REQ-003` / AC-2, AC-3 | 53 wrapper references (`:3`, `:54`, `:80-144` ...) (checked in Step 3) | itself | Verified |
| `tests/agent/test_startup_mcp_lifecycle.py` | Call `startup._mcp_starter.start_servers()` and `startup._mcp_starter.verify_health()`; update docstrings (`:3-4`, `:42`, `:96-100`, `:406-410`) | `REQ-002`, `REQ-003` | `REQ-002`, `REQ-003` / AC-2, AC-3 | 27 wrapper references, 16 `_start_servers` and 11 `_verify_mcp_health`; file missing from the Issue (checked in Step 2) | itself | Verified |
| `tests/agent/test_startup.py` | Call `startup._prompt_setup.setup_prompt()` (`:75`) and `startup._reporter.report_readiness(pipeline)` (`:605`, `:635`, `:660`); update header comments (`:4`, `:44`, `:59`, `:64`, `:68`, `:566-573`) | `REQ-002`, `REQ-003` | `REQ-002`, `REQ-003` / AC-2, AC-3 | `_report_readiness` 4 and `_setup_prompt` 2 references (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | `McpServerStarter.start_servers` and `verify_health` are the patch targets | `REQ-002` |
| `scripts/agent/startup_reporter.py` | `ReadinessReporter.display_pipeline_results` and `report_readiness` signatures | `REQ-001` |
| `scripts/agent/startup_prompt_setup.py` | `PromptSetup.setup_prompt` is the patch target (module merged by a sibling Plan later) | `REQ-002` |
| `docs/23_agent/agent_02_runtime-architecture.md` | Describes the stage sequence by stage name; confirm no wrapper name is quoted | `REQ-001` |
| `tests/agent/test_repl.py` | Historical docstring at `:6` names `_start_servers()`; narrative, not changed | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg "_start_servers|_verify_mcp_health|_display_pipeline_results|_report_readiness|_setup_prompt" scripts` matches nothing in `scripts/agent/startup.py` as a definition or call.
- AC-2 (`REQ-002`): the same test node count before and after in `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup_mcp_lifecycle.py` and `tests/agent/test_startup.py`; none reference a removed wrapper in code.
- AC-3 (`REQ-003`): the rollback tests that fail a stage after server startup (`tests/agent/test_startup_rollback.py`) still assert `shutdown_all()`; no current-behavior comment names a removed wrapper.

## Tests
- T-001 (`REQ-001`, `REQ-002`, `REQ-003`): `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_rollback.py tests/agent/test_startup_mcp_lifecycle.py` pass; collected node ids compared before and after.
- T-002 (`REQ-001`): full suite plus `uv run ruff check` and `uv run mypy --no-namespace-packages` on `scripts/agent/startup.py`.

## Documentation Impact
N/A: `docs/23_agent/agent_02_runtime-architecture.md` and `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` quote no private wrapper name (`rg` over `docs/` found no match in Step 3); the generated reference lists public names only and is re-checked by the docs gate.

## Assumptions
- Patching `orch._mcp_starter.start_servers` (an instance attribute assignment on the collaborator) fails at the same sequence point as patching the removed wrapper, because `run()` awaits it at the same position (`:80`).
- Overlap judgment (Step 8b): sequencing dependency with the startuprev001 Plan on `scripts/agent/startup.py` and `tests/agent/test_startup_rollback.py` (import lines only) and compatible overlap with the startuprev009 and startuprev011 Plans on `scripts/agent/startup.py` and `tests/agent/test_startup.py` (different regions); no contradiction.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any shell-level or documentation tool greps the wrapper names | `rg` over `docs/`, `rules/`, `tools/`, `config/` found no match | Re-run the AC-1 scan and the docs gate in the implementation phase | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup.py` | Modify | Medium: startup sequence of the whole agent; call-site edits only | 2 | High (99% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_rollback.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |

## Design
**Dependency graph** (Step 3): `rg` of the five names finds `scripts/agent/startup.py` plus four test files; `StartupOrchestrator` is imported by `scripts/agent/repl.py` and tests, and none touches the wrappers. **Architecture**: no import changes; the collaborators are already instance attributes (`_mcp_starter`, `_reporter`, `_prompt_setup`, `startup.py:67-70`). **Alternatives**: keep the wrappers (rejected, Issue goal); patch at the class level with `patch.object(McpServerStarter, ...)` (rejected: wider than the per-instance patches the tests use today). **Fallout**: `scripts/agent/startup.py` 9,666 B shrinks; no pinned count, inventory or skill text is touched; `tests/agent/test_startup.py` (800 lines) is already a taxonomy-baselined file, so its baseline row is unaffected by an in-place edit.

## Implementation steps
1. **Phase 1: Inline the collaborator calls**
   - [ ] Replace the five call sites with direct collaborator calls and delete the wrappers (`REQ-001`; `scripts/agent/startup.py`)
2. **Phase 2: Repoint the tests**
   - [ ] Update the rollback tests (`REQ-002`, `REQ-003`; `tests/agent/test_startup_rollback.py`)
   - [ ] Update the lifecycle tests (`REQ-002`, `REQ-003`; `tests/agent/test_startup_mcp_lifecycle.py`)
   - [ ] Update the startup tests and header comments (`REQ-002`, `REQ-003`; `tests/agent/test_startup.py`)
3. **Phase 3: Validation and deployment hand-off**
   - [ ] Compare node ids before and after, run the full suite; commit and push; deploying `scripts/` is a hand-off to `skills/deploy/SKILL.md` and the user's decision (`REQ-001`..`REQ-003`)

### Release units
**Unit**: inline-and-repoint | **Phases**: 1, 2 | **Reason**: deleting the wrappers breaks every test that still calls or patches them, so phases 1 and 2 cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/startup.py` | Static | `uv run ruff check scripts/agent/startup.py && uv run mypy --no-namespace-packages && uv run bandit -r scripts/agent/startup.py -c pyproject.toml` | No findings |
| Startup tests | Unit | `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_rollback.py tests/agent/test_startup_mcp_lifecycle.py --collect-only -q` before and after, then the same without `--collect-only` | Identical node ids; all pass |
| Wrapper scan | Static | `rg "_start_servers|_verify_mcp_health|_display_pipeline_results|_report_readiness|_setup_prompt" scripts tests` | Only the allowed historical mentions remain |

## Risks
- **Risk**: A test patches a wrapper by string (`patch.object(..., "_setup_prompt")`) and silently stops injecting its failure → **Mitigation**: Step 3 counted string and attribute forms; the rollback tests assert the rollback outcome, so a lost injection fails them
- **Risk**: The Issue's target list omits `tests/agent/test_startup_mcp_lifecycle.py`; following it literally leaves 27 broken references → **Mitigation**: This Plan lists it as a target and AC-1/AC-2 scans catch any other
- **Risk**: Same-file edits collide with the startuprev001 and startuprev009 Plans → **Mitigation**: Order declared in Scope; later Plans rebase

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Inline collaborator calls and delete wrappers in `scripts/agent/startup.py` | Completed | — | 20261215-133629 | REQ-001 |
| 2 | Repoint the rollback, lifecycle and startup tests | Completed | — | 20261215-133629 | REQ-002, REQ-003 |
| 3 | Compare node ids, run suite, hand off deploy | Completed | — | — | REQ-001..003 node id sets identical (78), three test files pass, full filtered suite green, static checks green; deploy handoff: no deploy executed in the memo3 cycle, the scripts/ change is committed for the next deploy sync |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-191817_01_scripts_agent_startup.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-092808_startuprev002_remove-startup-wrapper-methods.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-174830
- **Evidence revision**: b36d524a6d3a25928db8fa73336405767b7546ef
- **Related target files**: `scripts/agent/startup.py`, `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_startup.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` rows 1-2, `Acceptance Criteria` row 1 | `scripts/agent/startup.py` | 1 | AC-1 | `tests/agent/test_startup_rollback.py`, `tests/agent/test_startup.py`, `tests/agent/test_startup_mcp_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Required Changes` row 3; Step 2 found two more test files than the Issue lists | `tests/agent/test_startup_rollback.py` | 2 | AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` row 4, `Acceptance Criteria` row 3 | `tests/agent/test_startup_rollback.py` | 2 | AC-2, AC-3 | N/A | Explicit in issue |
| REQ-002 | Issue `Required Changes` row 3; Step 2 found two more test files than the Issue lists | `tests/agent/test_startup_mcp_lifecycle.py` | 2 | AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` row 4, `Acceptance Criteria` row 3 | `tests/agent/test_startup_mcp_lifecycle.py` | 2 | AC-2, AC-3 | N/A | Explicit in issue |
| REQ-002 | Issue `Required Changes` row 3; Step 2 found two more test files than the Issue lists | `tests/agent/test_startup.py` | 2 | AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` row 4, `Acceptance Criteria` row 3 | `tests/agent/test_startup.py` | 2 | AC-2, AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-191817 -->
