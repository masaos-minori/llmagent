# Decide the fate of the rag_query diagnostic-store entries that no production code writes

## Priority
Medium

## Summary
`scripts/agent/session_persister.py` reads diagnostic-store entries with `kind == "rag_query"` and aggregates them into `rag_query_count` / `rag_stage_outcomes` in `session_summary`, and `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` documents the row, but no `scripts/` code writes such an entry. Decide whether to restore the writer or remove the dead read side.

## Background
Filed as the third follow-up named in `REQ-009` of `plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md` (UNK-03). The Plan recorded that no done Issue or Plan documents the writer's removal, so whether this is a lost observability path or a deliberate retirement is unknown.

## Problem
Measured at HEAD 290d1adb6. The reader: `scripts/agent/session_persister.py:263` filters `e.get("kind") == "rag_query"`, `:264` counts them, and `:396,429` surface the aggregate as `rag_query_count` in `session_summary`. The documentation: `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md:119` documents the `rag_query` row as "Pipeline diagnostics (`stage_results`, etc.) for RAG queries" aggregated into `session_summary`. The only writers are test fixtures: `tests/agent/test_diagnostic_store.py:298` (`store.save(1, kind="rag_query", ...)`) and `tests/agent/test_repl.py:759`. In production the aggregate is therefore always zero while the docs present it as live (Explicit in code).

## Reason for Change
A documented observability counter that is structurally pinned to zero misleads report consumers, and the test fixtures keep the reader green so no gate reports the gap. This is the same consumer-less-vocabulary class piprev004/piprev006/piprev010 removed elsewhere, here on the reader side.

## Implementation Intent
First check the history: `git log -S 'kind="rag_query"'` to determine whether a writer was removed deliberately or never existed. Recommendation: unless the history shows a recently removed intentional writer, remove the dead read side - the `_rag_summary` rag_query filtering and its `session_summary` keys - and the documentation row, in one change. The alternative (restore the writer: have the agent's RAG export path save pipeline diagnostics as `rag_query` entries) is a feature with no recorded owner request and no wiring point in `scripts/agent/` today; adopt it only on an explicit owner decision.

## Target Files or Areas
- `scripts/agent/session_persister.py` (`:259-273` `_rag_summary`, `:396`, `:429`)
- `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` (`:119`, `:123`)
- `tests/agent/test_repl.py` (`:759` fixture), `tests/agent/test_diagnostic_store.py` (`:298`)

## Required Changes
- Record the history check result.
- On removal: delete the rag_query filtering and the `rag_query_count`/`rag_stage_outcomes` fields from `session_summary`, update the docs row and the fixtures that pin them in the same change.
- On restoration: define the wiring point, write the entry, and keep the docs row.

## Constraints
- `session_summary`'s other counters and the diagnostic-store save/read API stay unchanged.
- `tests/agent/test_diagnostic_store.py` coverage of non-rag_query kinds stays green.

## Acceptance Criteria
1. The history check and the decision (remove or restore) are recorded with rationale.
2. After the change, docs, code, and tests agree: no documented counter is structurally zero, or the counter is produced by a production writer with a test pinning it.
3. `uv run pytest tests/agent -q` is green.

## Testing Expectations
On removal, the fixtures at `tests/agent/test_repl.py:759` and `tests/agent/test_diagnostic_store.py:298` and any `session_summary` assertions must be updated in the same commit; run `uv run pytest tests/agent -q`. On restoration, add a test that a production RAG export path writes the entry.

## Documentation Impact
`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` `:119` and `:123` describe the row and the `session_summary` field set; update whichever path is chosen.

## Out of Scope
- The diagnostic-store storage layer itself (`kind` handling in the store).
- Pipeline diagnostics structure (`stage_results` and friends), owned by the rag plans.

## Dependencies
- Source plan: `plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md` (done; filed from its REQ-009, UNK-03).

## Unresolved Questions
- Whether the writer ever existed (resolved by the history check this issue requires first).

## AI Implementation Instruction
Run `git log -S 'kind=\"rag_query\"' --oneline` before any edit and record the result. Do not implement the restoration path without an explicit owner decision. On the removal path, change `scripts/agent/session_persister.py`, the docs row, and the two fixtures in one commit, then run `uv run pytest tests/agent -q`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md` (REQ-009, UNK-03)
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261216-195218
- **Related target files**: `scripts/agent/session_persister.py`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`
