# Remove unused audit store members and fix stale docstrings

## Priority
Low

## Summary
Several members and parameters are used only by tests or not at all.

## Background
- `PROTECTED_REASONS`, `capacity.sample(data_dir=)`, `StoreIdentity.marker_name`, `ResolveResult.run_id` and `operation_id`, `run_resolve(run_id=)`, and `client.UnavailableWriter` have no production use.
- `maintenance_protocol.py` says seven kinds but has eight; `identity.py` states an old `user_version`.

## Problem
Unused surface and stale docstrings.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the members, moving the unavailable-writer double into its test, and fix the docstrings.

## Target Files or Areas
- `scripts/audit_store/retention.py`
- `scripts/audit_store/capacity.py`
- `scripts/audit_store/identity.py`
- `scripts/audit_store/maintenance_resolve.py`
- `scripts/audit_store/client.py`
- `scripts/audit_store/maintenance_protocol.py`
- `scripts/audit_store/writer_server.py` (passes `run_id` to `run_resolve`)

## Required Changes
- Remove the members and update tests.
- Correct both docstrings.

## Constraints
- Production unavailable-writer behavior (SocketWriter) is unchanged.

## Acceptance Criteria
- No production reference to a removed name remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Generated reference if affected.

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
- **Generated at**: 20261223-235647
- **Related target files**: `scripts/audit_store/retention.py`, `scripts/audit_store/capacity.py`, `scripts/audit_store/identity.py`, `scripts/audit_store/maintenance_resolve.py`, `scripts/audit_store/client.py`, `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/writer_server.py`
