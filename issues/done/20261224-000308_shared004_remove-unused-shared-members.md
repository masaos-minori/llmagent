# Remove unused public members of shared modules

## Priority
Low

## Summary
Logger context methods, a control client call, and two constants have no production use.

## Background
- `set_context`, `clear_context`, `request_reconcile`, `POSTURE_STATUS_OK`, and `CAPABILITY_STATES` have no production caller.

## Problem
Documentation describes log correlation fields that never appear.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove them; keep the server reconcile route.

## Target Files or Areas
- `scripts/shared/logger.py`
- `scripts/shared/http_transport.py`
- `scripts/shared/security/posture_contract.py`
- `scripts/shared/mcp_health_contract.py`

## Required Changes
- Remove the members, the context filter, and `_JsonFormatter._CONTEXT_KEYS`, which nothing else sets.
- Switch the reconcile tests to a direct request.
- Correct the logging document.

## Constraints
- Log output of production code is unchanged.
- The server `/reconcile` route stays.

## Acceptance Criteria
- No reference remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/40_shared/shared_03_01_*` and `docs/21_rag/rag_05_03-logging.md`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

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
- **Generated at**: 20261224-000308
- **Related target files**: `scripts/shared/logger.py`, `scripts/shared/http_transport.py`, `scripts/shared/security/posture_contract.py`, `scripts/shared/mcp_health_contract.py`
