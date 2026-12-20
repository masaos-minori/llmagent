# Reference the shared fallback write scope in the debug bucket label

## Priority
Low

## Summary
`tool_run_recorder._dag_bucket_label` still hardcodes `("global:write",)` as the fallback bucket label while the scheduler now uses the shared `shared.resource_scope` constants. The mcpcallrev003 acceptance criterion "global:write is defined in exactly one module" is therefore not fully met; the remaining literal is debug-label-only but invites value drift.

## Background
`issues/done/20261219-215123_mcpcallrev003_duplicate-write-scope.md` consolidated the write-scope duplication: `scripts/agent/tool_scheduler.py` now imports `_FALLBACK_WRITE_SCOPE` and `_scopes_conflict` from `shared.resource_scope`. `scripts/agent/tool_run_recorder.py` `_dag_bucket_label` keeps `scopes = spec.resource_scopes or ("global:write",)` in its debug bucket label. The landmine is divergence: if the shared fallback constant ever changes, the debug label silently misreports scheduling buckets.

## Problem
A settled single-source rule has one leftover literal; today harmless (debug output only), but it is the exact duplication shape mcpcallrev003 removed elsewhere.

## Reason for Change
Complete a landed acceptance criterion rather than open new design work.

## Implementation Intent
Import the shared fallback constant (or a public equivalent — see the private-name question below) into `tool_run_recorder.py` and use it in `_dag_bucket_label`.

## Target Files or Areas
- `scripts/agent/tool_run_recorder.py` (`_dag_bucket_label`)
- `scripts/shared/resource_scope.py` (reference; only if a public accessor is chosen)

## Required Changes
- Literal replaced by the shared constant reference.
- Debug-label tests (if any assert the label string) stay green.

## Constraints
- If importing a private name from `shared.resource_scope` is the concern (agent modules already import `_FALLBACK_WRITE_SCOPE`/`_scopes_conflict` — owner question recorded in the pass 6 review), this issue may introduce a public alias instead; either choice satisfies the criterion.
- Label output text unchanged.

## Acceptance Criteria
- `rg 'global:write' scripts/agent/tool_run_recorder.py` returns nothing.

## Testing Expectations
Targeted pytest on the recorder test module if present; otherwise import-graph check. No full-suite run.

## Documentation Impact
None expected.

## Out of Scope
The broader private-name cross-module import question (`_FALLBACK_WRITE_SCOPE`, `_scopes_conflict`, `mcp_health._probe_mcp_health_detail`), recorded in the review record for an owner decision.

## Dependencies
- `issues/done/20261219-215123_mcpcallrev003_duplicate-write-scope.md` (landed) — the criterion this completes.

## Unresolved Questions
- Whether cross-module private-name imports should be publicized (shared owner decision; this issue works either way).

## AI Implementation Instruction
One-liner substitution plus, only if the owner chooses, the public alias. No scheduler behavior change.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-025654
- **Related target files**: `scripts/agent/tool_run_recorder.py`, `scripts/shared/resource_scope.py`
