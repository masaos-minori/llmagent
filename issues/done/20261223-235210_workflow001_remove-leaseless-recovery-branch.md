# Remove the lease-less attempt recovery branch

## Priority
Low

## Summary
Stale attempt recovery still handles attempts without a lease, which the schema forbids.

## Background
- The attempts table declares `owner_id` and `lease_expires_at` NOT NULL, so the branch for a missing lease cannot run.

## Problem
Leftover compatibility code from before the lease columns were required.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Parse the lease unconditionally and type it as a string.

## Target Files or Areas
- `scripts/agent/workflow/recovery_ops.py`
- `scripts/agent/workflow/state_store.py`
- `scripts/agent/workflow/models.py`

## Required Changes
- Remove the branch and the lease-less wording.
- Update the recovery tests' seeds and docstrings.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No lease-less branch or wording remains under `scripts/agent/workflow/`; recovery tests pass.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None: the lease-less sentence in `agent_03_03` states that such rows do not exist and stays accurate.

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
- **Generated at**: 20261223-235210
- **Related target files**: `scripts/agent/workflow/recovery_ops.py`, `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/models.py`
