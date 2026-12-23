# Remove snippet rejection state that cannot occur

## Priority
Low

## Summary
`FilteredSnippet` allows a missing text and a reason that are never produced.

## Background
- The only constructor always passes a string and no reason; no memory code reads the reason.

## Problem
Callers carry branches for an impossible state.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Make the text required, drop the reason and the two None branches.

## Target Files or Areas
- `scripts/agent/memory/snippet_filter.py`
- `scripts/agent/memory/extract.py`
- `scripts/agent/memory/injection.py`

## Required Changes
- Tighten the type, remove `reason` and the two None branches.
- Correct the `filter_pii` docstring and the extraction docstring that mention rejected or refused snippets.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- mypy passes and no `reason` field remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None: the generated memory reference shows only class and function names that do not change.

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
- **Generated at**: 20261223-235109
- **Related target files**: `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/injection.py`
