# Split StartupValidationPipeline.check_services into stage functions

## Priority
Low

## Summary
`check_services` holds readiness, tool discovery, and RAG consistency inline. Give each stage its own function, as the embedding and mandatoriness checks already have.

## Background
`startup_validation.py` already uses `_check_embedding_dimensions` and `_check_component_mandatoriness`.
Verification (2026-12-23, adversarial re-check): Confirmed. check_services() holds readiness, tool discovery and RAG consistency inline; tests patch module-level names in agent.startup_validation that the extraction keeps.

## Problem
`Explicit in code`: one method contains three stages, their exception handling, the executor and timeout handling for RAG, and the early returns between stages.

## Reason for Change
Stage ordering and skip rules are hard to read, and a stage cannot be tested alone.

## Implementation Intent
Extract one function per stage; keep `check_services` as the ordered list with its early returns.

## Target Files or Areas
- scripts/agent/startup_validation.py

## Required Changes
- Extract readiness, discovery, and RAG consistency stages.

## Constraints
Behavior must not change. Keep the single posture observation shared by readiness and discovery, the skip rules, and cancellation handling that sets the stop event.

## Acceptance Criteria
- `check_services` contains only stage calls and skip conditions.
- Existing startup validation tests pass; patch targets still resolve.

## Testing Expectations
`uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal cleanup. Regenerate the generated API reference with `tools/generate_reference_table.py` if it lists a removed symbol.

## Out of Scope
Changing severities, messages, or MCP discovery internals.

## Dependencies
Do after startref013, which edits the same file (startref012 is closed with no code change).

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
- **Generated at**: 20261223-002434
- **Related target files**: scripts/agent/startup_validation.py
