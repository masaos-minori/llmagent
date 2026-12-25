# Remove the unused MemoryServices store member and duplicate extraction limit

## Priority
Low

## Summary
Delete `MemoryServices.store`, which nothing reads, and `ExtractionPolicy.max_entries`, which duplicates `max_events_per_session`.

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/agent/memory/`.

## Problem
- `scripts/agent/memory/services.py` `MemoryServices.__init__` takes and stores `store`; `rg '\.store\b' scripts/agent` shows no read of this member (the other matches are `MaintenanceJob.store`). `MemoryIngestionService` receives the `MemoryStore` directly from `_build_memory_services` in `scripts/agent/factory.py`.
- `scripts/agent/memory/extract.py` `extract_memories` caps one call at `min(policy.max_events_per_session, policy.max_entries)`. Both bound the same list. `_build_memory_services` sets both from `memory_max_events_per_session`, and both defaults are 20 (`MAX_ENTRIES` in `scripts/agent/memory/extract.py`, `MEMORY_MAX_EVENTS_PER_SESSION` in `scripts/shared/memory_defaults.py`).

## Reason for Change
Unused wiring and a second knob for one limit make the memory configuration look richer than it is.

## Implementation Intent
Keep `max_events_per_session` (the configured key) and remove the other two elements with their test references.

## Target Files or Areas
- `scripts/agent/memory/services.py`
- `scripts/agent/memory/extract.py`
- `scripts/agent/factory.py`
- `tests/agent/memory/test_memory_layer.py`
- `tests/agent/memory/test_memory_extract.py`
- `tests/agent/test_agent_factory.py`

## Required Changes
- Remove the `store` parameter, attribute, and import from `MemoryServices`, and the `store=` argument in the factory and tests.
- Remove `ExtractionPolicy.max_entries` and `MAX_ENTRIES`; slice by `max_events_per_session`.
- Fix the `extract.py` module docstring line that names both caps.
- Replace `test_per_call_cap_is_separate_from_the_session_limit` with a check of the single cap, and drop the `max_entries` assertion in the factory test.

## Constraints
- Production behavior is unchanged: the effective cap stays `memory_max_events_per_session`.
- The configuration key and its validator are unchanged.

## Acceptance Criteria
- `rg -n 'max_entries|MAX_ENTRIES' scripts/agent tests/agent` returns nothing.
- `MemoryServices` has no `store` attribute.
- Memory and factory tests pass.

## Testing Expectations
`uv run pytest tests/agent/memory tests/agent/test_agent_factory.py`, ruff, mypy, lint-imports.

## Documentation Impact
Check the `MemoryServices` section of `docs/23_agent/agent_12_reference-api.md`; its `Callee: MemoryStore` line should stay true only if reworded to the ingestion path. Regenerate reference tables if drift is reported.

## Out of Scope
- `MemoryStore` itself.
- Other `MemoryServices` members.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Remove only the two elements and their direct references.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164714
- **Related target files**: `scripts/agent/memory/services.py`, `scripts/agent/memory/extract.py`, `scripts/agent/factory.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/test_agent_factory.py`
