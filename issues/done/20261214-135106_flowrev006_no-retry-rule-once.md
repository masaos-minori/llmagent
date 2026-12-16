# Apply the no-auto-replay rule once on the replay-directive path

## Priority
Medium

## Summary
`reconstruct_replay_directives()` already removes rows whose state is a no-auto-retry outcome, and `WorkflowEngine._build_replay_directives()` then re-checks every row it receives against the same shared set. Under the current vocabularies both filters can never reject a row, because the SQL feeding them selects only `state='interrupted'`. The rule is implemented twice, from two different derivations of the same frozenset, and only the second copy is exercised by a test - one that has to patch the set to make the filter reachable.

## Background
- `scripts/shared/write_outcome.py:44-46`: `NO_AUTO_RETRY_OUTCOMES = frozenset({OUTCOME_UNKNOWN, APPLIED_AUDIT_FAILED, PARTIALLY_APPLIED, TERMINATION_UNCONFIRMED})`.
- `scripts/agent/workflow/tool_call_state_ops.py:152`: `_NO_AUTO_RETRY_STATES = NO_AUTO_RETRY_OUTCOMES & TOOL_CALL_STATES` - a derived intersection. `_is_no_auto_retry()` (lines 162-168) returns `state in _NO_AUTO_RETRY_STATES`, with the docstring claim "The rule is the shared outcome vocabulary read through its intersection with this state vocabulary, so the membership is not restated here."
- `tool_call_state_ops.reconstruct_replay_directives()` (lines 263-286) runs `SELECT * FROM tool_call_state WHERE task_id=? AND state='interrupted' AND retry_class='retryable'`, then `return [s for s in map(_row_to_state, rows) if not _is_no_auto_retry(s.state)]`. Its docstring states "A row whose state is a no-auto-retry outcome is never listed, even if a future member makes it reachable here".
- `scripts/agent/workflow/workflow_engine.py:233-249` `_build_replay_directives()` then filters the rows it received: `for row in self._store.reconstruct_replay_directives(task_id) if row.state not in NO_AUTO_RETRY_OUTCOMES`. Its docstring repeats the same claim: "The outcome rule is read from the shared vocabulary (REQ-003), so `retry_class` alone cannot authorize a replay here."
- The two copies are not the same expression: the store copy reads `NO_AUTO_RETRY_OUTCOMES & TOOL_CALL_STATES`, the engine copy reads `NO_AUTO_RETRY_OUTCOMES` directly. Both are evaluated against rows whose `state` is a `tool_call_state` value, so they agree on every row this path can produce.
- `interrupted` is a member of `TOOL_CALL_STATES` and not a member of `NO_AUTO_RETRY_OUTCOMES`, so under the shipped vocabularies neither filter can reject a row selected by the `state='interrupted'` query.
- `tests/agent/workflow/test_workflow_engine.py::test_gate_skips_a_row_in_the_shared_no_auto_retry_set` only reaches the engine-side filter by `monkeypatch.setattr(workflow_engine, "NO_AUTO_RETRY_OUTCOMES", set(NO_AUTO_RETRY_OUTCOMES) | {"interrupted"})`, and its own comment notes the patch "keeps the store gate at its closed membership and observes the engine side". The same test file asserts at line 847-848 that "The gate filters through `NO_AUTO_RETRY_OUTCOMES` rather than a state name".
- The store-side set is itself test-pinned (verified 2026-12-16): `tests/agent/workflow/test_workflow_state_store.py:1288-1330` asserts `tool_call_state_ops._NO_AUTO_RETRY_STATES == NO_AUTO_RETRY_OUTCOMES & TOOL_CALL_STATES` and that no returned directive carries a no-auto-retry state. Deleting the store copy would therefore break those tests, while deleting the engine copy only retires `test_gate_skips_a_row_in_the_shared_no_auto_retry_set` (`test_workflow_engine.py:830`, patch at 847-848). This favors the issue's recommended direction (keep the store).
- The third application of the rule in this flow - `workflow_engine.build_turn_control_message()` selecting `unreplayable = [c for c in classified if c.state in NO_AUTO_RETRY_OUTCOMES or (c.state == "interrupted" and c.retry_class != "retryable")]` - operates on the rows returned by `classify_stale_pending()`, which do include `outcome_unknown` rows. That copy is load-bearing and is not part of this issue.
(Explicit in code, Confidence: High.)

## Problem
One policy - "these outcomes are never replayed automatically" - has two owners on the same code path, each with its own docstring promising that it is the owner, and each deriving membership differently. The store copy is unreachable under the shipped vocabulary: it looks like a guard, so a future reader assumes rows are filtered there and the engine copy can be dropped, or the reverse. The test that "proves" the guard works does so by mutating the shared vocabulary in one module only, which is a sign that no reachable input exists to test it honestly.
The duplication also hides a real design question: should a no-auto-retry outcome ever appear in the replayable states at all? Right now the answer is encoded twice as "no, and we filter anyway", and if a new state is added to `TOOL_CALL_STATES` that is also a no-auto-retry outcome, the store's intersection silently changes while the engine's raw-set check does not, and the two diverge in behavior for rows that the store would drop before the engine ever sees them.

## Reason for Change
`mcpdl001`/`mcpdl004` extended this path with a resolver, and `auditsql005` still has an open item for the `applied_audit_failed` member ("its enforcement waits for the audit read interface"). Every extension of this path has to reason about two guards; picking one owner before the next extension is cheaper than reasoning about both again.

## Implementation Intent
Choose one owner for the filter on this path and delete the other. Recommended: keep the store-side rule (`_is_no_auto_retry`, because the store is where the state vocabulary lives and where `classify_stale_pending` already applies the same set when choosing target states) and make `WorkflowEngine._build_replay_directives()` trust the rows it is given, documenting that the store owns the rule. If the maintainer prefers defense-in-depth, keep the engine filter and delete the store filter instead, and move the "even if a future member makes it reachable" sentence to the surviving site. Either way, the surviving implementation reads one membership derivation, not two.

## Target Files or Areas
- `scripts/agent/workflow/tool_call_state_ops.py`
- `scripts/agent/workflow/workflow_engine.py`
- `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_workflow_state_store.py`

## Required Changes
- Delete one of the two filters on the replay-directive path.
- Update both docstrings so exactly one site claims ownership of the rule.
- Re-point or retire the `monkeypatch`-based gate test so the surviving filter is exercised by a reachable input rather than a patched vocabulary.
- Keep `build_turn_control_message()`'s `unreplayable` selection unchanged.

## Constraints
- No change to `shared/write_outcome.py` and no change to `NO_AUTO_RETRY_OUTCOMES` membership (the 2026-12-04 decision quoted in `test_workflow_engine.py` keeps the set closed).
- No change to the `tool_call_state` state vocabulary or its DDL `CHECK` list (`scripts/db/schema_sql.py:253`).
- `classify_stale_pending()`'s behavior must be unchanged: it is the only writer of `interrupted` and `outcome_unknown`, and `reconstruct_replay_directives()`'s docstring depends on that ordering.
- The turn-control text a halted turn shows the LLM must not change for any currently reachable input.
- Retire, do not silently keep, the patched-set test if the engine filter is deleted: `tests/agent/test_tool_loop_guard.py:339` and `tests/agent/workflow/test_workflow_state_store.py` also reference `NO_AUTO_RETRY_OUTCOMES` and must stay green.

## Acceptance Criteria
- Exactly one no-auto-replay predicate exists on the `reconstruct_replay_directives` -> `_build_replay_directives` path, and `rg "NO_AUTO_RETRY" scripts/agent/workflow` names the surviving owner plus `build_turn_control_message()`.
- Both docstrings no longer claim independent ownership of the rule.
- A test shows the surviving filter rejecting a no-auto-retry row through a reachable input (for example an `outcome_unknown` row reaching the same predicate through `classify_stale_pending`), not through a monkeypatched vocabulary.
- `tests/agent/workflow/test_workflow_engine.py` and `tests/agent/workflow/test_workflow_state_store.py` pass, with any removed test's assertion moved to the surviving site.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_workflow_engine.py tests/agent/workflow/test_workflow_state_store.py tests/agent/test_tool_loop_guard.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Mutation check: with one filter deleted, insert a no-auto-retry row into the replayable state set by writing it directly in the test fixture and confirm the surviving filter blocks the directive.
- `uv run mypy scripts/agent/workflow` and `uv run ruff check scripts/agent/workflow`.

## Documentation Impact
Check `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` and the tool-replay chapters for sentences that describe two-stage filtering; if any states that both the store and the engine refuse no-auto-retry outcomes, restate it as one owner. No ADR change is expected: `NO_AUTO_RETRY_OUTCOMES` membership is unchanged.

## Out of Scope
- Changing `NO_AUTO_RETRY_OUTCOMES` membership or adding a `tool_call_state` state.
- `classify_stale_pending()`'s resolver behavior (`mcpdl004`).
- The `unreplayable` reporting selection in `build_turn_control_message()`.
- `auditsql005`'s open `NC-004` audit-read interface.

## Dependencies
- Depends on the audit-side decision recorded as open in `scripts/agent/workflow/workflow_engine.py:236-239` (`NC-004`, owned by Plan `auditsql005`): if `applied_audit_failed` becomes representable as a `tool_call_state` state, the surviving filter's membership derivation must be re-checked.
- Independent of `flowrev001`-`flowrev005`; it touches different functions in `tool_call_state_ops.py`.

## Unresolved Questions
- Needs confirmation: whether the double filter is deliberate defense-in-depth required by REQ-003/AC-6 wording. The docstrings and the patched test both suggest intent, but neither states that two independent checks are required; no doc or plan excerpt in this repository says so (`不明`).
- Needs confirmation: which site the maintainer wants as the owner - the store (state vocabulary) or the engine (replay policy). The recommendation here is the store; confirm before deleting the engine-side copy.

## AI Implementation Instruction
Delete one filter, keep the other, and make the surviving filter testable with a reachable input. Do not change vocabularies or turn-control text. If the owner has not confirmed which copy to keep, keep the store-side filter and document the engine's trust explicitly rather than removing the store filter.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135106
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/agent/workflow/workflow_engine.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_workflow_state_store.py`, `scripts/shared/write_outcome.py`
