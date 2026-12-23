## Goal
- A configured `progress_stagnation_window` or `tool_empty_result_max_repeats` reaches `ToolConfig`, and a test fails when a section dataclass field is not passed by its builder.

## Priority
Medium

## Scope
- **In-Scope**: Read both keys in `_build_tool_config`; tests for both keys and for builder/field agreement; document `progress_stagnation_window`.
- **Out-of-Scope**: Guard logic in `tool_loop_guard.py`; defaults; `config/agent.toml`; registering these fields in the reload field registry.
- **Dependencies**: The dead-symbol and builder-default refactors (startref011, startref010) edit the same builder module and follow this Plan.

## Background
Both names are `ToolConfig` fields, so the production key check accepts them in `agent.toml`. `ToolLoopGuard` reads both from `ctx.cfg.tool`.

## Problem
`_build_tool_config` passes neither key to `ToolConfig`: a call with `progress_stagnation_window=0` and `tool_empty_result_max_repeats=5` returns 3 and 0.

## Reason for Change
An operator cannot enable the empty-result guard or tune stagnation detection, and receives no error or warning.

## Implementation Intent
Pass both keys with the existing `_get_or_default` pattern and `_get_int`. Add a source-level agreement test so the gap cannot recur.

## Requirements
- `REQ-001`: `_build_tool_config` passes `progress_stagnation_window` (default 3) and `tool_empty_result_max_repeats` (default 0) read with `_get_int`.
- `REQ-002`: A negative `progress_stagnation_window` stays rejected, a `tool_empty_result_max_repeats` of 0 or less is accepted and leaves the guard disabled, and a non-integer is rejected for both.
- `REQ-003`: A test compares every dataclass constructed in `config_section_builders.py` and `config_builders.py` with its fields, exempting only `AgentConfig.messages`.
- `REQ-004`: The tool configuration page names the stagnation window among the loop limits.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/config_section_builders.py` | Add the two keyword arguments to `_build_tool_config`. | The keys are silently dropped. | `REQ-001`, `REQ-002` / `AC-1`, `AC-2` | `scripts/agent/config_section_builders.py` `def _build_tool_config(` passes 15 fields and neither key (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/test_config_builders.py` | Add the two-key cases, the reload-candidate case, and the agreement test. | No test reads either key through the builder. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `tests/agent/test_config_builders.py` `class TestBuildToolConfig` overrides omit both keys (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Extend the loop-limits sentence with `progress_stagnation_window`. | The key is configurable after the fix and is named nowhere in the configuration page. | `REQ-004` / `AC-4` | `docs/23_agent/agent_08_03_configuration-tools-memory.md` `Loop limits (`max_tool_turns`, cycle-detection window` omits it (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/config_builders.py` | `agent_config_payload()` renders every tool field, so the reload candidate carries both values once the builder reads them. | `REQ-001` |
| `scripts/agent/config_dataclasses.py` | Field defaults and `__post_init__` validators. | `REQ-002` |
| `scripts/agent/services/typed_validators.py` | `_get_int` rejects non-integers. | `REQ-002` |
| `scripts/agent/services/config_field_registry.py` | Lists the tool fields a reload applies to the live configuration. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A non-default value of each key appears in `cfg.tool` after `build_agent_config()` and after a second build from `{**agent_config_payload(cfg)}`; an absent key gives 3 and 0.
- `AC-2` (`REQ-002`): `progress_stagnation_window=-1` and a string value of either key raise `ConfigReloadValidationError`; `tool_empty_result_max_repeats=-1` is accepted.
- `AC-3` (`REQ-003`): The agreement test fails on the unchanged builder and passes after the change.
- `AC-4` (`REQ-004`): The page names `progress_stagnation_window`, and documentation gates pass.

## Tests
- `REQ-001`, `REQ-002`: New cases in `tests/agent/test_config_builders.py`.
- `REQ-003`: New test that parses both builder modules with `ast`, collects the keyword names of each dataclass constructor call (`_build_model(Model, ...)` or `Model(...)`), and compares them with `dataclasses.fields`.
- `REQ-004`: Documentation gates.

## Documentation Impact
Extend one sentence in `docs/23_agent/agent_08_03_configuration-tools-memory.md` (`REQ-004`), in English. `tool_empty_result_max_repeats` is already described there.

## Assumptions
- `/reload` applies to the live configuration only the tool fields listed in the field registry; neither key is listed, as is true of other unlisted tool limits. The Issue requires the values in the reload candidate only.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/config_section_builders.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: one source file, one test file, one documentation sentence; no interface or schema change.
- No validator is added for `tool_empty_result_max_repeats`: its contract is `<= 0` disables.
- The agreement test reads the source with `ast` instead of patching builders, so it covers constructors in both modules, including `AgentConfig(...)`.
- Predictable fallout check: module sizes are far below the 32768 B gate; no inventory, tool, or generated block changes (no signature changes).

## Implementation steps
1. **Phase 1: Builder and tests**
   - [ ] Add the two keyword arguments (`REQ-001`, `REQ-002`; `scripts/agent/config_section_builders.py`).
   - [ ] Add the value, rejection, and agreement tests, and run the agreement test once against the unchanged builder (`REQ-001`, `REQ-002`, `REQ-003`; `tests/agent/test_config_builders.py`).
2. **Phase 2: Documentation**
   - [ ] Extend the loop-limits sentence (`REQ-004`; `docs/23_agent/agent_08_03_configuration-tools-memory.md`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-001`; `scripts/agent/config_section_builders.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/config_section_builders.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Config builders | Unit | `uv run pytest tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py` | All pass | Pass (297 passed together with the typed validator tests) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A deployed `agent.toml` already holds a non-default value for one of the keys, so behavior changes on upgrade. → **Mitigation**: The repository `config/` sets neither key; state the change in the deployment hand-off so the operator can check the installed file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read both keys and add tests | Completed | — | 20261223-131031 |  |
| 2 | Name the stagnation window | Completed | — | 20261223-131031 |  |
| 3 | Validate and hand off | Completed | — | 20261223-131031 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-123833_01_scripts_agent_config_section_builders.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-123833_03_docs_23_agent_agent_08_03_configuration-tools-memory.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002421_startref001_tool-config-dropped-keys.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013213
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/config_section_builders.py`, `tests/agent/test_config_builders.py`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/config_section_builders.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-002 | Constraints; Acceptance Criteria | `scripts/agent/config_section_builders.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_config_builders.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-002 | Constraints; Acceptance Criteria | `tests/agent/test_config_builders.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; Implementation Intent | `tests/agent/test_config_builders.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-004 | Documentation Impact | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 2 | AC-4 | Documentation gates | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-123833 -->
