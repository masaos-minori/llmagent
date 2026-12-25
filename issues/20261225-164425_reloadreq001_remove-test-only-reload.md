# Remove the test-only ConfigReloadRequest entry point

## Priority
Medium

## Summary
Make `apply_config_dict` the single reload entry point by removing `apply_config`, `_req_to_dict`, and `ConfigReloadRequest`.

## Background
`apply_config(req)` came with the DTO refactor (commit `92890116d`). The `/reload` command later passes the raw payload to `apply_config_dict`, and the candidate build (`build_agent_config`) applies the declared type rules.

## Problem
`Explicit in code`: `rg -n 'ConfigReloadRequest|\.apply_config\(req' scripts` finds only the definition, `agent/services/config_reload.py`, and its models module; `agent/commands/cmd_config.py` calls `apply_config_dict` only. The second entry point and its shape checks are used by `tests/agent/services/test_config_reload.py` and related tests.

## Reason for Change
Two entry points with separate type checks obscure which validation protects a reload.

## Implementation Intent
Delete the unused path and move the tests that exercise reload behavior to `apply_config_dict` with the flat payload.

## Target Files or Areas
- `scripts/agent/services/config_reload.py`
- `scripts/agent/services/models.py`
- `tests/agent/services/test_config_reload.py`
- `tests/agent/services/test_config_reload_transaction.py`
- `tests/agent/services/test_config_pending_state.py`
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

## Required Changes
- Remove `apply_config`, `_req_to_dict`, `ConfigReloadRequest`, and imports that become unused in `services/models.py`.
- Rewrite range-rejection tests to call `apply_config_dict`; delete tests that only cover the DTO shape.
- Correct the `masked_fields` sentence in the configuration document and the module docstring.

## Constraints
- `/reload` behavior, its outcome report, and its error types must not change.
- Every rejection that matters to `/reload` must still be covered by a test through `apply_config_dict`, including a non-list `masked_fields`.

## Acceptance Criteria
- `rg -n 'ConfigReloadRequest|_req_to_dict' scripts tests docs` returns nothing.
- Reload tests pass, including one that rejects a non-list `masked_fields`.

## Testing Expectations
`uv run ruff check scripts/ tests/`, `uv run ruff format --check scripts/ tests/`, `uv run mypy scripts/`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/agent`.

## Documentation Impact
Update the `masked_fields` statement. Regenerate the generated reference tables; `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` must pass.

## Out of Scope
- Changes to the candidate, prepare, or commit phases.

## Dependencies
N/A: none

## Unresolved Questions
- Verify while implementing that each shape rule of the DTO (mapping sections, `masked_fields` list) is enforced by the candidate build or is unreachable from `/reload`.

## AI Implementation Instruction
Do not loosen any validation reachable from `/reload`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164425
- **Related target files**: scripts/agent/services/config_reload.py, scripts/agent/services/models.py, tests/agent/services/test_config_reload.py, tests/agent/services/test_config_reload_transaction.py, tests/agent/services/test_config_pending_state.py, docs/23_agent/agent_08_01_configuration-loading-agent-config.md
