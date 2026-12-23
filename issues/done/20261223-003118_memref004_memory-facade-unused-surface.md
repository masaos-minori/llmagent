# Remove the unreachable options of the `MemoryServices` facade

## Priority
Low

## Summary
The facade keeps a disable switch, a stored database configuration and an embedding-client fallback that production never uses.

## Background
Verification 2026-12-23: **Corrected** (the owner question is already answered). `plans/done/20261215-111239_memrev005_...` `REQ-003` requires that `/stats` print no memory line when the layer does not exist, so the code is right and the `disabled` wording in `agent_11_01` is wrong. The startup banner's `disabled` comes from configuration, not from the facade. No test passes `use_memory_layer`; tests do pass `db_config` and some omit `embedding_client`.

## Problem
The factory returns `None` instead of a facade when the layer is off and never passes `use_memory_layer`, so the `disabled` branch of `get_activation_mode` is unreachable. `_db_config` is stored and never read. The factory always passes `embedding_client`, so the `getattr(retriever, "embed_client")` fallback does not run. `/stats` omits the memory mode line when there is no facade, so the `disabled` label that `agent_11_01` says `/stats` prints is never shown (Explicit in code).

## Reason for Change
Two representations of a disabled layer and unused inputs.

## Implementation Intent
Make the embedding client a required argument and drop the switch and the stored configuration.

## Target Files or Areas
- `scripts/agent/memory/services.py`
- `scripts/agent/factory.py`
- `tests/agent/memory/test_memory_layer.py`
- `tests/agent/memory/test_injection.py`
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

## Required Changes
- Remove `use_memory_layer`, `_db_config` / `db_config` and the fallback.
- Update the factory and tests (including facade constructions that omit `embedding_client`).
- Correct the `/stats` label sentence in `agent_11_01`; drop the `disabled` label from `get_activation_mode`.
- Regenerate the reference table if signatures are listed.

## Constraints
N/A: no constraint beyond preserving existing behavior

## Acceptance Criteria
- `agent_11_01` states that `/stats` prints no memory line without a layer; `/stats` output is unchanged.
- No unread facade input remains.

## Testing Expectations
Memory layer, factory and `/stats` tests.

## Documentation Impact
`agent_11_01` mode table and `/stats` sentence.

## Out of Scope
The `hybrid` / `fts-only` / `degraded` labels.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not change `/stats` output; `memrev005` fixed it.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003118
- **Related target files**: `scripts/agent/memory/services.py`, `scripts/agent/factory.py`, `tests/agent/memory/test_memory_layer.py`
