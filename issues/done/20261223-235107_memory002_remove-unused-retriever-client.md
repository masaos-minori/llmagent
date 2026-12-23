# Remove the write-only retriever embedding client

## Priority
Low

## Summary
`HybridRetriever.embed_client` is assigned and never read.

## Background
- `rg -n 'retriever\.embed_client|\.embed_client\b' scripts tests` finds only the assignment.

## Problem
Dead constructor parameter.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the parameter, attribute, and factory argument.

## Target Files or Areas
- `scripts/agent/memory/retriever.py`
- `scripts/agent/factory.py`

## Required Changes
- Remove them, and the `EmbeddingClient` import that `retriever.py` then no longer needs.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None: the generated memory reference lists `HybridRetriever` without its constructor signature.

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
- **Generated at**: 20261223-235107
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/factory.py`
