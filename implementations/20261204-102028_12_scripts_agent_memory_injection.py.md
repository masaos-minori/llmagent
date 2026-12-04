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
| 1 | Add `trim_to_budget` (new) and its call site | Pending | — | — | Needs row 7's stage order |
| 2 | Create `tests/agent/memory/test_injection.py` (new) with the score-order and cap cases | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
