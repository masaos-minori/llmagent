# Delete or adopt the unused `RetrievalMode` enum

## Priority
Low

## Summary
`RetrievalMode` has no consumer and its values do not match the strings the code records.

## Background
`memrev010` deferred this name until the `/stats` work (`memrev005`) landed; both are done and the enum is still there.

Verification 2026-12-23: **Confirmed.** `memrev010` deferred the deletion to `memrev005`, which kept bare strings and added no typed mode; `memrev012` lists the choice as still open. The only other mention is the pointer docstring in `agent/shared/__init__.py`.

## Problem
`enums.RetrievalMode` is listed in the manifest and a package docstring, while `HybridRetriever.last_retrieval_mode` and `MemoryServices.get_activation_mode` use other bare strings (Explicit in code).

## Reason for Change
A published vocabulary that is wrong invites incorrect use.

## Implementation Intent
Delete it, or replace it with one typed mode that matches the recorded strings.

## Target Files or Areas
- `scripts/agent/memory/enums.py`
- `scripts/agent/shared/__init__.py`
- `registry/manifests/memory_api.yaml`
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

## Required Changes
- Record the choice.
- Apply it and update the docstring pointer, manifest and reference table.

## Constraints
N/A: no constraint beyond preserving existing behavior

## Acceptance Criteria
- No enum without a consumer remains.

## Testing Expectations
Memory tests, registry and docs checks.

## Documentation Impact
Regenerated reference table.

## Out of Scope
`/stats` label wording.

## Dependencies
N/A: none

## Unresolved Questions
Delete or type the mode strings: owner preference; deletion is the smaller change.

## AI Implementation Instruction
Prefer deletion unless the owner asks for a typed mode.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003120
- **Related target files**: `scripts/agent/memory/enums.py`, `scripts/agent/shared/__init__.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`
