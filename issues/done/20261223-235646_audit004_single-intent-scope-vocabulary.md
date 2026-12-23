# Define the intent and hold scope vocabulary once

## Priority
Low

## Summary
Intent and hold-scope constants are defined twice.

## Background
- `INTENT_EVENT_TYPES` and `INTENT_OUTCOME` are in `writer_server.py` and `retention.py`; `SCOPE_ALL` and `SCOPE_STREAM_PREFIX` in `maintenance_protocol.py` and `retention.py`.

## Problem
Capacity refusal and purge protection can drift apart.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Keep one definition for each.

## Target Files or Areas
- `scripts/audit_store/events.py`
- `scripts/audit_store/maintenance_protocol.py`
- `scripts/audit_store/writer_server.py`
- `scripts/audit_store/retention.py`
- `scripts/mcp_servers/audit_reconciler.py`

## Required Changes
- Define the intent constants in `events.py` only; keep the scope constants in `maintenance_protocol.py`, the grammar owner, and import them into `retention.py`.
- Update imports.

## Constraints
- Values stay identical.

## Acceptance Criteria
- Each constant is defined once; import contracts pass.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None.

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
- **Generated at**: 20261223-235646
- **Related target files**: `scripts/audit_store/events.py`, `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/writer_server.py`, `scripts/audit_store/retention.py`, `scripts/mcp_servers/audit_reconciler.py`
