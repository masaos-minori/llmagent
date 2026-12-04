## Goal
- Apply the Repository Context reduction stage within the model's budget while keeping the exclusion reason codes that `/debug verbose` displays (`REQ-002` reduction order, `REQ-009` selection reasons / `AC-2`, `AC-4`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/repository_context/selector.py` only.

## Assumptions
- The stage already exists: `fill_budget` at `scripts/agent/repository_context/selector.py:110` drops sections over the budget and `select()` records `_NO_MATCH` (`:41`) and `_BUDGET` (`:42`) reasons, so only the budget input changes (plan Evidence, `:142-152`).
- The module's import list is pinned by `tests/agent/repository_context/test_selector.py`, so no import of `scripts/agent/context_budget.py` may be added here; the allowance arrives as an argument (plan Consumer scan).
- `_token_count` (`:56`) uses `RATIO_TEXT` from `shared.token_estimation`, which becomes display-only under row 11, so it can rank but cannot decide.

## Design decisions
- `select()` and `fill_budget()` take the exact-token allowance for this category as an argument, unchanged in shape, supplied by the enforcement point (row 10).
- Add an optional exact-count callback argument, `exact_count` (new), to `fill_budget` (`scripts/agent/repository_context/selector.py:110`): when it is supplied the fill decision uses it; when it is absent the stage records the fail-closed reason and does not fill from an estimate.

## Alternatives considered
- Importing the budget model inside the selector: rejected by the pinned import list and by the data-only model boundary.
- Keeping the estimate as the fill decision: rejected by `REQ-006`, which makes the estimate path display-only.

## Implementation
### Target file
`scripts/agent/repository_context/selector.py`

### Procedure
1. Add `exact_count` (new) as an optional argument to `fill_budget`, and pass the allowance through `select()` unchanged for the existing callers.
2. Keep the reason-code strings and the copy-on-record behavior (Decision D3): the returned snapshot carries counts and reason codes only.
3. Do not add a top-k cutoff or a score floor, and do not make authority preference a multiplier (owner decision recorded in the module docstring).

### Method
- Change the decision input only; do not change ranking, framing, or persistence behavior.

### Details
- Reason codes remain `stage:count` pairs, so no content excerpt reaches a diagnostic path.

## Compatibility considerations
- Consumers import `select` through the package public API (`agent/repository_context/__init__.py`); adding an optional argument keeps existing calls valid.

## Security considerations
- Aggregate counts and codes only (REQ-010); no section text is carried into the returned result.

## Rollback considerations
- Revert the commit; the row is one argument and one decision branch.

## Validation plan
- `uv run pytest tests/agent/repository_context/test_selector.py` — the stage fills in rank order, records `_BUDGET` when sections are dropped, and the pinned import list is unchanged (plan Tests, `REQ-002` / `AC-2`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- The fill decision uses the exact allowance when available and reports the fail-closed reason when it is not, and the reason codes still report selection and exclusion counts.
- The pinned import list and the copy-on-record behavior are unchanged.

## Out of Scope
- The budget model and stage order (row 7), the enforcement call (row 10), the exact-tokenizer failure signal (row 11), the display of reason codes in `/debug verbose` (row 22), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `exact_count` (new) argument to `fill_budget` and pass the allowance through `select()` | Pending | — | — | Needs rows 7 and 11 first |
| 2 | Extend `tests/agent/repository_context/test_selector.py` with the exact-allowance and fail-closed cases | Pending | — | — | |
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
- **Requirement ID**: `REQ-002` (low-ranked Repository Context stage), `REQ-009` (selection and exclusion reasons) / `AC-2`, `AC-4`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/repository_context/selector.py`
