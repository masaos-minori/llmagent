# Route /session stats through the DbSessionOps instance the mixin already owns

## Priority
Low

## Summary
`_SessionMixin` holds a `DbSessionOps` (which caches one `DbMaintenanceService`) and routes `health` through it, but `_db_session_stats` constructs a fresh `DbMaintenanceService` directly, so the mixin carries two Session-maintenance service objects and `stats` is the only maintenance entry that bypasses the object documented as carrying every run.

## Background
`scripts/agent/commands/db_session_ops.py` `DbSessionOps._service_for_call` caches one `DbMaintenanceService`. `scripts/agent/commands/cmd_session.py` `_db_session_stats` constructs `DbMaintenanceService(...)` inline; in the `_cmd_session` dispatch table `health` runs through `self._db_session_ops.health()` while `stats` runs through `_db_session_stats`, and `DbSessionOps` exposes no `stats` method. Both paths are read-only and produce the same counters; no behavioral difference was observed.

## Problem
Ownership of Session maintenance access is split, and each registry construction builds a duplicate service object.

## Reason for Change
Single-owner seams are the repository's recurring architecture rule; a cached service object already exists for exactly this access.

## Implementation Intent
If `DbSessionOps` is confirmed as the owner, add a `stats()` passthrough on it and route the dispatch-table entry through the cached instance.

## Target Files or Areas
- `scripts/agent/commands/db_session_ops.py` (`stats` passthrough)
- `scripts/agent/commands/cmd_session.py` (`_db_session_stats`, dispatch table)
- `tests/agent/commands/test_agent_cmd_session.py`

## Required Changes
- `rg "DbMaintenanceService\(" scripts/agent/commands/cmd_session.py` returns nothing after the route.
- Stats output unchanged.

## Constraints
- Whether the duplicated construction is a lifecycle problem depends on what `DbMaintenanceService` holds (Unresolved Questions); the fix is safe under either answer.
- Output format of `/session stats` unchanged.

## Acceptance Criteria
- All Session maintenance entries in `_cmd_session` go through `DbSessionOps`.

## Testing Expectations
Targeted pytest on `tests/agent/commands/test_agent_cmd_session.py`. No full-suite run.

## Documentation Impact
None expected.

## Out of Scope
`RagMaintenanceService` construction sites; service constructor internals under `scripts/agent/services/`.

## Dependencies
- None.

## Unresolved Questions
- What `DbMaintenanceService` / `RagMaintenanceService` constructors hold (connections? state?) — decides whether the duplication is also a lifecycle defect (`Needs confirmation`).

## AI Implementation Instruction
Add the passthrough and reroute; do not change service construction semantics.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-031940
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/db_session_ops.py`
