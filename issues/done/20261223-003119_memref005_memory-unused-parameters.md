# Remove unused parameters and attributes in memory retrieval, injection and dedup

## Priority
Low

## Summary
Several signatures carry inputs that are ignored or used only by tests.

## Background
Verification 2026-12-23: **Confirmed**, with target additions. `_recency_days` in question is `HybridRetriever`'s; `FtsRetriever._recency_days` is live. Tests assert `_build_filters` (`test_memory_retriever.py`), `HybridRetriever._recency_days` (same file) and call `_find_exact_hash_duplicate` without an index (`test_memory_layer.py`). `agent_08_01` cites `_canonical_dedup_threshold()`.

## Problem
`retriever._build_filters` ignores both arguments; `HybridRetriever._recency_days` is stored and never read; `InjectionPolicy.format_prefix_episodic` is never applied (snippets are labelled by `label_as_past_observation`); production always passes a dedup index, so the index-less path of `_find_exact_hash_duplicate` and `_build_dedup_index(exclude_event_id=...)` exist for tests only, and `_canonical_dedup_threshold` only returns a policy field (Explicit in code).

## Reason for Change
The signatures imply filtering and formatting options that do not exist.

## Implementation Intent
Delete the ignored inputs and make the dedup index a required argument.

## Target Files or Areas
- `scripts/agent/memory/retriever.py`
- `scripts/agent/memory/injection.py`
- `scripts/agent/memory/ingestion.py`
- `tests/agent/memory/test_memory_layer.py`
- `tests/agent/memory/test_memory_retriever.py`
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
- `tests/agent/memory/test_memory_injection_security.py`

## Required Changes
- Turn the filter builder into constants or drop its parameters.
- Remove the two unused attributes/fields.
- Require the index and remove the exclusion argument and threshold wrapper.
- Adjust tests and the `_canonical_dedup_threshold()` citation in `agent_08_01`.

## Constraints
SQL text, parameter order and dedup results must not change.

## Acceptance Criteria
- No listed parameter or attribute remains.
- Retrieval and dedup tests pass.

## Testing Expectations
Retriever, ingestion and injection tests.

## Documentation Impact
Regenerate the reference table if signatures are listed.

## Out of Scope
`last_retrieval_mode` (read by tests as a diagnostic seam; see `issues/20261223-003120_memref006_unused-retrieval-mode-enum.md`).

## Dependencies
After `issues/20261223-003115_memref001_ingestion-vector-disabled-abort.md`, which edits the same ingestion path.
After `issues/20261223-003116_memref002_dormant-snippet-trimming-stage.md`, which edits `injection.py` and states that it goes first.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Behavior-neutral cleanup.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003119
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/memory/injection.py`, `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_injection_security.py`
