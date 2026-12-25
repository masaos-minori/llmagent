# Refuse a search query that ends in an unpaired backslash

## Priority
Low

## Summary
`_resolve_search_query()` accepts a query ending in a backslash, which then precedes the `)` that closes the added group.

## Background
Commit `21a0cd18b` refuses unbalanced parentheses and quotes and checks both readings of a backslash.

## Problem
`_is_balanced("a \\", backslash_escapes=True)` returns True although the escape is still pending. `secret OR password \` becomes `(secret OR password \) repo:o/r`; under the escape reading the group is never closed, which is the regrouping the check is meant to refuse. Whether the GitHub search API then applies `repo:` to only part of the query is not confirmed.

Verification (2026-12-26): Confirmed against `_is_balanced()`.

## Reason for Change
The check states that both readings must be safe, and one of them is not.

## Implementation Intent
Return False when an escape is pending at the end of the text.

## Target Files or Areas
- `scripts/mcp_servers/github/github_service_security.py`
- `tests/mcp_servers/github/test_service_security.py`

## Required Changes
- Make `_is_balanced()` return `depth == 0 and not quoted and not escaped`.

## Constraints
Keep queries with paired backslashes working.

## Acceptance Criteria
- A query ending in one backslash is refused when `allow_global_search=false`.

## Testing Expectations
Unit test for the refused query and for a query ending in two backslashes.

## Documentation Impact
None.

## Out of Scope
`allow_global_search=true` behavior.

## Dependencies
N/A: none

## Unresolved Questions
How the GitHub search API parses an escaped parenthesis.

## AI Implementation Instruction
Reproduce the behavior with a failing test first, then make the smallest change in the listed files. Do not refactor unrelated code.

## Traceability
- **Workflow phase**: N/A: adversarial review of fix commits
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-074111
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`
