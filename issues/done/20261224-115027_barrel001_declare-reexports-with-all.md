# Declare re-exported names so strict mypy resolves them

## Priority
Low

## Summary
Re-exporting modules without `__all__` cause 27 `attr-defined` errors under `mypy --strict`.

## Background
- `uv run mypy --no-namespace-packages --strict scripts/` reports 128 errors; 27 are `attr-defined`.
- The errors point at nine modules: `agent/tool_policy.py`, `audit_store/maintenance_protocol.py`, `mcp_servers/dispatch.py`, `mcp_servers/github/github_models_issues.py`, `mcp_servers/github/github_models_pull_requests.py`, `mcp_servers/mdq/indexer.py`, `mcp_servers/shell/shell_error_codes.py`, `rag/ingestion/crawler_utils.py`, `shared/mcp_health_contract.py`.
- `agent/context_budget_gate.py` has the single `comparison-overlap` error, tracked separately.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed 27 errors, but in nine modules; `shared/llm_types.py`, named by the Issue, is not among them.
- Not confirmed: the Issue's claim that these errors hide real ones; no real missing attribute was found.

## Problem
The errors hide any real missing-attribute error under strict checking.

## Reason for Change
The fix is mechanical and removes about a fifth of the strict errors.

## Implementation Intent
Declare `__all__`, or import from the defining module.

## Target Files or Areas
- `scripts/mcp_servers/dispatch.py`
- `scripts/audit_store/maintenance_protocol.py`
- `scripts/agent/tool_policy.py`

## Required Changes
- List the 27 sites from the mypy output and fix each.

## Constraints
- Do not turn `strict` on in this change.

## Acceptance Criteria
- Strict mypy reports no `attr-defined` error under `scripts/`.
- The default mypy run stays clean.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None: no behavior change.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115027
- **Related target files**: `scripts/mcp_servers/dispatch.py`, `scripts/audit_store/maintenance_protocol.py`, `scripts/shared/llm_types.py`, `scripts/agent/tool_policy.py`
