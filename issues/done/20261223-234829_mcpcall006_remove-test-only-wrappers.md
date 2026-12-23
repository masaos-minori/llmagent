# Remove test-only approval and audit wrappers

## Priority
Low

## Summary
`check_approval` and `append_event_async` have no production caller.

## Background
- Tests call them; production calls the underlying approval and append paths. A runtime document names `check_approval` as running preflight.

## Problem
Tests exercise a path production does not use.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Point the approval tests at `_decide_approval` through one shared test helper and the ordering tests at the append worker (`append_executor()` with `_append_core`, the submission `append_event` makes), then delete the wrappers. Keep the append ordering coverage.

## Target Files or Areas
- `scripts/agent/tool_approval.py`
- `scripts/agent/tool_audit.py`

## Required Changes
- Move the tests to the live functions.
- Delete the wrappers.
- Correct the documents.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference to the wrappers remains and ordering tests still exist.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Correct `docs/23_agent/agent_02_*` and `agent_06_02`.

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
- **Generated at**: 20261223-234829
- **Related target files**: `scripts/agent/tool_approval.py`, `scripts/agent/tool_audit.py`
