## Goal

Flip the store-layer pins that encode the silent-empty `k < 1` behavior into `ValueError` pins, so the
raise added in `scripts/db/store_impl.py` is regression-locked (REQ-005 reject invalid count parameters).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/db/test_db_store_impl.py:415-422` `test_vec_search_k_zero_returns_empty`: becomes a
  `pytest.raises(ValueError)` pin.
- `:424-431` `test_vec_search_k_negative_returns_empty`: becomes a `pytest.raises(ValueError)` pin.
- New pin: `k=True` (a `bool`) raises, so the bool rejection added in row 7 cannot regress.
- `:409-413` `test_vec_search_raises_type_error_for_non_bytes` and `:433-440`
  `test_vec_search_valid_k_delegates_to_db` stay unchanged: they pin the precedence and the happy path.

## Assumptions
- Row 7 (`scripts/db/store_impl.py`) lands first; the two flips are written against the raising version.
- Frozen row 11 cites `test_db_store_impl.py:380-394`; the two pins at HEAD `70d4833ce` are `:415-422` and
  `:424-431`. Frozen rows are not rewritten (Plan Freeze); the symbols are re-verified by name here.
- Both pins wrap the call in `patch("db.store_impl.validate_embedding_blob")` (as they do today) so the
  blob guard cannot mask the count guard; the flipped pins keep that patch.
- `mock_db.fetchall.assert_not_called()` stays in both flipped pins: an invalid `k` must not reach SQL.

## Design decisions
- Rename the two tests to `..._raises_value_error` instead of keeping the two returns_empty names: a pin
  whose name states the removed behavior invites a future reader to restore it (AC-005).
- Assert the message names the key (`match="k"`) rather than the exact sentence, matching how
  `scripts/rag/repository.py` count-parameter tests assert, so message wording can evolve.

## Alternatives considered
- Delete the two pins — rejected: AC-005 needs a failing test if the guard is removed, and deletion also
  loses the "no SQL call" assertion.
- Keep the pins and mark them `xfail` — rejected: the repository carries no xfail for behavior flips; the
  pins exist to lock the new contract.

## Implementation
### Target file
`tests/db/test_db_store_impl.py`
### Procedure
- Rewrite the two pins in place: build the `MagicMock` db and the 384-dim blob exactly as today, then
  `with pytest.raises(ValueError, match="k"):` around `store.vec_search(blob, k=0)` (and `k=-1`), keeping
  `mock_db.fetchall.assert_not_called()` after the block.
- Add `test_vec_search_bool_k_raises_value_error` (new) beside them with `k=True`.
- Do not touch the blob-type pin or the valid-`k` pin.
### Method
Two assertion flips, one rename each, plus one new pin; no fixture or helper changes.
### Details
- The pins live in the `SQLiteVectorStore` test class and construct the store over a `MagicMock` db, so no
  real database or sqlite-vec extension is needed.
- `k=True` must be passed with `# type: ignore[arg-type]` only if mypy complains; prefer a real
  `bool`-typed variable so the call stays typed (`k_value: bool = True`).

## Compatibility considerations
- Test-only file. No production contract changes.
- The `k=0` and `k=-1` callers found by the consumer scan are these pins only (row 7's Assumptions), so no
  other test expects the empty-list behavior.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit together with row 7's guard, so the suite never contains a flipped pin against the
old behavior.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Flipped pins | `uv run pytest tests/db/test_db_store_impl.py -k vec_search` | `k=0`, `k=-1`, `k=True` raise; valid `k` still returns pairs |
| Precedence | `uv run pytest tests/db/test_db_store_impl.py -k non_bytes` | `TypeError` pin unchanged |
| Mutation check | restore `if k < 1: return []` in `scripts/db/store_impl.py` locally, run the same command, then revert | the flipped pins fail |
| Lint | `uv run ruff check tests/db/test_db_store_impl.py` | clean |

## Completion criteria
- No pin in this module asserts an empty result for `k < 1` (AC-005).
- The module fails if the `vec_search` count guard is removed or if a bool `k` is accepted.
- The blob-type precedence pin stays green.

## Out of Scope
- `scripts/db/store_impl.py` (row 7).
- `scripts/db/store_protocols.py:70-71` — read-only reference.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Flip the `k=0` and `k=-1` pins to `ValueError` and rename them | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 2 | Add the bool-`k` pin | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 3 | Run the mutation check and the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |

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
- **Related target files**: `tests/db/test_db_store_impl.py`
