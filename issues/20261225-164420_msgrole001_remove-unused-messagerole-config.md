# Remove the unused MessageRoleConfig setting

## Priority
Low

## Summary
Remove `MessageRoleConfig` and the `AgentConfig.messages` field, which no code reads.

## Background
`SessionMessageRepository` validates roles against its own `_DEFAULT_VALID_ROLES`. The config class is still declared, listed in the production validator's known keys, and excluded from the reload payload.

## Problem
`Explicit in code`: `rg -n 'cfg\.messages' scripts tests` returns nothing, and `rg -n 'MessageRoleConfig|allowed_roles' scripts tests config deploy tools` matches only `agent/config_dataclasses.py` and `agent/production_config_validator.py`. A configured `allowed_roles` value is accepted and then has no effect.

## Reason for Change
A setting that is accepted but ignored misleads operators and keeps special cases in the config builder and validator.

## Implementation Intent
Delete the class, the field, and each special case that exists only for it.

## Target Files or Areas
- `scripts/agent/config_dataclasses.py`
- `scripts/agent/config_builders.py`
- `scripts/agent/production_config_validator.py`

## Required Changes
- Remove `MessageRoleConfig`, its line in the module docstring, and `AgentConfig.messages`.
- Remove `messages` from `_PAYLOAD_AGENT_FIELDS` and from the `agent_config_payload` docstring.
- Remove `MessageRoleConfig` from `_get_valid_production_keys`.

## Constraints
- The roles accepted by `SessionMessageRepository` must not change.
- After the change, a config file that carries `allowed_roles` or `messages` is rejected as an unknown key in production validation. This is the only observable difference; no file under `config/` sets either key.

## Acceptance Criteria
- `rg -n 'MessageRoleConfig|allowed_roles' scripts` returns nothing.
- A test shows that `allowed_roles` is reported as an unknown key.
- The standard configuration integration test and the reload tests pass.

## Testing Expectations
`uv run ruff check scripts/ tests/`, `uv run ruff format --check scripts/ tests/`, `uv run mypy scripts/`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/agent tests/integration/test_standard_config_integration.py tests/shared/test_config_loader.py`.

## Documentation Impact
Regenerate the generated reference tables; `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` must pass.

## Out of Scope
- Making session message roles configurable.

## Dependencies
N/A: none

## Unresolved Questions
- Does any deployed `agent.toml` outside the repository set `allowed_roles` or `messages`? If so, the owner decides whether to add a removed-key message.

## AI Implementation Instruction
Delete only; do not add a replacement setting.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164420
- **Related target files**: scripts/agent/config_dataclasses.py, scripts/agent/config_builders.py, scripts/agent/production_config_validator.py
