# Remove the unread ServiceWarning.url field

## Priority
Low

## Summary
Delete `ServiceWarning.url`, which production code writes but never reads.

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/agent/shared/`.

## Problem
`scripts/agent/shared/health_models.py` `ServiceWarning` has a `url` field. `scripts/agent/services/mcp_health.py` fills it at every construction site, and `_capability_warning` and `_posture_warning` take a `url` parameter only for that. Readers use `label` and `message` (`check_service_health`, `remediation_for`, `HealthCheckResult.warning_messages`, `scripts/agent/startup_validation.py`). The only read of `.url` on a warning is `test_warning_carries_the_configured_url` in `tests/agent/test_mcp_health_posture.py` (`rg -n 'warnings\[0\]\.url|errors\[0\]\.url' scripts tests`).

## Reason for Change
The field suggests the URL reaches the operator through it; it reaches the operator only inside `message` where that is intended.

## Implementation Intent
Remove the field and the parameters and lookups that exist only to fill it.

## Target Files or Areas
- `scripts/agent/shared/health_models.py`
- `scripts/agent/services/mcp_health.py`
- `tests/agent/test_mcp_health_posture.py`
- `tests/agent/test_startup_memory_failures.py`
- `tests/agent/test_startup_severity_classification.py`

## Required Changes
- Remove `ServiceWarning.url`.
- Remove the `url` arguments at construction sites, the `url` parameters of `_capability_warning` and `_posture_warning`, and the server URL lookup in `_check_postures`.
- Update the tests; delete `test_warning_carries_the_configured_url`.

## Constraints
- All warning and error messages, including the URLs inside `message`, stay as they are.
- Ordering of errors and warnings is unchanged.
- The removed lookup in `_check_postures` cannot raise today: `gates` is built from the same `mcp_servers` mapping by `collect_server_postures`.

## Acceptance Criteria
- `ServiceWarning` has only `label` and `message`.
- No assertion on messages or labels changes.
- The listed tests and mypy pass.

## Testing Expectations
`uv run pytest tests/agent`, ruff, mypy, lint-imports.

## Documentation Impact
Regenerate reference tables if `tools/generate_reference_table.py --check` reports drift.

## Out of Scope
- Readiness classification.
- `McpHealthProbeResult` and `StartupValidationResult`.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not change any message string.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164715
- **Related target files**: `scripts/agent/shared/health_models.py`, `scripts/agent/services/mcp_health.py`, `tests/agent/test_mcp_health_posture.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/test_startup_severity_classification.py`
