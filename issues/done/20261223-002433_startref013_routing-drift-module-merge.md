# Merge routing_drift into startup_validation

## Priority
Low

## Summary
Fold the single-function module `services/routing_drift.py` into its only production importer.

## Background
ADR-019 lists `agent/services/routing_drift.py` as an approved merge candidate with `agent/startup_validation.py` as the target, subject to per-candidate owner approval.
Verification (2026-12-23, adversarial re-check): Confirmed. One production importer; the merged size is far below the module limit (about 16 KB of 32 KB). startref012 was closed without removing the check, so this issue stays. It remains blocked on the ADR-019 per-candidate owner approval. Other places that cite the path: docstring of shared/tool_registry.py, agent_10_01 (logger list), mcp_03_02, shared_03_01 (dated inventory), tools/check_docstrings_baseline.txt, tools/test_taxonomy_baseline.txt, tests/agent/shared/test_startup_validation_pipeline.py.

## Problem
`Explicit in code`: the module is under 2 KB, holds one function, and `startup_validation.py` is its only production importer.

## Reason for Change
Reduces indirection for a one-function module, per the accepted small-file policy.

## Implementation Intent
Move the function into `startup_validation.py` and retarget imports and patches.

## Target Files or Areas
- scripts/agent/startup_validation.py
- scripts/agent/services/routing_drift.py
- tests/agent/services/test_routing_drift.py
- tests/agent/shared/test_startup_validation_pipeline.py
- scripts/shared/tool_registry.py (docstring)
- tools/check_docstrings_baseline.txt, tools/test_taxonomy_baseline.txt

## Required Changes
- Move `check_routing_safety_tiers` and delete the module.
- Update tests, manifests, generated reference tables, and documents that cite the path (including the logger inventory).

## Constraints
Behavior must not change. The merged file stays under the module size limit. `lint-imports` must pass.

## Acceptance Criteria
- The module is gone and `rg` finds no old path in code or tests.
- `tools/check_module_size.py` and `lint-imports` pass.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`. Run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Path references in agent and MCP documents.

## Out of Scope
Changing the check's behavior.

## Dependencies
ADR-019 per-candidate owner approval. startref012 is closed (check retained); startref014 edits the same file afterwards.

## Unresolved Questions
Owner approval required by ADR-019.

## AI Implementation Instruction
Do not start without the recorded owner approval.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002433
- **Related target files**: scripts/agent/startup_validation.py, scripts/agent/services/routing_drift.py, tests/agent/services/test_routing_drift.py
