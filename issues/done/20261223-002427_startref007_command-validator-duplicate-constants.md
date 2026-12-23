# Keep one definition of the command and protected-env sets

## Priority
Low

## Summary
The allowed-command set and the protected-environment set are each written twice. Keep one definition of each.

## Background
`http_lifecycle_command_validator.py` owns the security constants; the launch specification imports the protected set from it.
Verification (2026-12-23, adversarial re-check): Confirmed. Both sets are literal duplicates, launch_spec.py already imports the module constant, and neither CommandValidator.PROTECTED_ENV_VARS nor _protected_env_vars is read. Minor correction: test_http_lifecycle_integration.py references none of the removed symbols; only test_lifecycle.py patches _ALLOWED_COMMANDS and needs another seam (for example an injected CommandValidator). The allowlist only takes effect in permissive command mode.

## Problem
`Explicit in code`: `HttpServerLifecycleManager._ALLOWED_COMMANDS` repeats `_DEFAULT_ALLOWED_COMMANDS`, and `CommandValidator.PROTECTED_ENV_VARS` repeats `_DEFAULT_PROTECTED_ENV_VARS`. `CommandValidator` stores `_protected_env_vars` and no production code reads it, so its `protected_env_vars` argument has no effect on validation.

## Reason for Change
A change to one copy of a security list can silently miss the other.

## Implementation Intent
Remove the duplicates and the ineffective constructor argument, keeping the module constants as the only source.

## Target Files or Areas
- scripts/agent/http_lifecycle_command_validator.py
- scripts/agent/http_lifecycle.py
- tests/agent/test_lifecycle.py

## Required Changes
- Use `_DEFAULT_ALLOWED_COMMANDS` instead of the class copy in the manager.
- Remove `PROTECTED_ENV_VARS`, `_protected_env_vars`, and the unused argument if no caller needs them.
- Retarget tests that patch the removed class attribute.

## Constraints
The set contents and confinement rules must not change.

## Acceptance Criteria
- Each set is defined once.
- Command-validator and env-allowlist tests pass.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal cleanup. Regenerate the generated API reference with `tools/generate_reference_table.py` if it lists a removed symbol.

## Out of Scope
Changing what is allowed or protected.

## Dependencies
N/A: none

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
- **Generated at**: 20261223-002427
- **Related target files**: scripts/agent/http_lifecycle_command_validator.py, scripts/agent/http_lifecycle.py, tests/agent/test_lifecycle.py, tests/agent/test_http_lifecycle_integration.py
