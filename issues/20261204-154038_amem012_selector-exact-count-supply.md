# Repository Context fill stage cannot decide in production because the caller supplies no exact token count

## Priority
High

## Summary
Define and wire the exact-token supply path for the Repository Context selection stage, so the
stage can decide on a production turn instead of failing closed on every turn, and restore the
caller-path coverage that the decision shape currently cannot reach.

## Background
`scripts/agent/repository_context/selector.py` carries the low-ranked Repository Context
reduction stage of the amem007 plan. Its fill stage now decides only on an exact token count
passed as the `exact_count` callback, because the plan makes the length-estimate path
display-only (`REQ-006`). Without the callback the stage selects nothing and records the
fail-closed stage name `exact-count-unavailable` in the same `stage:count` shape as the existing
`no-match` and `budget` codes. The executed procedure is
`implementations/done/20261204-102028_13_scripts_agent_repository_context_selector.py.md`.

The plan's `Implementation Target Files` table has no row for the caller, so the supply path was
never defined in the plan.

## Problem
The only production caller calls `select(snapshot, line, budget)` with no callback
(`scripts/agent/conversation_state_manager.py:207`), so the stage fails closed on every turn: no
section is selected and no block is appended. Three cases in
`tests/agent/test_conversation_state_manager.py` now assert that outcome, and the appended-block
shape on the caller path has no test coverage.

The exact-token path is asynchronous: `get_exact_token_count()` at
`scripts/shared/token_counter.py:196` needs `tokenize_url`, an `httpx.AsyncClient`, a timeout and
a reason, while `select()` is synchronous, so the caller cannot bridge the two without a design
decision on where the counts are measured.

## Reason for Change
A documented reduction stage is inactive in production, and its failure mode is silent: the
diagnostics show `exact-count-unavailable` on every turn, so the operator sees a stage that
never decides. This is also the only place where the plan's estimate-vs-exact boundary cannot be
validated end to end.

## Implementation Intent
Decide the responsibility boundary for the supply path: either the caller measures the exact
count for each candidate section before selection and passes a read-only lookup to `select()`, or
the enforcement point that already counts per category provides the counts the stage reads. Keep
`selector.py` decision-only: it must not import `agent.context_budget` or
`shared.token_estimation`, and the pinned import list in
`tests/agent/repository_context/test_selector.py` stays authoritative. Keep the copy-on-record
behavior for the per-turn counters, and keep the fail-closed branch for the absent callback as the
characterized behavior of the stage.

## Target Files or Areas
- `scripts/agent/conversation_state_manager.py`
- `tests/agent/test_conversation_state_manager.py`
- `scripts/agent/repository_context/selector.py` (only if the callback shape changes)
- `tests/agent/repository_context/test_selector.py`

## Required Changes
- Record the owner decision on where the exact counts for the Repository Context category are
  measured and how they reach `select()`.
- Implement that path in the caller so a production turn passes the callback, or an equivalent
  prepared lookup, and no longer fails closed when the tokenizer is available.
- Keep the no-callback branch fail closed and asserted.
- Restore the caller-path assertions for the appended block: role, trusted source key, block
  prefix, and that injected content does not accumulate across turns.
- State the per-turn cost of the chosen path in the module documentation of the caller.

## Constraints
- The selector stays inside its pinned import contract: no `agent.db`, no `loader` or `framing`
  import, no `shared.token_estimation`; `agent → shared` is permitted by `.importlinter`.
- No decision may fall back to the display estimate (`REQ-006`).
- A per-candidate tokenizer request is one request per candidate section per turn; the decision
  must state whether that cost is acceptable, and the failure behavior when the endpoint is
  unavailable must stay fail closed (`TokenizerUnavailableError`).
- The stage must remain deterministic for the same input and counts.

## Acceptance Criteria
- On a turn with the section enabled, a configured budget, and an available tokenizer, the stage
  receives exact counts, selects the candidates that fit in rank order, and the caller appends
  the framed block.
- Without exact counts the stage still selects nothing and records `exact-count-unavailable`.
- Reason codes remain `stage:count` pairs and no content excerpt reaches a diagnostic path.
- `tests/agent/repository_context/test_selector.py`, `tests/agent/test_conversation_state_manager.py`
  and the full suite pass, and `uv run python tools/generate_reference_table.py --check` reports
  no drift.

## Testing Expectations
- Unit: the caller path with a supplied callback, the fail-closed case with no callback, and the
  appended-block shape on the caller path.
- Integration: one turn through the caller with the tokenizer stubbed, asserting the block content
  shape and that the counters are recorded on the copy the selector returns.
- Type and lint checks on the changed files; the pinned import-list test updated only if the
  callback shape changes.

## Documentation Impact
Prose documentation is handled by amem009 (`docs/23_agent/agent_11_04_memory-module-reference-generated.md`
and the memory module prose are already regenerated for the new public symbol); this issue adds
the caller-side intent and the failure behavior when the tokenizer is unavailable, and a Known
Issues entry while the supply path is open. Generated reference blocks must stay in sync with the
signature decision.

## Out of Scope
- The ranking algorithm, the top-k cutoff and score floor decisions, framing, and persistence.
- The plan's display rows (`scripts/agent/services/models.py`, `scripts/agent/services/context_view.py`,
  `scripts/agent/diagnostic_store.py`, and the three commands).
- The memory stage's supply path, which is reported separately by
  `implementations/done/20261204-102028_12_scripts_agent_memory_injection.py.md`.

## Dependencies
Depends on: `plans/done/20261204-090845_amem007_context-budget-diagnostics.md` rows 11 and 13
(the fail-closed tokenizer path and the selector stage), and on the owner decision about the
measurement cost. Nothing in the plan depends on this issue.

## Unresolved Questions
- Whether the caller may make one tokenizer request per candidate section, or must obtain the
  counts from a single batched measurement, is 不明: no owner decision is recorded.
- Whether `select()` should keep a synchronous callback and take a prepared count map instead is
  不明: it depends on the answer above.
- Whether the caller path should fall back to no injection only, or surface the failure in
  `/debug verbose` as a tokenizer-unavailable reason, is 不明 until the display rows close.

## AI Implementation Instruction
Do not change ranking, framing, or the copy-on-record behavior. Do not add an import of
`agent.context_budget` or `shared.token_estimation` to `scripts/agent/repository_context/selector.py`.
Keep `exact_count` optional and keep the absent-callback branch fail closed. Base the design on
the owner decision recorded in this issue; do not choose the measurement cost model yourself.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: implementations/done/20261204-102028_13_scripts_agent_repository_context_selector.py.md
- **Generated at**: 20261204-154038
- **Related target files**: `scripts/agent/conversation_state_manager.py`, `tests/agent/test_conversation_state_manager.py`, `scripts/agent/repository_context/selector.py`, `tests/agent/repository_context/test_selector.py`
