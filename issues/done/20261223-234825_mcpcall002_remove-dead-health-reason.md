# Remove the unused health reason extractor

## Priority
Low

## Summary
`extract_health_reason` is dead but documented as the display logic.

## Background
- `rg` finds only its definition, its own tests, one document, and a manifest; the displayed reason comes from `_display_reason` in `services/mcp_status.py`.

## Problem
The document describes behavior that does not run.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the function and describe `_display_reason` (the first readiness reason code, or an empty string) instead. Keep the summarizers, which have other callers.

## Target Files or Areas
- `scripts/agent/shared/health_models.py`
- `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
- `registry/manifests/agent_api.yaml`

## Required Changes
- Delete the function and its test class.
- Rewrite the display-reason section.
- Update the manifest and regenerate the reference.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference to the function remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
This issue is partly a documentation correction.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
Implement after agentboot001 and agentboot003, which edit `health_models.py`, the manifest, and the generated reference.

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
- **Generated at**: 20261223-234825
- **Related target files**: `scripts/agent/shared/health_models.py`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `registry/manifests/agent_api.yaml`
