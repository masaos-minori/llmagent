# Add an index on messages by session

## Priority
Medium

## Summary
Queries and cascade deletes by `session_id` must not scan the whole `messages` table.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: the `messages` table (`scripts/db/schema_sql.py:104`) declares no index on `session_id`; the session schema indexes `session_diagnostics` but not `messages`.
- `Operationally observed` (query plan in a temporary database): the fetch query plans a `SCAN messages`.

## Problem
Load, list, and purge cost grows with the total history of all sessions, and the synchronous calls block the event loop.

## Reason for Change
The table only grows, so latency increases over the life of the installation.

## Implementation Intent
Add a composite index matching the access pattern, with a decided path for existing databases.

## Target Files or Areas
- `scripts/db/schema_sql.py`
- `scripts/db/create_schema.py`
- `scripts/shared/schema_fingerprint.py`

## Required Changes
- Add an index on `(session_id, message_id)`.
- Handle the schema fingerprint and existing databases.

## Constraints
The schema fingerprint check must keep accepting databases created by the new schema and must have a defined behaviour for old ones.

## Acceptance Criteria
- The query plan for fetching one session uses the index.
- Existing databases start without manual repair, or the required step is documented.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Update the session data-layer documentation and the deployment note if a migration step is needed.

## Out of Scope
Other tables and query rewrites.

## Dependencies
- `issues/20261224-111443_ddlcheck001_check-constraint-pins.md` also concerns schema definitions; no ordering required.

## Unresolved Questions
Needs confirmation: how an index-only change is applied to existing databases.

## AI Implementation Instruction
Do not change column definitions.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211810
- **Related target files**: `scripts/db/schema_sql.py`, `scripts/db/create_schema.py`, `scripts/shared/schema_fingerprint.py`
