## Goal
- Make exact-hash dedup type-aware (REQ-001: a candidate matches only when the normalized content hash and `event_type` both match), so a multi-evidence message persists one row per classified type (REQ-002), and record the route A decision and the `recurrence` semantics in the docstrings (REQ-003). `_normalized_hash`, the `iter_events` candidate window, existing rows, and the near-duplicate path stay unchanged (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_find_exact_hash_duplicate` and the `_persist_event_with_dedup` docstring in `scripts/agent/memory/ingestion.py`, plus the companion dedup tests.
- Plan: `plans/20261221-094011_memrev002_dedup-ignores-event-type.md`, row 2 (companion: row 4).

## Assumptions
- Sequencing: the memrev004 Plan rebuilds this method into a batch index keyed by (event type, normalized hash), and the memrev006 Plan removes the dangling `# ── Manual write ──` header in the same module. Implement this document first; the memrev004 procedures then start from the type-aware key recorded here. The three edits touch different regions.
- `EpisodicEvent` and `_normalized_hash` are already available in `ingestion.py`; no import changes.
- The event type is a `StrEnum` member; comparison by `==` or `is` on the member is equivalent, and the existing candidates come from `iter_events` as `EpisodicEvent` objects with `event_type` populated.
- Existing rows are not rewritten: an already-collapsed row stays one row.

## Design decisions
- The key is the pair (normalized content hash, `event_type`); `resolution_state` is a function of the type at extraction, so it is not part of the key, and a later `verified` upgrade of an existing row does not defeat dedup.
- Keep the hash comparison inside `_find_exact_hash_duplicate`; the `event_type` term is added to the existing condition, not a second pass.

## Alternatives considered
- Route B (merge evidence groups in the extractor) and a three-part key were rejected by the owner decision and the Plan's Design section.

## Implementation
### Target file
`scripts/agent/memory/ingestion.py`

### Procedure
1. In `_find_exact_hash_duplicate`, extend the loop condition with `and candidate.event_type == event.event_type`.
2. Rewrite its docstring first line to say the match requires the same normalized content hash and the same `event_type`.
3. In the `_persist_event_with_dedup` docstring, state that an identical statement of the same type increments `recurrence`, that identical content of a different type persists as its own event, and that `recurrence` therefore means the same statement of the same type repeated.

### Method
- Keep the early-return order of `_persist_event_with_dedup` and the debug log message unchanged apart from the wording that now says "same content and type".

### Details
- Do not change `_normalized_hash`, the `iter_events` call, or the embedding path.
- Do not remove the `# ── Manual write ──` header here (memrev006 owns it).

### Companion test files
- `tests/agent/memory/test_memory_layer.py`
  - Procedure: In `TestCanonicalPipeline`, add (a) a case where the existing candidate has the same content but a different `event_type` and `_persist_event_with_dedup` saves the new event (`save_event` called once, `increment_recurrence` not called), and (b) a case where type and normalized content both match and `increment_recurrence` is called once. Extend `test_first_matching_candidate_wins_and_self_never_matches` with a leading candidate of identical content and a different type that must be skipped.
  - Validation: `uv run pytest tests/agent/memory/test_memory_layer.py -q`

## Compatibility considerations
- Behavior change on the write path only: events of different types with identical normalized content now both persist, which is the stated goal. The read path and schema are unchanged, so no migration is needed. Callers of `_find_exact_hash_duplicate` are `_persist_event_with_dedup` and the tests.

## Security considerations
N/A: no new input; the comparison is on already-sanitized, stored fields.

## Rollback considerations
N/A: revert the commit; rows persisted under the new rule remain valid.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_layer.py -q`
- `uv run ruff check scripts/agent/memory/ingestion.py tests/agent/memory/test_memory_layer.py` and `uv run mypy scripts/agent/memory/ingestion.py`
- `uv run lint-imports`

## Completion criteria
- Different types with identical normalized content both persist; the same type and content increments `recurrence`.
- Both docstrings record the decision and the semantics, and the updated tests pass.

## Out of Scope
- The dedup scan cost (memrev004), `_normalized_hash`, similarity relations, the candidate window, migration of existing rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `event_type` term and update both docstrings | Completed | 20261221-105117 | 20261221-105842 | Files: scripts/agent/memory/ingestion.py, tests/agent/memory/test_memory_layer.py docs/code edit applied |
| 2 | Add and extend the dedup cases in `test_memory_layer.py` | Completed | 20261221-105142 | 20261221-105142 | targeted: test_memory_layer.py 47 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-105849 | 20261221-105849 |  |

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
- **Requirement ID**: `REQ-001` (type-aware match), `REQ-002` (both types persist, same type increments), `REQ-003` (record the decision), `REQ-006` (hash and window unchanged)
- **Source issue**: issues/20261221-022833_memrev002_dedup-ignores-event-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094011_memrev002_dedup-ignores-event-type.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101300
- **Related target files**: `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_layer.py`
