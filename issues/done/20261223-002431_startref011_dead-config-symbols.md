# Remove unused symbols from the agent config modules

## Priority
Low

## Summary
Config modules carry constants, helpers, and branches with no production use. Remove them.

## Background
`rules/coding.md` Deprecation policy applies the zero-caller rule.
Verification (2026-12-23, adversarial re-check): Corrected. Every listed symbol is confirmed to have no production use; _apply_int/_apply_float/_apply_bool/_apply_list/_apply_str have no user at all (only the _nonempty variants are tested). Correction: LLM_TEMPERATURE_MAX must stay in services/config_validators.py, so a plain name search cannot be the acceptance test.

## Problem
`Explicit in code`, by `rg`: `LLM_TEMPERATURE_MAX` is also defined in `config_dataclasses.py` and unused there; `get_str_or_default` has no caller; `_CANONICAL_SUB_CONFIG_CLASSES` has no reader, its comment says the production validator uses it, and it omits `RepositoryContextConfig`; `_REQUIRED_NOT_FALSE_KEYS` is empty so its loop never runs; `ProductionConfigValidator._format_error_or_warning` always returns an error, so `_record` only appends to `errors`; the `_apply_*` functions and `_get_*_nonempty` getters in `typed_validators.py` are used only by their tests; the builder module docstring names a `_validate_dry_run_tools` that does not exist.

## Reason for Change
The stale canonical list and empty rule set read as active validation.

## Implementation Intent
Delete each symbol and the tests that only cover it, and replace `_record` with a direct append.

## Target Files or Areas
- scripts/agent/config_dataclasses.py
- scripts/agent/config_section_builders.py
- scripts/agent/production_config_validator.py
- scripts/agent/services/typed_validators.py
- tests/agent/services/test_typed_validators.py

## Required Changes
- Remove the listed symbols and branches.
- Correct the module docstrings.

## Constraints
Behavior must not change. Validator error messages are unchanged.

## Acceptance Criteria
- `rg -w` finds no removed name in `scripts/` or `tests/`, except `LLM_TEMPERATURE_MAX`, which remains only in `services/config_validators.py`.
- The generated API reference and `registry/manifests/agent_api.yaml` list no removed symbol.
- Config and validator tests pass.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal cleanup. Regenerate the generated API reference with `tools/generate_reference_table.py` if it lists a removed symbol.

## Out of Scope
Changing validation rules.

## Dependencies
startref010 edits config_section_builders.py and config_dataclasses.py.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Refactor only. Keep public behavior, keep the diff to the listed files and their tests, re-run the caller search before deleting a symbol, and stop and report if a production caller exists.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002431
- **Related target files**: scripts/agent/config_dataclasses.py, scripts/agent/config_section_builders.py, scripts/agent/production_config_validator.py, scripts/agent/services/typed_validators.py, tests/agent/services/test_typed_validators.py
