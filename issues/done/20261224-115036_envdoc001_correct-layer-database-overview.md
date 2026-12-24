# Add the audit layer and missing databases to rules/env.md

## Priority
Medium

## Summary
`rules/env.md` shows six layers and omits `audit_store` and three databases.

## Background
- `.importlinter` declares seven root packages including `audit_store`.
- The architecture and SQLite sections of `rules/env.md` list neither `audit_store` nor `audit.sqlite`, `mcp_dedup.sqlite`, or `mdq.sqlite`.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed: `.importlinter` has seven root packages; `rules/env.md` lists six and four databases.

## Problem
The canonical layer diagram is wrong, and other documents copy it.

## Reason for Change
Readers and agents plan changes from this file.

## Implementation Intent
Update the diagram, the layer table, and the database list.

## Target Files or Areas
- `rules/env.md`

## Required Changes
- Add the layer and the three databases with their DDL owners.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- The file matches `.importlinter` and the database owners in the code.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
`rules/env.md` itself.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115036
- **Related target files**: `rules/env.md`
