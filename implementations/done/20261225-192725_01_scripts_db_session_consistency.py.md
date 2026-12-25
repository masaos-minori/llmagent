## Goal
Return named results from the session consistency collectors.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: add the result types, remove aliases, generate placeholders.

## Assumptions
N/A: none

## Design decisions
- Define frozen `_CanonicalRelations` (new) and `_CanonicalValues` (new) whose field names equal the report fields, with zero defaults; pass `**asdict(...)` to the report. Use the shared vocabularies directly and build placeholders from their length (`# nosec B608`: only `?` is interpolated).

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/db/session_consistency.py`
### Procedure
Modify: add the result types, remove aliases, generate placeholders.
### Method
Edit in place; no behavior change.
### Details
Define frozen `_CanonicalRelations` (new) and `_CanonicalValues` (new) whose field names equal the report fields, with zero defaults; pass `**asdict(...)` to the report. Use the shared vocabularies directly and build placeholders from their length (`# nosec B608`: only `?` is interpolated).

### Companion test files
- `tests/db/test_session_consistency.py`
  - Procedure: Modify: drop the alias imports and alias tests; assert the enum values of the shared tuples.
  - Validation: `uv run pytest tests/db/test_session_consistency.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
Field names equal report names; per-counter tests exist.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/db -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
The alias `rg` returns nothing. `tests/db` passes.

## Out of Scope
Check rules and the fingerprint gate.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-192831 | 20261225-192831 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-192831 | 20261225-192831 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-192831 | 20261225-192831 | Implemented and verified |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-165433_dbsess001_return-named-results-from.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-192718_dbsess001_return-named-results-from.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-192725
- **Related target files**: `scripts/db/session_consistency.py`, `tests/db/test_session_consistency.py`
