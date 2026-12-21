# Apply current-session exclusion before the injection cap and settle the owner

## Priority
Medium

## Summary
`MemoryInjectionService.on_user_prompt` retrieves with `limit=max_episodic` without passing `session_id`, then excludes current-session hits after the truncation, so current-session rows consume cap slots and injected snippets shrink below the configured maximum. The retrieval layer already implements SQL-level current-session exclusion; the repository is contradictory about which layer owns the exclusion.

## Background
`scripts/agent/memory/injection.py` `on_user_prompt` calls `self._retriever.search(query, limit=self._policy.max_episodic, ...)` with no `session_id`, then `_exclude_current_session(hits, session_id)` filters the truncated list; its docstring asserts "Deduplication belongs to injection, not to the session layer." `scripts/agent/memory/retriever.py` already builds the exclusion into SQL (`_build_exclusion`, `_build_query_params`; `search(..., session_id=...)`) and it is exercised only by tests. Reproduced with the shipped cap (3): retrieval returned 3 hits of which 2 were current-session, injection injected 1 snippet; the same query through `HybridRetriever.search(session_id=...)` returned 3 snippets from other sessions. Ownership statements conflict across records: the `amem003` plan UNK-06 records the retrieval filter as the boundary, the state-model doc assigns dedup to injection, and the module-reference docs describe retrieval behavior — both mechanisms exist and only the post-cap one runs.

## Problem
Every turn that has recent same-session memory injects fewer snippets than the configured cap, wasting retrieval quality; and a maintainer cannot tell from the docs whether the fix belongs in injection or retriever.

## Reason for Change
The cap-exclusion ordering is a measurable injection defect, the correct mechanism already ships at the SQL layer, and the repository holds three contradictory ownership statements for one behavior.

## Implementation Intent
Pass `session_id` through `HybridRetriever.search` from `on_user_prompt` so exclusion happens before the cap; then either delete `_exclude_current_session` or keep it as a documented safety net, and record the single owner. Update the contradicting docs so exactly one layer is named as the owner.

## Target Files or Areas
- `scripts/agent/memory/injection.py` (`on_user_prompt`, `_exclude_current_session`)
- `scripts/agent/memory/retriever.py` (`search`, `_build_exclusion`)
- `tests/agent/memory/` injection and retriever tests
- `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` and the memory module/data-model docs

## Required Changes
- Injection retrieval passes `session_id` so the SQL-level exclusion applies before truncation.
- One owner named in code and docs; the redundant mechanism deleted or explicitly labeled as defense-in-depth.
- A test asserts the injection reaches the configured cap when current-session hits dominate the unfiltered result set.

## Constraints
- The security filter chain after selection (`snippet_filter` → `truncate_snippet` → `label_as_past_observation` → `trim_to_budget`) unchanged.
- Session-less callers (`session_id=None`) keep current behavior (no exclusion clause).
- The retrieval cap semantics (limit applies post-exclusion) must not silently change for other `search` callers — state it.

## Acceptance Criteria
- With 3-of-3 current-session hits at cap 3, injection returns up to 3 snippets from other sessions (or the documented cap consequence).
- Docs and code name one owner for the exclusion.

## Testing Expectations
Targeted pytest on the injection and retriever test modules; add the cap-starvation case. No full-suite run.

## Documentation Impact
Required: align the state-model and memory docs' exclusion-ownership sentences with the recorded decision. No new page.

## Out of Scope
Injection policy value tuning (`max_episodic`); the budget-trim failure posture; retriever ranking changes.

## Dependencies
- `plans/done/20261201-211818_amem003_episodic-core-recovery.md` (landed) — UNK-06 records the retrieval-filter boundary this issue aligns to (or deliberately overturns).

## Unresolved Questions
- Whether keeping `_exclude_current_session` as a defense-in-depth net is wanted alongside SQL-level exclusion (`Needs confirmation`, owner call recorded in the issue's Implementation Intent).

## AI Implementation Instruction
Make the ordering fix first (pass `session_id` through), then the owner cleanup in docs and code as one change. Do not change ranking, budgets, or the snippet security chain.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-022834
- **Related target files**: `scripts/agent/memory/injection.py`, `scripts/agent/memory/retriever.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
