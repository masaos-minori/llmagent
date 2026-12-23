# Delete the memory exception classes nothing raises or catches

## Priority
Low

## Summary
`EmbeddingTransportError`, `EmbeddingProtocolError` and `ExtractionError` have no user.

## Background
Verification 2026-12-23: **Confirmed.** The classes come from an early plan (`plans/done/20260611-145039_plan.md`); the embedding client later adopted `EmbeddingResult`. No script or test references them.

## Problem
The three classes in `scripts/agent/memory/exceptions.py` appear only in their definition, the API manifest and the generated reference; the embedding client reports failures through `EmbeddingResult` (Explicit in code).

## Reason for Change
The published API suggests failure modes a caller could catch.

## Implementation Intent
Delete the classes and their manifest entries.

## Target Files or Areas
- `scripts/agent/memory/exceptions.py`
- `registry/manifests/memory_api.yaml`
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md`

## Required Changes
- Remove the three classes.
- Remove manifest entries and regenerate the reference table.

## Constraints
N/A: no constraint beyond preserving existing behavior

## Acceptance Criteria
- `rg` for the three names returns no live match.

## Testing Expectations
Memory tests, documentation and registry checks.

## Documentation Impact
Regenerated reference table.

## Out of Scope
The three remaining memory exceptions.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Search scripts, tests, docs, registry and tools before deleting.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003117
- **Related target files**: `scripts/agent/memory/exceptions.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`
