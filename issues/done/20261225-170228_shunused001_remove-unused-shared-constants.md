# Remove two unused shared definitions

## Priority
Low

## Summary
Delete the `WARNING_FRACTION` alias in `shared/mcp_dedup_metrics.py` and the `FieldRule.declared_type` field in `shared/config_field_types.py`.

## Background
Both remain from earlier consolidation: the warning fraction moved to `capacity_metrics.DEFAULT_WARNING_FRACTION`, and the field rules are identified by `name` and `type_label`.

## Problem
`rg -n WARNING_FRACTION scripts tests docs` shows the alias has no reader (only its definition and comments). `rg -n declared_type scripts tools` shows the field is assigned by every `RULE_*` constant and never read by production code; only two assertions in `tests/shared/test_config_field_types.py` read it.

## Reason for Change
Unused definitions suggest a second threshold name and a type-driven dispatch that do not exist.

## Implementation Intent
Remove both and point the remaining comment at the single definition.

## Target Files or Areas
- `scripts/shared/mcp_dedup_metrics.py`
- `scripts/shared/capacity_metrics.py` (comment only)
- `scripts/shared/config_field_types.py`
- `tests/shared/test_config_field_types.py`

## Required Changes
- Remove `WARNING_FRACTION`; reword the two comments that mention it to name `DEFAULT_WARNING_FRACTION`.
- Remove `FieldRule.declared_type`, its docstring line, and the `declared_type=` argument of each `RULE_*` constant.
- Remove the assertions that only read `declared_type`.

## Constraints
- Error text, `field_path`, rule names, and warning thresholds are unchanged.

## Acceptance Criteria
- `rg -n 'declared_type|mcp_dedup_metrics.WARNING_FRACTION|^WARNING_FRACTION' scripts tests` returns no hit.
- `uv run pytest tests/shared`, ruff, mypy, and lint-imports pass.

## Testing Expectations
- Run `uv run pytest tests/shared/test_config_field_types.py tests/shared/test_mcp_dedup_metrics.py tests/shared/test_capacity_metrics.py`.

## Documentation Impact
N/A: no document names either symbol.

## Out of Scope
- Dedup state vocabularies and the metrics adapter.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change to these two definitions.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-170228
- **Related target files**: `scripts/shared/mcp_dedup_metrics.py`, `scripts/shared/capacity_metrics.py` (comment only), `scripts/shared/config_field_types.py`, `tests/shared/test_config_field_types.py`

## Verification (adversarial, 2026-12-25)
- Confirmed: the alias has no reader; `declared_type` is read only by three assertions in `tests/shared/test_config_field_types.py`. `FieldRule` keys two dicts; every rule keeps a distinct `name`, so lookup is unchanged.
