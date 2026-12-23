# Stop copying unusable session sidecar files during rotation

## Priority
Medium

## Summary
Rotation copies WAL and SHM files under names that restore and cleanup never read.

## Background
- Rotation names the copies without the `.sqlite` part; restore looks for `.sqlite-wal` and the retention sweep globs `session_*.sqlite`.
- The main copy comes from the SQLite backup API and is already consistent.

## Problem
Conversation data accumulates in files nothing uses or deletes.

## Reason for Change
It is a data handling defect found during review.

## Implementation Intent
Delete the sidecar copy code; do not repair the naming.

## Target Files or Areas
- `scripts/db/rotation.py`

## Required Changes
- Remove the suffix constant, both helpers, and the session branch.
- Remove the sidecar tests, keeping the archive content test, and fix the docstring.

## Constraints
- The backup-API copy is unchanged.
- Do not delete existing files on hosts; mention them in the documentation.

## Acceptance Criteria
- Rotation produces one archive file per database.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Note in `docs/41_db/` that older sidecar copies need manual removal.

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
- **Generated at**: 20261224-000123
- **Related target files**: `scripts/db/rotation.py`
