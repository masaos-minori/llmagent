## Goal
- Bound the shutdown cost of exact-hash dedup and make a partial finalization visible. One `on_session_stop` call walks `iter_events` at most once (REQ-001), dedup results stay unchanged including intra-batch matches (REQ-002), a per-event deadline callable stops the remaining events and the call returns whether it completed (REQ-003), and the candidate window and key semantics stay as they are (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `on_session_stop`, `_persist_event_with_dedup`, and `_find_exact_hash_duplicate` in `scripts/agent/memory/ingestion.py`; the companion tests are in the separate row-4 document of this Plan.
- Plan: `plans/20261221-094458_memrev004_dedup-full-scan-shutdown.md`, row 1.

## Assumptions
- Order: implement after the memrev002 procedure for this module (`implementations/20261221-101300_02_scripts_agent_memory_ingestion.py.md`), which adds the `event_type` term to `_find_exact_hash_duplicate`. This document indexes that key `(event_type, normalized hash)`; the Plan's `Depends on` bullet records the order. The memrev006 procedure for the same module only removes the `# ── Manual write ──` header, a different region.
- Events of one `on_session_stop` call all carry the service's own `repository` and `branch` (`extract_memories` receives `self._repo` and `self._branch`), so one index per call covers the whole candidate scope that `iter_events(repository, branch)` returns.
- The extractor creates new `event_id` values, so a batch event is never in the stored candidate walk; the single-use path (called directly by tests with an already stored event) must still skip the event's own id.
- One event already started is not interrupted; the deadline is checked before each event.
- The deadline is supplied as a `Callable[[], bool]`, so this module does not import `agent.session_persister`.

## Design decisions
- Index shape: a dict from `(event_type, normalized hash)` to the first matching `EpisodicEvent` in `iter_events` order, built with `setdefault`, which preserves the current first-match result; a saved event is added with `setdefault` so an older candidate keeps precedence.
- `_find_exact_hash_duplicate(event)` keeps its one-argument form: with no index passed it builds a single-use index (skipping the event's own id), so existing direct callers stay valid.
- Return a `bool` completion from `on_session_stop`: `True` when every event was processed (or none was extracted), `False` after a deadline stop.

## Alternatives considered
- A hash-only store accessor was rejected (the index needs the id and type, and the walk is already one pass); a worker thread was rejected (excluded by the issue's constraints).

## Implementation
### Target file
`scripts/agent/memory/ingestion.py`

### Procedure
1. Add a private builder `_build_dedup_index` (new) on the service: it walks `self._store.iter_events(self._repo, self._branch)` once and returns the dict described above, with an optional `exclude_event_id` (new) that skips that candidate.
2. Change `_find_exact_hash_duplicate(self, event, index=None)`: when `index is None`, build a single-use index with `exclude_event_id=event.event_id`; look up `(event.event_type, _normalized_hash(event.content))` and return the match, or `None`. Keep the docstring accurate (key, first match, window).
3. Change `_persist_event_with_dedup(self, event, index=None)`: pass `index` to the duplicate lookup; after a new event is persisted (not a duplicate), add it with `index.setdefault(key, event)` when an index was passed.
4. Change `on_session_stop(self, session_id, history, turn_id=None, deadline_spent=None) -> bool`: after extraction return `True` when no event was extracted (zero walks); otherwise build the index once; before each event, when `deadline_spent` (new) is given and returns `True`, log at warning level the processed and total counts and return `False`; after the loop log as today and return `True`.
5. Update the `on_session_stop` docstring: the single scan, the deadline stop, and the returned completion.

### Method
- `deadline_spent: Callable[[], bool] | None = None` with `Callable` imported from `collections.abc` if it is not already imported.
- Keep `_normalized_hash` and the embedding and relation steps unchanged.

### Details
- Do not change the candidate window (the whole repository and branch scope) or the near-duplicate path.
- The batch index is local to one call; do not store it on the service.

## Compatibility considerations
- The new parameters are optional and the return value is new, so existing callers (the `MemoryServices` facade passes three arguments today) keep working; a double that returns a bare mock yields a truthy result (checked in the Plan). The facade and persister are changed by their own documents.

## Security considerations
N/A: no new input; the same stored fields are compared.

## Rollback considerations
N/A: revert the commit; no persisted state changes.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_layer.py -q` (cases added by the row-4 document)
- `uv run ruff check scripts/agent/memory/ingestion.py` and `uv run mypy scripts/agent/memory/ingestion.py`
- `uv run lint-imports`

## Completion criteria
- A batch of several extracted events causes one `iter_events` call; zero extracted events cause none.
- Intra-batch duplicates are detected, first-match order is unchanged, and an event never matches itself.
- A spent deadline stops the remaining events and `on_session_stop` returns `False`; a full run returns `True`.

## Out of Scope
- The dedup key semantics (memrev002), timestamps (memrev001), the shutdown deadline design, moving ingestion to a worker thread, interrupting a single event once started.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the batch index, the saved-event update, the deadline check, and the completion result | Completed | 20261221-154237 | 20261221-154252 | Implement after the memrev002 procedure for this module Files: scripts/agent/memory/ingestion.py (index builder takes repository/branch args so the single-use path keeps event.repository/branch) |
| 2 | Tests are added by the row-4 document (`test_memory_layer.py`) | Completed | 20261221-155338 | 20261221-155338 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-155338 | 20261221-155338 |  |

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
- **Requirement ID**: `REQ-001` (one walk per call), `REQ-002` (dedup results unchanged), `REQ-003` (deadline callable and completion), `REQ-007` (window and key unchanged)
- **Source issue**: issues/20261221-022835_memrev004_dedup-full-scan-shutdown.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094458_memrev004_dedup-full-scan-shutdown.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101805
- **Related target files**: `scripts/agent/memory/ingestion.py`
