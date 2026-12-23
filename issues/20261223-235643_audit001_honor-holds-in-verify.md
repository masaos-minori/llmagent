# Honor legal holds when verifying one audit stream

## Priority
Medium

## Summary
Single-stream verify reports a held gap as an ordinary sequence gap.

## Background
- `AuditWriterServer._execute` calls `verify_stream` without `covered`; only `verify_all` computes hold coverage.
- `covered_by_hold` in `integrity.py` and `_covered_by_hold` in `retention.py` have the same body.

## Problem
The reason label differs between full and single-stream verify.

## Reason for Change
It is an audit reporting defect found during review.

## Implementation Intent
Let `verify_stream` read hold scopes itself and keep one coverage function.

## Target Files or Areas
- `scripts/audit_store/integrity.py`
- `scripts/audit_store/retention.py`

## Required Changes
- Remove the `covered` parameter and the duplicate function.
- Add a held-stream test through `verify_stream`.

## Constraints
- Gap detection is unchanged; only the reason label changes. Preserve ADR-018 invariants.

## Acceptance Criteria
- A held stream reports `protected_gap` through both verify paths.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None found.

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
- **Generated at**: 20261223-235643
- **Related target files**: `scripts/audit_store/integrity.py`, `scripts/audit_store/retention.py`
