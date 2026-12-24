# resolve_store cannot resolve a corrupt dedup store

## Priority
High

## Summary
Refuse a non-SQLite or malformed dedup store with the typed `DedupStoreError`, so the operator resolution can archive and recreate it.

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
Observed: for a file of non-SQLite bytes, both `DedupStore(path)` and `resolve_store(path)` raise `sqlite3.DatabaseError: file is not a database`. `resolve_store` catches only `DedupStoreError` from its probe, so the one operation that can replace the store fails on it.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Change only the responsibility named here, with a test for each behaviour that changes.

## Target Files or Areas
- `scripts/shared/mcp_dedup.py`
- `tests/shared/test_mcp_dedup_identity.py`

## Required Changes
- Make `DedupStore.__init__` raise `DedupStoreError("legacy_or_unverified", ...)` when opening or classifying raises `sqlite3.DatabaseError` that is not `sqlite3.OperationalError`.
- Close the connection on that path.

## Constraints
A lock or I/O error (`OperationalError`) must never lead to archiving.

## Acceptance Criteria
- Opening a corrupt file raises `DedupStoreError`.
- `resolve_store` archives the corrupt file and creates a healthy store.
- A locked or unopenable store still raises `sqlite3.OperationalError` and is not archived.

## Testing Expectations
Unit tests for the three criteria; ruff, mypy, pytest.

## Documentation Impact
None expected: the documented resolution already covers an unreadable store; verify the MCP dedup documents.

## Out of Scope
The resolution sequence, archive naming and marker semantics.

## Dependencies
`issues/20261224-111440_dedup001_resolve-store-branch-pins.md` touches the same function and tests; independent, either order.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change minimal. Do not edit `scripts/agent/`; another session is changing it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-235801
- **Related target files**: `scripts/shared/mcp_dedup.py`, `tests/shared/test_mcp_dedup_identity.py`
