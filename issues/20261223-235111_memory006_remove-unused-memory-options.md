# Remove unused extraction and embedding status members

## Priority
Low

## Summary
An extraction parameter and three embedding status fields have no production use.

## Background
- `extract_memories(tool_call_id=)` is passed only by a test.
- Production reads only `enabled` and `circuit_open` of `EmbeddingClientStatus`; `fail_count`, `resets_in_sec`, and `local_only` are test-only.

## Problem
Unused surface.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the parameter and the three fields; keep the schema column and the local-only configuration check.

## Target Files or Areas
- `scripts/agent/memory/extract.py`
- `scripts/agent/memory/embedding_client.py`

## Required Changes
- Remove them and re-point the tests at the configuration check.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference to the removed members remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Generated reference.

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
- **Generated at**: 20261223-235111
- **Related target files**: `scripts/agent/memory/extract.py`, `scripts/agent/memory/embedding_client.py`
