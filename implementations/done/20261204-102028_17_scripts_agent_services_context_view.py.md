## Goal
- Build the extended budget view from the model's effective values and aggregate the Memory fields the diagnostics need, so `/stats` and `/context` render reserve, margin and per-category percentages (`REQ-009` extended budget view / `AC-4`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/services/context_view.py` only.

## Assumptions
- `_build_budget()` (`scripts/agent/services/context_view.py:70`) returns only the character breakdown when the count is exact, so percentages and reserve cannot be rendered from it today (plan Evidence).
- The view reads effective values passed from the budget model (row 7); it does not read the raw configured fields and does not rebuild the Repository Context snapshot, in line with the read-only accessor rule already stated in `format_repository_context_status()` (`scripts/agent/services/context_view.py:146`).
- Estimate-derived percentages are labelled as estimates (UNK-05), using the existing `token_is_exact` flag on `ContextStateView` (`scripts/agent/services/models.py:188`).

## Design decisions
- Extend `_build_budget()` to take the effective window, reserve and margin as arguments and fill the new fields of `ContextBudget` (row 16); percentage calculation stays here because the view already owns the per-category accounting (`budget_breakdown()` at `:51`, `_token_breakdown()` at `:91`).
- Percentages are computed only from the exact count for a decision; for display the existing estimate path may be used, and the output must say it is an estimate (UNK-05).
- The aggregate Memory strings stay aggregate-only: `_format_memory_status()` (`scripts/agent/services/context_view.py:130`) gains the rows named by `REQ-009` through the display model in row 18, not by reading content.

## Alternatives considered
- Computing percentages in the command mixins: rejected, that would duplicate the accounting the view already owns and break the single-source rule for the display model.

## Implementation
### Target file
`scripts/agent/services/context_view.py`

### Procedure
1. Extend `_build_budget()` to fill `token_reserve` (new), `token_margin` (new) and `percentages` (new) from the values passed by the caller.
2. Pass the effective values through `collect_context_state()` (`scripts/agent/services/context_view.py:173`) from the context's read-only accessor, so the view does not resolve configuration itself.
3. Keep `format_repository_context_status()` and `_format_memory_status()` aggregate-only: counts, sizes, codes and one string per label.

### Method
- Extend existing functions; do not add a new module and do not read package internals.

### Details
- A section that is enabled but has not run a turn yet has no snapshot, so the formatter keeps returning the empty form rather than raising.
- FTS-only degraded mode must stay visible through `last_retrieval_mode`, which row 18 renders.

## Compatibility considerations
- `scripts/agent/commands/cmd_context.py` (row 21) and `scripts/agent/commands/cmd_config_stats.py` (row 20) read the view through these functions; adding arguments with defaults keeps current calls valid.
- `tests/agent/commands/test_cmd_context_refactor.py` is this row's validation file per the plan row.

## Security considerations
- No repository text, Episodic content or ID, secret value or raw tool result may enter the view or the aggregate strings (REQ-010).

## Rollback considerations
- Revert the commit together with rows 16 and 18, which supply the fields and the Memory rows this view renders.

## Validation plan
- `uv run pytest tests/agent/commands/test_cmd_context_refactor.py` — the extended view renders reserve, margin and per-category percentages, and the estimate label is reported when the count is not exact (plan Tests, `REQ-009` / `AC-4`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- The view exposes reserve, margin and per-category percentages from effective values, and every aggregate string it produces contains counts and codes only.
- Estimate-derived percentages are distinguishable from exact ones in the returned state.

## Out of Scope
- The budget model and its categories (row 7), the display model fields (row 16), the Memory display model (row 18), the command print blocks (rows 20, 21, 22), the estimate-labelling decision beyond UNK-05, prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend `_build_budget()` for reserve, margin and percentages | Completed | — | 20261204-164000 | Keyword-only `window`, `reserve`, `margin` with defaults, so the existing call sites stay valid. Percentages come from the counts this module owns (`system`, `history`, `tool_messages`) through the new `_category_percentages()` helper; a category with no content contributes nothing. The exact path keeps returning the character breakdown, so no per-category percentage is invented there and `token_is_exact` on the state is what distinguishes an estimate (UNK-05). New `_int_or_none_safe()` helper reports an unresolved value as `None` rather than zero. |
| 2 | Pass the effective values through `collect_context_state()` | Completed | — | 20261204-164200 | Reads the three effective values from the frozen snapshot on the context (`ctx.cfg.llm`) when the caller does not pass them, so the view does not resolve or derive configuration itself. `format_repository_context_status()` and `_format_memory_status()` are unchanged: counts, sizes, codes and one string per label. |
| 3 | Extend `tests/agent/commands/test_cmd_context_refactor.py` with the reserve, margin and estimate-label cases | Completed | — | 20261204-164400 | Four cases added in `TestCollectContextStateBudgetView` with deterministic fixture lengths (350/400/200 chars → 100/100/50 estimated tokens): the estimate path renders reserve, margin and percentages; an exact count yields no percentages and the flag separates them; caller values take priority over the snapshot; an unresolved value is `None`, not zero. `get_repo_info()` is patched so the case does not touch git. |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261204-164600 | Targeted run: tests/agent/commands/test_cmd_context_refactor.py 18 passed, tests/agent/commands/test_agent_cmd_context.py 25 passed, tests/agent/services 802 passed. Fast gates pass on the changed files: format, ruff, mypy, bandit, test taxonomy, docstring and frontmatter checks, reference table regenerated for the widened public signature (`registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`). Prose documentation is amem009 and is out of this row's scope. Batch close (rows 12-23, 20261204): full suite 18116 passed and 6 skipped with no failure, diff coverage 99 percent over 439 diff lines against the 90 percent threshold, the single uncovered line being scripts/agent/history.py line 384, the defensive branch compress() cannot reach because the overflow guard returns before it. |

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
- **Requirement ID**: `REQ-009` (extended budget view and aggregate Memory fields) / `AC-4`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/services/context_view.py`
