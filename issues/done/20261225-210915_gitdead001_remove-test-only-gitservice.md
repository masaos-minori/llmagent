# Remove test-only GitService._open_repo and unused pipeline stage members

## Priority
Low

## Summary
Delete git server members that no production code reads, and the test mocks that replace a method that is never called.

## Background
Write operations open the repository through `RepositoryState.snapshot()`.

## Problem
`rg _open_repo scripts` finds only its definition in `git_service.py`; `test_git_security_compliance.py` assigns or patches `svc._open_repo` in several tests, which therefore mock nothing. In `write_protection_pipeline.py`, `rg` over `scripts tests tools` finds no caller of `all_stages_succeeded` or `last_failed_stage`; failed stages are never recorded, so they can only return True and None.

## Reason for Change
Inert mocks make security tests look isolated when they are not, and the two properties suggest failure records that do not exist.

## Implementation Intent
Delete the method, the two properties, and `PipelineStage.failed` once nothing reads it.

## Target Files or Areas
- `scripts/mcp_servers/git/git_service.py`
- `scripts/mcp_servers/git/write_protection_pipeline.py`
- `tests/mcp_servers/git`

## Required Changes
- Remove `GitService._open_repo` and its direct test.
- Remove the inert `_open_repo` mocks from tests, keeping every assertion.
- Remove `all_stages_succeeded`, `last_failed_stage`, and `PipelineStage.failed`.

## Constraints
ADR-012 stage order and `INV-09` are unchanged. Keep `stages` and `record_stage` (tests assert stage order through them).

## Acceptance Criteria
- `rg -w '_open_repo|all_stages_succeeded|last_failed_stage' scripts tests` finds nothing.
- All git server tests pass with no assertion removed other than the deleted method's own test.

## Testing Expectations
`uv run pytest tests/mcp_servers/git`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Regenerate the generated reference if it lists these members.

## Out of Scope
Changing what the pipeline records or checks.

## Dependencies
Overlaps test files with `issues/20261225-203646_tmmcp003_clear-mypy-errors-in.md`; run one at a time.

## Unresolved Questions
Whether a test starts failing for an unrelated reason once an inert mock is removed; report it instead of weakening the test.

## AI Implementation Instruction
Verified 2026-12-25: each cited fact holds (`PipelineStage.failed` is read only by `last_failed_stage`). Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. Behavior-preserving.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210915
- **Related target files**: `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `tests/mcp_servers/git`
