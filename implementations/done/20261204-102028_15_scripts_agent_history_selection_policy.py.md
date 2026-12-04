## Goal
- Expose the ordered reduction candidates for the history stage, so the reduction order is deterministic under the plan's stage order rather than chronological-only on the fallback path (`REQ-002` reduction order / `AC-2`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/history_selection_policy.py` only.

## Assumptions
- The module today compresses whole oldest units in chronological order and uses importance scores only to order the fallback path (module docstring, plan Evidence).
- The stage order itself belongs to `scripts/agent/context_budget.py` (row 7); this module exposes candidates in that order, it does not decide the budget.
- System-role messages are never candidates: they are pulled out before scoring and must never be summarized (recorded in `scripts/agent/history_selection_policy.py:108-113`).

## Design decisions
- Add `ordered_reduction_candidates` (new) that returns the compressible units ordered by `group_importance` (`scripts/agent/history_selection_policy.py:94`), lowest first, with chronological order as the tie-breaker, so a caller can apply the stage in the model's order.
- Keep `select_turns_to_compress` (`scripts/agent/history_selection_policy.py:100`) and `SelectionResult` unchanged: existing tests pin the current selection and the protected-tail rule.

## Alternatives considered
- Changing `select_turns_to_compress` to order by importance: rejected, it would change visible behavior that existing tests pin and would mix the selection contract with the stage order.

## Implementation
### Target file
`scripts/agent/history_selection_policy.py`

### Procedure
1. Add `ordered_reduction_candidates` (new) taking the history and the protected-tail parameters already held by the policy, reusing `_protect_tail_start` (`:132`) and `_compressible_window` (`:151`).
2. Return units as data (unit identity and counts), not message content, so the diagnostics can report candidate counts.
3. Do not change `classify_importance` (`scripts/agent/history_selection_policy.py:47`) or the policy-keyword rule.

### Method
- Add one method; the existing selection path is left intact so current behavior is not altered.

### Details
- The order must be stable for equal scores, so ties fall back to chronological order deterministically.

## Compatibility considerations
- The policy is called by `scripts/agent/history.py` (row 14), which consumes the ordered candidates; no other caller changes.

## Security considerations
- N/A: the method returns unit references and counts, no content, and no diagnostic output is produced here (REQ-010).

## Rollback considerations
- N/A: revert the commit; the row is one added method.

## Validation plan
- `uv run pytest tests/agent/test_history_selection_policy.py` — the candidates are ordered by importance with a stable chronological tie-break, and the protected tail is never a candidate (plan Tests, `REQ-002` / `AC-2`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- The policy exposes an ordered candidate list that matches the model's stage order, and existing selection behavior and its tests are unchanged.

## Out of Scope
- The budget decision and stage order (row 7), the recalculation after reduction (row 14), the enforcement call (row 10), the display of candidate counts (rows 17, 22), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `ordered_reduction_candidates` (new) reusing the existing window helpers | Completed | — | 20261204-162000 | Added with the new `ReductionCandidate` frozen dataclass (`index`, `size`, `importance`), so candidates are unit identity and counts only. Reuses `_protect_tail_start` and `_compressible_window`, so the protected tail and pinned units stay non-candidates, and returns an empty list under the same not-enough-turns condition as `select_turns_to_compress()`. Investigation finding: no plan row wires the caller, and `scripts/agent/history.py::_drop_candidate_units` already sorts by `group_importance` with a stable chronological tie, so the exposed order matches the behavior the stage has today; the method has no production caller yet. Consumers are rows 17 and 22. `select_turns_to_compress()` and `SelectionResult` are unchanged. |
| 2 | Extend `tests/agent/test_history_selection_policy.py` with the ordering and tie-break cases | Completed | — | 20261204-162200 | Seven cases added: lowest importance first, equal scores keep chronological order, the protected tail is never a candidate even when it scores lowest, pinned units excluded, system rows never candidates, empty list when not enough turns, and the candidate shape carries counts and identity only. Unit scores are set on every member in the fixtures because `group_importance()` takes the highest member score. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261204-162500 | Targeted run: tests/agent/test_history_selection_policy.py 27 passed, tests/agent/test_history_manager.py 93 passed. Fast gates pass on the changed files: format, ruff, mypy, bandit, test taxonomy, lint-imports 10 kept, docstring and frontmatter checks. Reference table regenerated for the new public dataclass (`registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`). Prose documentation is amem009 and is out of this row's scope. Batch close (rows 12-23, 20261204): full suite 18116 passed and 6 skipped with no failure, diff coverage 99 percent over 439 diff lines against the 90 percent threshold, the single uncovered line being scripts/agent/history.py line 384, the defensive branch compress() cannot reach because the overflow guard returns before it. |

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
- **Requirement ID**: `REQ-002` (deterministic reduction order for the history stage) / `AC-2`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/history_selection_policy.py`
