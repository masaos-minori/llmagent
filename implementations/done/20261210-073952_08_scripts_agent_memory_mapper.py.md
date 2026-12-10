## Goal

Make `_floats_to_blob` validate every vector through the shared vector contract, with the configured dimension when the caller passes none, so a non-finite, boolean, non-numeric or wrong-length vector cannot reach `struct.pack` or `vec0` (`REQ-002` route validation through the shared helper; `AC-002`).

## Scope
**Release unit**: N/A: not part of a release unit

One helper call inside `_floats_to_blob` and its two new imports.

## Assumptions

- Verified 20261210: `scripts/shared/vector_validation.py` exists and exports `first_element_violation(values, expected_dims=None) -> VectorViolation | None` and `VectorFault`; it never raises and never carries vector contents. It was created by the RAG embedding-validation Plan, so the signature read here is the final one the Plan's Reference Files required.
- `scripts/db/store_protocols.py:get_embedding_dims()` (line 27) returns `QWEN3_EMBEDDING_DIMS = 1024`, and the session schema that creates `episodic_events_vec` is built with that same value (`scripts/db/session_consistency.py:215` calls `build_session_schema_sql(get_embedding_dims(), ...)`), so it is the configured dimension the row names.
- The two call sites are `scripts/agent/memory/write_ops.py:129` (passes `embed_dim`, which can be `None`) and `scripts/agent/memory/retriever.py:186` (`_floats_to_blob(embedding)`, no dimension). Both keep their call shape.
- The import direction is allowed by `.importlinter` (`agent` may import `db` and `shared`; only `mcp_servers.mdq` is forbidden for `agent`), and `uv run lint-imports` checks it.

## Design decisions

- Call `first_element_violation` with `expected_dims=expected_dim if expected_dim is not None else get_embedding_dims()`: the shared module deliberately never imports the dimension, and `db/store_protocols.py` is its single definition, so falling back there closes the current gap where a `None` dimension skips the length rule entirely.
- Keep the helper non-raising and raise `ValueError` in the mapper: the shared contract returns a `VectorViolation` so each call site keeps its own exception type, and `ValueError` is what `_floats_to_blob` already raises for the length rule. A `NOT_NUMERIC`, `NON_FINITE`, `OUT_OF_RANGE` or `LENGTH` fault all raise `ValueError` with the fault named.
- No local element loop or `math.isfinite` check is written here (`REQ-002`: "no parallel validation logic is added").

## Alternatives considered

- Validate in `write_ops.save_event` instead of the mapper: rejected, the KNN query path calls `_floats_to_blob` through `retriever.py:186` and would stay unvalidated.
- Let `struct.pack` fail on bad elements: rejected, `struct.pack` accepts booleans as `1.0`/`0.0` and packs NaN and Infinity, which is the defect the row removes.

## Implementation
### Target file
`scripts/agent/memory/mapper.py`

### Procedure
- Add `from shared.vector_validation import VectorViolation, first_element_violation` and `from db.store_protocols import get_embedding_dims` to the import block (module imports are at lines 15-18).
- Replace the body of `_floats_to_blob` (lines 21-31) so that it:
  - resolves `expected = expected_dim if expected_dim is not None else get_embedding_dims()`;
  - calls `violation = first_element_violation(values, expected_dims=expected)`;
  - raises `ValueError` naming the fault when `violation` is not `None` (the `LENGTH` message keeps the current wording `Embedding dimension mismatch: expected {expected}, got {len(values)}`; other faults use `Embedding {violation.fault} at index {violation.index} ({violation.value_repr})`);
  - otherwise returns `struct.pack(f"{expected}f", *values)`.
- Update the docstring (lines 22-24) to state that the shared contract is applied with `expected_dim`, defaulting to the configured dimension, and that non-numeric, non-finite and out-of-range elements raise `ValueError`.

### Method
- The function keeps its signature `(values: list[float], expected_dim: int | None = None) -> bytes`; only its body and docstring change, so both call sites stay untouched.

### Details
- `first_element_violation` checks the count first, then each element in order, so a wrong-length list is reported before any element fault, which is what the pinned mapper test asserts.
- The vector is packed as exactly `expected` floats; a list that passed the count rule cannot produce a shorter blob.

### Companion test files
- `tests/agent/memory/test_mapper.py`
  - Procedure: add a `_floats_to_blob` case class with four cases against `get_embedding_dims()` floats: a wrong-length list raises `ValueError` naming "dimension mismatch"; a list containing `float("nan")` and one containing `float("inf")` raise `ValueError`; a list containing `True` raises `ValueError`; a list containing a string raises `ValueError`. Keep the existing `TestRowToEvent` cases unchanged.
  - Validation: `uv run pytest tests/agent/memory/test_mapper.py` passes, and each new case fails against the pre-change code (wrong length with no `expected_dim`, `nan`, `inf`, `True` all packed today).

## Compatibility considerations

- Behavior change, not a signature change: a `None` dimension call that packs any length today now requires `get_embedding_dims()` floats. `scripts/agent/memory/retriever.py:186` is the only such call in `scripts/`. 3b correction (20261210): the original assumption that the retriever fixtures use full-length vectors was wrong — `tests/agent/memory/test_memory_retriever.py` used `_EMBED_DIM = 384` and `[0.1] * 3` fake embeddings, which the new default validation rejects. That fixture was updated to `_EMBED_DIM = get_embedding_dims()` and `[0.1] * _EMBED_DIM`; `tests/agent/memory/test_memory_vec_session.py` 4-length fake vectors are red until Plan row 21 pins them, and `tests/agent/memory/test_memory_layer.py` needs no change because its retriever is mocked.
- `write_ops._insert_event` (`scripts/agent/memory/write_ops.py:129`) keeps its own `embed_dim` argument; a caller that passes a dimension different from `get_embedding_dims()` keeps its own check, as today.

## Security considerations

- Rejecting `NaN`, `Infinity`, booleans and out-of-float32-range values at the pack boundary keeps malformed provider data out of `episodic_events_vec`, where a stored non-finite vector is only detected later by the consistency probes (`scripts/db/session_consistency.py:158` counts them separately).

## Rollback considerations

- N/A: revert the commit. Rolling back only this row leaves `tests/agent/memory/test_mapper.py` failing, so revert it together with its companion row.

## Validation plan

- `uv run pytest tests/agent/memory/test_mapper.py tests/agent/memory/test_memory_store.py tests/agent/memory/test_memory_retriever.py`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts -c pyproject.toml`.
- `uv run lint-imports` (the new `agent.memory` to `db.store_protocols` and `shared.vector_validation` imports must stay inside the kept contracts).

## Completion criteria

- `_floats_to_blob` contains no local element check, `rg -n "first_element_violation" scripts/agent/memory/mapper.py` matches, and the four new mapper cases plus the retained `TestRowToEvent` cases pass.

## Out of Scope

- The provider-response validation (`scripts/agent/memory/embedding_client.py`, Plan row 9) and the KNN bound change (`scripts/agent/memory/retriever.py`, Plan row 11).
- Adding a Memory-side dimension setting: `memory_embed_dim` does not exist in
  `config/agent.toml` today (3b correction: the key is added later by the frozen
  `plans/20261209-201423_test002_embedding-dimension-pins.md`), and this Plan does not
  add a reader for it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-095626 | 20261210-100249 | Files: scripts/agent/memory/mapper.py, tests/agent/memory/test_mapper.py |
| 2 | Add or update tests per Validation plan | Completed | 20261210-100249 | 20261210-100249 | test_mapper.py TestFloatsToBlob added, 4 tests pass; test_memory_retriever.py fake-embedding fixtures realigned to get_embedding_dims, 3b correction: original fixture assumption was wrong; 331 memory tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-100249 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261210-100249 | 20261210-100249 | N/A: agent_11_04 regeneration owned by Plan rows 23-25,27 in the same batch |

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
- **Requirement ID**: `REQ-002` (reject non-finite, boolean, non-numeric and wrong-dimension vectors through the shared helper), `REQ-007` (regression tests)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `scripts/agent/memory/mapper.py`, `tests/agent/memory/test_mapper.py`
