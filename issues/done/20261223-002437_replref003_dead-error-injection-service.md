# Delete the unused ErrorInjectionService module

## Priority
Low

## Summary
`error_injection_service.py` has no production importer. Delete it with its tests.

## Background
ADR-019 lists it as a dead-code flag (zero production importers), not a merge candidate.
Verification (2026-12-23, adversarial re-check): Confirmed. No importer in scripts/, tools/ or deploy/, no string-based reference; only its own unit test imports it. ADR-019 names it by path as a zero-importer dead-code review case. The turn runner writes the mid-turn diagnostic itself.

## Problem
`Explicit in code`: no module under `scripts/` imports it. Its docstring says `llm_turn_runner.py` calls it, but `LLMTurnRunner._handle_llm_error` writes the diagnostic itself.

## Reason for Change
The false production claim has already misled an earlier plan into treating it as live.

## Implementation Intent
Delete the module and its unit test, then update the taxonomy and docstring baselines, manifest, generated reference, and the chaos-test section header.

## Target Files or Areas
- scripts/agent/error_injection_service.py
- tests/agent/test_error_injection_service.py
- tests/integration/test_robustness_chaos.py
- registry/manifests/agent_api.yaml

## Required Changes
- Delete the module and its test.
- Rename the `ErrorInjectionService` chaos section, which does not use the class.
- Regenerate references and baselines.

## Constraints
Do not change the diagnostic writing in the turn runner.

## Acceptance Criteria
- `rg -w ErrorInjectionService scripts tests tools registry docs` finds nothing.
- Validation gates pass.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`. Run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Generated reference row; ADR-019 inventory note if the owner wants it updated.

## Out of Scope
Other ADR-019 candidates.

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
- **Generated at**: 20261223-002437
- **Related target files**: scripts/agent/error_injection_service.py, tests/agent/test_error_injection_service.py, tests/integration/test_robustness_chaos.py, registry/manifests/agent_api.yaml
