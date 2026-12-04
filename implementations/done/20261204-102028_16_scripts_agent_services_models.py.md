## Goal
- Extend the display model with the reserve and margin fields and the per-category percentages, so the diagnostics rows can render the budget without computing it (`REQ-009` per-category percentages, reserve and margin / `AC-4`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/services/models.py` only.

## Assumptions
- `ContextBudget` (`scripts/agent/services/models.py:431`) is the display model for the per-category breakdown; it holds counts and no content, which is the shape that keeps REQ-010 satisfiable.
- Values are computed elsewhere (the model row 7 and the view row 17); this file only carries them, so no computation is added here.
- Percentages derived from an estimate must be labelled as estimates; the plan keeps that as an open confirmation (UNK-05), so the model carries the exactness flag through the existing `token_is_exact` on `ContextStateView` (`scripts/agent/services/models.py:188`) rather than deciding the labelling.

## Design decisions
- Add defaulted fields, so every existing construction site keeps working: `token_reserve` (new), `token_margin` (new), and `percentages` (new) as a frozen mapping of category name to integer percentage keyed by the category names defined by row 7.
- Keep `token_*` fields `None` when the source is exact-but-unknown, matching the documented behavior in the class docstring.

## Alternatives considered
- Computing percentages inside the dataclass: rejected, the display model has no computation responsibility and the view row already owns the build.

## Implementation
### Target file
`scripts/agent/services/models.py`

### Procedure
1. Add the three fields to `ContextBudget` after the existing optional token fields (`scripts/agent/services/models.py:431-445`).
2. Do not add any content-bearing field, and do not change the existing field order of `system`, `history`, `tool_messages`.
3. Keep `ContextStateView` (`scripts/agent/services/models.py:180`) unchanged apart from reading the extended `breakdown`.

### Method
- Dataclass field additions only; no helper, no default numeric value.

### Details
- Keys of `percentages` are the category names from row 7, so the command rows print the same order the model defines.

## Compatibility considerations
- `scripts/agent/services/context_view.py` (row 17) and `scripts/agent/commands/cmd_context.py` (row 21) are the readers; defaulted fields keep other constructors unchanged.

## Security considerations
- Aggregate counts and percentages only (REQ-010); the model cannot hold repository text, Episodic contents, secrets or raw tool results.

## Rollback considerations
- N/A: revert the commit; the row is three defaulted fields.

## Validation plan
- `uv run pytest tests/agent/commands/test_cmd_context_refactor.py tests/agent/services/test_typed_validators.py` — the extended fields are populated and the display path renders them (plan Tests, `REQ-009` / `AC-4`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- The display model carries reserve, margin and per-category percentages keyed by the confirmed category names, with no content field.
- Existing construction sites and the display tests pass.

## Out of Scope
- The budget categories and order (row 7), the computation of percentages (row 17), the command output (rows 20, 21), prose documentation of the categories (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `token_reserve` (new), `token_margin` (new) and `percentages` (new) to `ContextBudget` | Completed | — | 20261204-163000 | Added as defaulted fields after `token_tool_messages`, so `context_view.budget_breakdown()` construction sites keep working unchanged. `percentages` is `Mapping[str, int]` with `field(default_factory=dict)`. Deviation: the keys are the category-name strings rather than an imported `BudgetCategory`, because `scripts/agent/services/models.py` declares imports only from `agent.services.enums` (module docstring contract); `BudgetCategory` is a `StrEnum`, so its values are these strings and no import is needed. No computation added. |
| 2 | Extend `tests/agent/commands/test_cmd_context_refactor.py` with the populated-field cases | Completed | — | 20261204-163200 | Three cases added in `TestContextBudgetDisplayFields`: the fields are populated when supplied, they default so an existing construction site still works, and the field order and shape stay counts only. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261204-163500 | Targeted run: tests/agent/commands/test_cmd_context_refactor.py 14 passed, tests/agent/services/test_typed_validators.py 73 passed. Fast gates pass on the changed files: format, ruff, mypy, bandit, test taxonomy, docstring and frontmatter checks, reference table --check (no drift: the generated description reads the first docstring line). Batch close (rows 12-23, 20261204): full suite 18116 passed and 6 skipped with no failure, diff coverage 99 percent over 439 diff lines against the 90 percent threshold, the single uncovered line being scripts/agent/history.py line 384, the defensive branch compress() cannot reach because the overflow guard returns before it. |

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
- **Requirement ID**: `REQ-009` (display model for per-category percentages, reserve and margin) / `AC-4`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/services/models.py`
