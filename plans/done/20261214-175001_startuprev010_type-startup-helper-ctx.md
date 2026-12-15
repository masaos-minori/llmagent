## Goal
- Replace the two remaining `ctx: Any` annotations of the startup helper classes (`ReadinessReporter` in `scripts/agent/startup_reporter.py`, and `PromptSetup`, which the merge Plan moves into `scripts/agent/startup.py`) with `AgentContext`, so mypy checks their use of the context.

## Priority
Low

## Scope
- **In-Scope**: the `ctx` parameter annotation of `ReadinessReporter.__init__` (`scripts/agent/startup_reporter.py:62`) and of `PromptSetup.__init__` in its merged home `scripts/agent/startup.py`; the `AgentContext` import under `TYPE_CHECKING` in `startup_reporter.py`; dropping the `Any` import where it becomes unused.
- **Out-of-Scope**: typing any other `Any` in `scripts/agent`; restructuring the readiness aggregation; behavior of either class; correcting any member-access defect the stricter type reveals (those are reported as separate findings).
- **Dependencies**: Recommended by the Issue: the prompt-setup merge Plan (startuprev009) lands first so the `PromptSetup` side is typed in `scripts/agent/startup.py`; if it has not landed, the row for `scripts/agent/startup.py` is replaced by `scripts/agent/startup_prompt_setup.py:19` (recorded in Unknowns).
  - **Depends on**: plans/20261214-174918_startuprev009_merge-startup-prompt-setup.md | phase all | `PromptSetup` moves into `startup.py`; this Plan types it there

## Background
The sibling startup collaborators (`ComponentInitializer`, `StartupValidationPipeline`, `McpServerStarter`) annotate `ctx: AgentContext`. `PromptSetup` and `ReadinessReporter` take `Any`, which suppresses member checking.

## Problem
Confirmed in Step 3: `scripts/agent/startup_prompt_setup.py:19` and `scripts/agent/startup_reporter.py:62` annotate `ctx: Any`; both import `Any` only for that use (`:8`, `:12`). A scratch copy of both modules with `ctx: AgentContext` (and the `TYPE_CHECKING` import) type-checks clean under `uv run mypy --no-namespace-packages` with `MYPYPATH=scripts`, so no member-access defect is expected. Step 2 corrections: (a) `scripts/agent/startup.py` already imports `AgentContext` at module level (`:18`), so the merged `PromptSetup` needs no new import, only the annotation; the Issue's "no runtime import" constraint applies to `startup_reporter.py`. (b) `tests/agent` is not under the repository's mypy scope (`pyproject.toml` lists `scripts/`, `tests/eventbus`, `tools/`), so the Issue's concern that tests relying on `Any` break mypy does not arise.

## Reason for Change
Closing the last two `ctx: Any` holes makes the startup wiring uniformly typed and lets later context refactors see every consumer.

## Implementation Intent
Add `from agent.context import AgentContext` under the existing `TYPE_CHECKING` block of `startup_reporter.py`, annotate both `__init__` `ctx` parameters as `AgentContext`, and drop `Any` imports that become unused.

## Requirements
- `REQ-001`: `ReadinessReporter.__init__` annotates `ctx: AgentContext`, imported under `TYPE_CHECKING` only, with no runtime import of `agent.context` added to `scripts/agent/startup_reporter.py`.
- `REQ-002`: `PromptSetup.__init__` annotates `ctx: AgentContext` in `scripts/agent/startup.py`.
- `REQ-003`: `rg "ctx: Any" scripts/agent/startup*.py` matches nothing, and `mypy` passes on the edited modules without re-widening to `Any`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup.py` | Annotate `PromptSetup.__init__` `ctx` as `AgentContext`; drop the `Any` import if unused | `REQ-002`, `REQ-003` | `REQ-002`, `REQ-003` / AC-2, AC-3 | `AgentContext` imported at `:18`; `PromptSetup` arrives from the merge Plan with `ctx: Any` (checked in Step 3) | `tests/agent/test_startup_prompt_setup.py` | Verified |
| `scripts/agent/startup_reporter.py` | Annotate `ReadinessReporter.__init__` `ctx` as `AgentContext` with a `TYPE_CHECKING` import; drop the `Any` import | `REQ-001`, `REQ-003` | `REQ-001`, `REQ-003` / AC-1, AC-3 | `ctx: Any` at `:62`; `Any` imported at `:12`; scratch mypy run clean (checked in Step 3) | `tests/agent/test_startup_reporter.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | Defines `AgentContext` members the helpers access (`conv`, `services_required`, `cfg`) | `REQ-001`, `REQ-002` |
| `tests/agent/test_startup_reporter.py` | Constructs the reporter with `MagicMock` contexts; must pass unchanged | `REQ-001` |
| `tests/agent/test_startup_prompt_setup.py` | Constructs `PromptSetup` with `MagicMock` contexts; must pass unchanged | `REQ-002` |
| `pyproject.toml` | Confirms the mypy scope (`scripts/`, `tests/eventbus`, `tools/`) | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `scripts/agent/startup_reporter.py` has `ctx: AgentContext` and the import sits under `if TYPE_CHECKING:`.
- AC-2 (`REQ-002`): `scripts/agent/startup.py` annotates `PromptSetup.__init__` with `AgentContext`.
- AC-3 (`REQ-003`): `rg "ctx: Any" scripts/agent/startup*.py` matches nothing; `uv run mypy --no-namespace-packages` and `uv run ruff check` pass on both files; `tests/agent/test_startup_prompt_setup.py` and `tests/agent/test_startup_reporter.py` pass unchanged.

## Tests
- T-001 (`REQ-001`, `REQ-002`, `REQ-003`): no new test; the type check is the acceptance gate (the Issue requires none).
- T-002 (`REQ-001`, `REQ-002`): `uv run pytest tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_reporter.py tests/agent/test_startup.py` pass.

## Documentation Impact
N/A: annotation-only change; the generated reference signatures of both classes change from `Any` to `AgentContext` and are regenerated by the docs gate (`tools/run_validation_gates.py`).

## Assumptions
- Further overlap judgment (Step 8b): compatible overlap with the startuprev005 Plan on `scripts/agent/startup_reporter.py` (annotation and import under `TYPE_CHECKING` versus a logger path argument); no contradiction.
- The merge Plan (startuprev009) lands first, so `PromptSetup` is typed in `scripts/agent/startup.py`.
- A new runtime import of `agent.context` in `startup_reporter.py` is not needed: `from __future__ import annotations` is in effect (the scratch mypy run used it), so the `TYPE_CHECKING` import suffices.
- Overlap judgment (Step 8b): sequencing dependency with the startuprev009 Plan on `scripts/agent/startup.py`, compatible overlap with the startuprev002 and startuprev001 Plans there (different regions); no contradiction.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the merge Plan has landed when this Plan is implemented | Depends on implementation order | If not landed, annotate `scripts/agent/startup_prompt_setup.py:19` instead (the Issue's original row) and rebase; stays `False` because the Issue states both locations | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup.py` | Modify | Low: annotation only | 2 | High (99% single author) | not applicable (rsynced) |
| `scripts/agent/startup_reporter.py` | Modify | Low: annotation only | 0 | High (100% single author) | not applicable (rsynced) |

## Design
Path A direct verification (Step 3): `ReadinessReporter` is imported by `scripts/agent/startup.py`; its tests build it with `MagicMock`. Validation baseline (Step 5): `uv run radon`, `vulture --min-confidence 80`, `bandit` report nothing for annotation changes; mypy evidence is the scratch copy described in Problem. **Fallout**: both files are far below 32,768 B; no pinned count, inventory or skill text; the generated reference signature rows change and are regenerated by the docs gate.

## Implementation steps
1. **Phase 1: Annotate the two constructors**
   - [ ] Annotate `PromptSetup.__init__` in its merged home (`REQ-002`, `REQ-003`; `scripts/agent/startup.py`)
   - [ ] Annotate `ReadinessReporter.__init__` and add the `TYPE_CHECKING` import (`REQ-001`, `REQ-003`; `scripts/agent/startup_reporter.py`)
2. **Phase 2: Validation and deployment hand-off**
   - [ ] Run mypy, ruff and the tests; commit and push; deploying `scripts/` is a hand-off to `skills/deploy/SKILL.md` and the user's decision (`REQ-001`..`REQ-003`; `scripts/agent/startup.py`, `scripts/agent/startup_reporter.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/startup.py`, `scripts/agent/startup_reporter.py` | Static | `uv run ruff check scripts/agent/startup.py scripts/agent/startup_reporter.py && uv run mypy --no-namespace-packages` | No findings; no unused `Any` import |
| Startup helper tests | Unit | `uv run pytest tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_reporter.py tests/agent/test_startup.py` | All pass unchanged |
| `ctx: Any` scan | Static | `rg "ctx: Any" scripts/agent/startup*.py` | No match |

## Risks
- **Risk**: The stricter type surfaces a real member-access defect → **Mitigation**: The scratch run was clean; if one appears the Issue says to report it separately, not fix behavior here
- **Risk**: A runtime import of `agent.context` slips into `startup_reporter.py` and adds a cycle → **Mitigation**: The import is placed under `TYPE_CHECKING`; AC-1 and `lint-imports` check it

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Annotate `PromptSetup` in `scripts/agent/startup.py` and `ReadinessReporter` in `scripts/agent/startup_reporter.py` | Completed | — | 20261215-135758 | REQ-001..003 |
| 2 | Run mypy, ruff, tests; hand off deploy | Completed | — | — | REQ-001..003 mypy 731 files green, ruff pass, 43 targeted tests passed, ctx: Any scan clean; deploy handoff: no deploy executed in the memo3 cycle, the scripts/ change is committed for the next deploy sync. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-192321_01_scripts_agent_startup.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261214-192321_02_scripts_agent_startup_reporter.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-092816_startuprev010_type-startup-helper-ctx.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-175001
- **Evidence revision**: b36d524a6d3a25928db8fa73336405767b7546ef
- **Related target files**: `scripts/agent/startup.py`, `scripts/agent/startup_reporter.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue `Target Files` row 3 (the merged home); `startup.py:18` found in Step 2 | `scripts/agent/startup.py` | 1, 2 | AC-2, AC-3 | `tests/agent/test_startup_prompt_setup.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Acceptance Criteria` rows 1-2; scratch mypy run in Step 3 | `scripts/agent/startup.py` | 1, 2 | AC-2, AC-3 | `tests/agent/test_startup_prompt_setup.py` | Confirmed by repository evidence |
| REQ-001 | Issue `Required Changes` rows 1-2, `Constraints` row 1 | `scripts/agent/startup_reporter.py` | 1, 2 | AC-1, AC-3 | `tests/agent/test_startup_reporter.py` | Confirmed by repository evidence |
| REQ-003 | Issue `Acceptance Criteria` rows 1-2; scratch mypy run in Step 3 | `scripts/agent/startup_reporter.py` | 1, 2 | AC-1, AC-3 | `tests/agent/test_startup_reporter.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-192321 -->
