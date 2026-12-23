# Read all ToolConfig loop-guard keys from the configuration

## Priority
Medium

## Summary
`_build_tool_config` never passes `progress_stagnation_window` or `tool_empty_result_max_repeats` to `ToolConfig`, so both keys are accepted from the configuration and then silently replaced by the dataclass default. Read both keys.

## Background
Both are `ToolConfig` fields, so the production key check (derived from dataclass fields) accepts them in `agent.toml`. `docs/23_agent/agent_08_03_configuration-tools-memory.md` describes `tool_empty_result_max_repeats` as a threshold that a value above 0 enables.
Verification (2026-12-23, adversarial re-check): Corrected. The dropped keys are real: comparing every section dataclass with its builder call, ToolConfig lacks exactly these two keys (the only other unpassed field is AgentConfig.messages, which is not a section key). /reload builds its candidate with build_agent_config() too. Corrections: tool_empty_result_max_repeats has no range validator and its declared contract is '<= 0 disables', so a negative value must not be rejected for it. Priority lowered from High: defaults stay in effect and no safety boundary is lost, but operator settings are silently ignored.

## Problem
`Explicit in code`, verified: calling `_build_tool_config` with `progress_stagnation_window=0` and `tool_empty_result_max_repeats=5` returns 3 and 0. `ToolLoopGuard` reads both fields from `ctx.cfg.tool`. Existing tests set the attributes directly on the built config, so they do not catch this.

## Reason for Change
An operator cannot enable the empty-result guard or disable or tune stagnation detection; there is no error and no warning. `/reload` uses the same builder, so it has the same gap.

## Implementation Intent
Pass both keys through the builder with the existing `_get_or_default` pattern, and add a test that fails when a dataclass field is not read by its builder.

## Target Files or Areas
- scripts/agent/config_section_builders.py
- tests/agent/test_config_builders.py

## Required Changes
- Read `progress_stagnation_window` and `tool_empty_result_max_repeats` in `_build_tool_config`, keeping today's defaults.
- Add a test that sets non-default values through `build_agent_config` and checks the built config.
- Add a test comparing each section dataclass's fields with what its builder passes (exempt `AgentConfig.messages`).

## Constraints
Defaults for an absent key stay unchanged. `progress_stagnation_window` keeps its non-negative validator (`validate_progress_stagnation_window`, run from `ToolConfig.__post_init__`). `tool_empty_result_max_repeats` keeps its documented contract (`<= 0` disables); do not add a rejecting validator.

## Acceptance Criteria
- A configured value for both keys appears in `cfg.tool` after startup build and after a reload candidate build.
- An absent key gives the same value as today.
- A negative `progress_stagnation_window` is rejected; a `tool_empty_result_max_repeats` of 0 or less leaves the guard disabled.
- A non-integer value is rejected for both keys.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Check the configuration document for both keys; `progress_stagnation_window` may need to be listed.

## Out of Scope
Changing guard logic in `tool_loop_guard.py`; changing defaults.

## Dependencies
startref010 (builder default duplication) depends on this issue.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Make the builder change and tests only. Do not edit `config/agent.toml`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002421
- **Related target files**: scripts/agent/config_section_builders.py, tests/agent/test_config_builders.py
