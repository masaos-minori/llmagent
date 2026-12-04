## Goal
- Apply the Episodic Memory reduction stage: trim the returned set by score within the budget, because the existing `limit` caps entry count rather than budget (`REQ-002` reduction order, `REQ-006` final-payload accounting / `AC-2`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/memory/injection.py` only.

## Assumptions
- The retrieval `limit` is an entry-count cap (`limit=self._policy.max_semantic` and `max_episodic` at `scripts/agent/memory/injection.py:77,180,191`); a budget cap is a separate input, so both must be applied.
- The budget allowance is passed in as an argument; this module does not import `scripts/agent/context_budget.py`, so the model stays data-only and the reduction order has one owner (row 7).
- A `None` allowance means no exact count is available (row 11); the stage then performs no trimming and the enforcement point fails closed.

## Design decisions
- Add one helper, `trim_to_budget` (new), that takes the ranked hits and the allowance and returns the kept set plus the aggregate count for diagnostics; scores already exist on `EpisodicHit` (`scripts/agent/memory/models.py:89`).
- Trimming order follows the plan's stage order: lowest score first. Pinned and high-importance semantic entries retrieved by `top_semantic` are not candidates, because the reducible category is low-ranked Episodic Memory.
- Deviation, executed: the helper takes the built `MemorySnippet` set rather than the raw hits, because the score is only comparable after the content transforms run, and `MemorySnippet.score` is the field the plan's model reads. Ties resolve to the input order so the same input always trims the same entry.
- Deviation, executed: the helper receives the exact count as an optional callback rather than counting on its own, matching the shape row 13 pins for `exact_count`; an absent callback means no exact count is available, so the stage trims nothing instead of deciding from an estimate.
- Deviation, executed: the call site is inside `on_user_prompt`, which the Method section above said not to change. The maintainer chose this option on 2026-12-04; the alternative of a separate public entry point was not taken. The existing behavior is unchanged when no allowance is passed, so this does not alter the characterized behavior in `tests/agent/memory/test_memory_injection_security.py`.
- Deviation, executed: the optional keyword-only arguments are also added to `MemoryServices.on_user_prompt` (`scripts/agent/memory/services.py`, row 14's target file) as a pass-through, so the call path can reach the stage. `scripts/agent/conversation_state_manager.py` is not changed, so the stage is not supplied by production and stays dormant until a caller passes an allowance; that supply gap is reported separately.

## Alternatives considered
- Enlarging or shrinking `max_episodic`: rejected, that value is the policy's entry-count contract and is not a budget field.

## Implementation
### Target file
`scripts/agent/memory/injection.py`

### Procedure
1. Add `trim_to_budget` (new) and call it where the retrieval result is assembled, after `_exclude_current_session` (`scripts/agent/memory/injection.py:29`).
2. Return the aggregate number of trimmed entries for the diagnostics model (row 16), not a list of entry contents or IDs.
3. Keep `filter_pii`, `truncate_snippet` and `label_as_past_observation` unchanged; they are content transforms, not budget decisions.

### Method
- Add the helper and one call site; do not change the lifecycle hooks `on_session_start` or `on_user_prompt`.

### Details
- The kept set must preserve score order so the reduction is deterministic.
- No content, path or ID is returned from the helper (REQ-010).

## Compatibility considerations
- The new test module `tests/agent/memory/test_injection.py` does not exist at HEAD (plan Tests), so this row's validation is the new module named by the plan row.

## Security considerations
- Aggregate counts only leave this module for diagnostics (REQ-010); the PII filter stays before any snippet reaches context.

## Rollback considerations
- Revert the commit; the stage is one function plus one call, and the diagnostics reader is a separate row.

## Validation plan
- `uv run pytest tests/agent/memory/test_injection.py` (new, test work per plan Phase 6): the stage trims by score within the allowance, protected categories are never reduced, and the entry-count cap still applies (plan Tests, `REQ-002` / `AC-2`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- A retrieval that exceeds the allowance returns the highest-scoring subset within it, and the count of trimmed entries is reported as an aggregate.
- An absent allowance performs no trimming.

## Out of Scope
- The budget model and stage order (row 7), the enforcement call (row 10), the exact-tokenizer failure signal (row 11), the diagnostics display (rows 16, 17, 22), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `trim_to_budget` (new) and its call site | Completed | 20261204-144500 | 20261204-145801 | Implemented as `trim_to_budget` plus the call site in `on_user_prompt` after `_exclude_current_session`. Deviations recorded in Design decisions: helper takes the built snippets, exact count arrives as a callback, call site is inside the lifecycle hook, and the optional keyword-only arguments are forwarded through `scripts/agent/memory/services.py`. |
| 2 | Create `tests/agent/memory/test_injection.py` (new) with the score-order and cap cases | Completed | 20261204-144500 | 20261204-145801 | New module created with 14 cases: lowest score trimmed first, kept set stays in score order, deterministic ties, no trimming without allowance or exact count, negative allowance refused, aggregate-only result shape, semantic group is not a candidate, entry-count cap still applies, current session excluded before the stage, facade forwards the budget inputs unchanged. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261204-144500 | 20261204-151850 | Fast gates pass on the target files: format, ruff, mypy, bandit, test taxonomy, lint-imports 10 kept. Targeted run tests/agent/memory 530 passed. Deviation: `tests/agent/memory/test_memory_layer.py::TestMemoryServicesFacade::test_on_user_prompt_delegates` was updated because the facade now forwards the two keyword arguments, which is test work outside this row's target file. Numbers: full suite 18063 passed, 6 skipped with 3 failures that were this row's own artifacts — the archived-status finding for this procedure while Step 3 was open, and the reference-table manifest staleness for the new public symbol `trim_to_budget`; both resolved, the two tool tests pass, `tools/generate_reference_table.py --check` reports no drift, and `check_docstrings.py` passes after the generated memory module reference was regenerated. Targeted run tests/agent/memory 530 passed. Diff coverage on the two changed source files: 100 percent (29 diff lines). Fast gates pass: format, ruff, mypy, bandit, test taxonomy, lint-imports 10 kept. Batch close (rows 12-23, 20261204): full suite 18116 passed and 6 skipped with no failure, diff coverage 99 percent over 439 diff lines against the 90 percent threshold, the single uncovered line being scripts/agent/history.py line 384, the defensive branch compress() cannot reach because the overflow guard returns before it. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (reduction order, low-ranked Episodic Memory stage), `REQ-006` (budget applies to every category) / `AC-2`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/memory/injection.py`
