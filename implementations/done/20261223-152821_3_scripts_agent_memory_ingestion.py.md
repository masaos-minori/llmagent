## Goal
Both dedup methods require the index and the threshold wrapper is gone (REQ-003).

## Scope
**Release unit**: cleanup
- In scope: `scripts/agent/memory/ingestion.py`.
- Out of scope: Dedup results, SQL, `on_session_stop` flow.

## Assumptions
- memref001 (vector-disabled ingestion) and memref002 (trimming stage) are already implemented, so the retriever, injection module, and test module are in their post-change state.
- In production the event is persisted after the lookup, so it can never be its own stored candidate; the exclusion argument protected only the index-less test path.
- `FtsRetriever._recency_days` is read by scoring and stays.

## Design decisions
- Delete the ignored inputs; require the dedup index; read the policy threshold directly.

## Alternatives considered
N/A: the Plan Design chose constants over a zero-argument function.

## Implementation
### Target file
`scripts/agent/memory/ingestion.py`

### Procedure
Make `index` required in `_persist_event_with_dedup` and `_find_exact_hash_duplicate`, delete the index-less fallback and the `exclude_event_id` argument of `_build_dedup_index`, and inline the policy threshold in `_canonical_neighbor_ids`.

### Method
Edit the file.

### Details
- `_persist_event_with_dedup(self, event, index)`; the final `if index is not None:` guard becomes an unconditional `index.setdefault(...)`.
- `_find_exact_hash_duplicate(self, event, index)` returns `index.get((event.event_type, _normalized_hash(event.content)))`; docstring drops the single-use index sentence.
- `_build_dedup_index(self, repository, branch)` has no exclusion; remove the `continue` branch and the docstring sentence.
- Delete `_canonical_dedup_threshold`; in `_canonical_neighbor_ids` use `threshold = self._dedup_policy.threshold`.
- `rg -n "exclude_event_id|_canonical_dedup_threshold" scripts` returns nothing.

### Companion test files
- `tests/agent/memory/test_memory_layer.py`
  - Procedure: Add a small helper that builds the index with `svc._build_dedup_index("repo", "main")` and pass it to every `svc._persist_event_with_dedup(...)` and `svc._find_exact_hash_duplicate(...)` call that omits it; in the first-match case drop the entry that carries the event's own id and the `self never matches` wording (it tested the removed exclusion). `mock_store.iter_events.assert_called_once_with("repo", "main")` must still hold.
  - Validation: `uv run pytest tests/agent/memory/test_memory_layer.py -q -p no:randomly`: pass.

## Compatibility considerations
Behavior is unchanged for every production call.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/memory/ingestion.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-3`: dedup results are unchanged and the removed names are gone.

## Out of Scope
- Dedup results, SQL, `on_session_stop` flow.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-003119_memref005_memory-unused-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015045_memref005_memory-unused-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-152821
- **Related target files**: `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_layer.py`
