## Goal

Make `SQLiteVectorStore.vec_search()` reject `k < 1` with a named-key `ValueError` instead of silently
returning an empty list, so the store layer follows the raise pattern the rag layer already uses
(REQ-005 reject invalid count parameters).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/db/store_impl.py:52-57`: replace `if k < 1: return []` with a `ValueError` naming `k`.
- Keep `validate_embedding_blob(embedding)` first and the query/return shape (`:58-62`) unchanged.

## Assumptions
- The frozen row cites `store_impl.py:52-55`; the guard is at `:53-57` at HEAD `70d4833ce` (the row also
  predates the `validate_embedding_blob` call now at `:55`). Frozen rows are not rewritten (Plan Freeze).
- The raise pattern is `scripts/rag/repository.py:142-147`, which rejects a non-int or `bool` `top_k` and
  a value `<= 0` with `Invalid top_k: {top_k}. Must be an integer greater than zero.`
- No production call site passes `k < 1`: `rg "vec_search\(" scripts/` finds only the protocol
  (`scripts/db/store_protocols.py:70`) and this implementation; the only `k=0`/`k=-1` callers are the test
  pins row 11 flips.
- `scripts/db/store_protocols.py:70-71` documents "Return up to k ... pairs" and states no `k < 1`
  behavior, so the protocol needs no text change and is not a frozen row of this Plan.

## Design decisions
- Validate the blob before `k`: `tests/db/test_db_store_impl.py:410-414` pins a `TypeError` for a
  non-bytes embedding, and keeping the order preserves that precedence.
- Raise `ValueError` naming the key (`k`) rather than returning empty or clamping to 1, so a caller
  cannot mistake "no neighbors" for "invalid request" (AC-005).

## Alternatives considered
- Clamp `k` to 1 — rejected: it invents a query the caller never asked for and keeps the silent behavior
  REQ-005 removes.
- Raise `TypeError` for a non-int `k` — rejected: `repository._validate_top_k` already raises `ValueError`
  for that same case, and one exception type keeps the count-parameter contract uniform.

## Implementation
### Target file
`scripts/db/store_impl.py`
### Procedure
- After `validate_embedding_blob(embedding)`, add a guard: `if isinstance(k, bool) or not isinstance(k, int) or k < 1:`
  raise `ValueError` whose message names `k` and the accepted range.
- Delete the `return []` branch.
- State the raise in the docstring at `:53`.
### Method
One guard block replaces one early-return branch; the sqlite-vec query itself is untouched.
### Details
- The docstring becomes "Search for k nearest neighbors ... Raises ValueError if k is not an integer >= 1."
- `int(row[0])`/`float(row[1])` coercion at `:62` stays: it normalizes sqlite row types, not the count.

## Compatibility considerations
- Behavior flip for invalid input only. `scripts/db/store_protocols.py:70` declares the method signature;
  the raise is a narrowing of accepted inputs, not a signature change.
- No production caller passes an invalid `k` (Assumptions), so no service restart ordering risk beyond the
  Plan's Phase 7 deployment step.

## Security considerations
N/A: numeric argument validation; no SQL text is built from `k` (the value is a bound parameter at `:60`).

## Rollback considerations
N/A: revert the commit. Row 11's pins must be reverted in the same commit range if this is rolled back.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Flipped pins | `uv run pytest tests/db/test_db_store_impl.py -k vec_search` | `k=0` and `k=-1` now raise (row 11) |
| Blob pins unchanged | `uv run pytest tests/db/test_db_store_impl.py -k non_bytes` | `TypeError` precedence preserved |
| Type/lint/security | `uv run ruff check scripts/db/store_impl.py`; `uv run mypy scripts/db/store_impl.py`; `uv run bandit scripts/db/store_impl.py` | clean |

## Completion criteria
- `vec_search(blob, 0)` and `vec_search(blob, -1)` raise `ValueError` naming `k` (AC-005).
- `vec_search(blob, 1)` and `vec_search(blob, 5)` still delegate to `fetchall` unchanged.
- The store layer no longer has a count parameter that silently returns an empty result.

## Out of Scope
- `tests/db/test_db_store_impl.py` pin flips (row 11).
- `scripts/db/store_protocols.py` and `scripts/rag/repository.py` — read-only references.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the `k < 1` empty-return branch with a named-key `ValueError` | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 2 | Confirm the flipped pins in row 11 pass | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |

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
- **Requirement ID**: REQ-005 (reject invalid count parameters with a named-key `ValueError`)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/db/store_impl.py`
