# Merge small support modules into their consumers

## Priority
Low

## Summary
Four other small modules have a clear target.

## Background
- `otel_noop.py` belongs with `otel_tracer.py`, `config_errors.py` with `config_loader.py`, `tool_lifecycle.py` with `tool_transport_invoker.py`, and `count_table` of `db_maintenance.py` with `db/helper.py`.

## Problem
Small modules beside their consumers.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Merge each. The other small shared modules have several owners and stay.

## Target Files or Areas
- `scripts/shared/otel_noop.py`
- `scripts/shared/otel_tracer.py`
- `scripts/shared/config_errors.py`
- `scripts/shared/config_loader.py`
- `scripts/shared/tool_lifecycle.py`
- `scripts/shared/tool_transport_invoker.py`
- `scripts/shared/db_maintenance.py`
- `scripts/db/helper.py`
- `deploy/init_db.sh`

## Required Changes
- Merge, delete, and update imports, deploy script references, and documents.

## Constraints
- Stop for a merge that creates a cycle, breaks import layering, or breaches the module size limit.

## Acceptance Criteria
- `uv run lint-imports` and size checks pass.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/40_shared/shared_03_02_*`; no `docs/41_db/` document names the moved function.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
Shares files with the frozen plans of mcpcall003, mcpcall004, mcpboot003 to 006, agentboot001 to 003, repl004, session002, and workflow002; apply after them and after db005 and shared005.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-000310
- **Related target files**: `scripts/shared/otel_noop.py`, `scripts/shared/otel_tracer.py`, `scripts/shared/config_errors.py`, `scripts/shared/config_loader.py`, `scripts/shared/tool_lifecycle.py`, `scripts/shared/tool_transport_invoker.py`, `scripts/shared/db_maintenance.py`, `scripts/db/helper.py`, `deploy/init_db.sh`
