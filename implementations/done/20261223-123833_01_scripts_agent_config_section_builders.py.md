## Goal
- Add the two keyword arguments to `_build_tool_config`.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/config_section_builders.py`.

## Assumptions
- `/reload` applies to the live configuration only the tool fields listed in the field registry; neither key is listed, as is true of other unlisted tool limits. The Issue requires the values in the reload candidate only.

## Design decisions
- Path A: one source file, one test file, one documentation sentence; no interface or schema change.
- No validator is added for `tool_empty_result_max_repeats`: its contract is `<= 0` disables.
- The agreement test reads the source with `ast` instead of patching builders, so it covers constructors in both modules, including `AgentConfig(...)`.
- Predictable fallout check: module sizes are far below the 32768 B gate; no inventory, tool, or generated block changes (no signature changes).

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/config_section_builders.py`
### Procedure
- Add the two keyword arguments (`REQ-001`, `REQ-002`; `scripts/agent/config_section_builders.py`).
- Run the Validation plan commands (`REQ-001`; `scripts/agent/config_section_builders.py`).
- Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-001`; `scripts/agent/config_section_builders.py`).
### Method
- The keys are silently dropped.
### Details
- The keys are silently dropped.
- `REQ-001`: `_build_tool_config` passes `progress_stagnation_window` (default 3) and `tool_empty_result_max_repeats` (default 0) read with `_get_int`.
- `REQ-002`: A negative `progress_stagnation_window` stays rejected, a `tool_empty_result_max_repeats` of 0 or less is accepted and leaves the guard disabled, and a non-integer is rejected for both.

### Companion test files
- `tests/agent/test_config_builders.py`
  - Procedure: Add the two-key cases, the reload-candidate case, and the agreement test.
  - Validation: `uv run pytest tests/agent/test_config_builders.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (`REQ-001`): A non-default value of each key appears in `cfg.tool` after `build_agent_config()` and after a second build from `{**agent_config_payload(cfg)}`; an absent key gives 3 and 0.
- `AC-2` (`REQ-002`): `progress_stagnation_window=-1` and a string value of either key raise `ConfigReloadValidationError`; `tool_empty_result_max_repeats=-1` is accepted.

## Out of Scope
- Guard logic in `tool_loop_guard.py`; defaults; `config/agent.toml`; registering these fields in the reload field registry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261223-002421_startref001_tool-config-dropped-keys.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013213_startref001_tool-config-dropped-keys.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-123833
- **Related target files**: `scripts/agent/config_section_builders.py`, `tests/agent/test_config_builders.py`
