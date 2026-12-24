# Record where stdlib json is allowed

## Priority
Low

## Summary
`rules/coding.md` requires `orjson`, but 13 files under `scripts/` import `json`.

## Background
- They include `mcp_servers/dispatch.py` and `shared/mcp_dedup_rows.py`, whose output is hashed or stored.
- No rule lists exceptions and no check detects a new use.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Refuted the count: 13 files import `json`, not 15; the other two matches were `jsonschema`.
- Parsing uses are not incidental: stdlib `json.loads` accepts `NaN` and large integers that `orjson` rejects, so converting them changes what a request may contain.

## Problem
A reader cannot tell a required canonical form from an oversight, and converting one could change stored hashes.

## Reason for Change
The rule and the code disagree.

## Implementation Intent
Classify each use, convert the incidental ones, and record the rest.

## Target Files or Areas
- `rules/coding.md`
- `scripts`

## Required Changes
- Classify the 13 files.
- Convert only uses whose bytes are never stored, hashed, or compared.

## Constraints
- Do not change any persisted or hashed byte form.

## Acceptance Criteria
- Every remaining `json` import is covered by a written exception.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
`rules/coding.md`.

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
- **Generated at**: 20261224-115033
- **Related target files**: `rules/coding.md`, `scripts`
