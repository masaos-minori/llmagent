## Goal

Convert the memory-finalization record to a per-session high-water `message_id` marker: rename the accessors, redefine the map semantics, add the `fetch_messages_after` (new) delegation, and document the marker/generation adjacency (REQ-001, REQ-003, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 1 of `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`. One file is modified: this module. No companion section: `tests/agent/test_session_message_repo.py` fails companion condition 2 — named in `Related Tests` of two Plan rows (this row and row 2) — so the test row has its own procedure document (seq 06).

## Assumptions

- Re-verified 2026-12-21 at HEAD `a3f83d580` (full re-verification, freshness exit 2): `_memory_finalized` at `scripts/agent/session.py:155`, accessors at `:111-122`, `switch_session` body `:124-131`, `SessionTarget` at `:77-84`, delegation pattern at `:229` (`self._message_repo.turn_start_marker(...)`); confirmed.
- Citation-checker findings classified by manual read in this cycle (content correct, symbol association is a prose artifact): `scripts/agent/session.py:155` reported `far` under symbol `switch_session` — line 155 is the count-map definition as claimed.
- Overlap judgment (Step 8b, post-freeze): `scripts/agent/session_message_repo.py` and `tests/agent/test_session_message_repo.py` are also targeted by the sessrev005 Plan (`capture_session_image` guard, comment-free one-line change). Judged compatible: sessrev005 edits only `capture_session_image`, disjoint from `fetch_messages_after` (new) and the new test cases; both plans only add to the test module. Implementing either order shifts the other's cited test line numbers by at most its own additions.
- UNK-01 (Needs confirmation, non-blocking, recommended proposal: keep the map in-process, no DB persistence): recorded here; pending the owner.
- UNK-02 (Needs confirmation, non-blocking, recommended proposal: accept persisted-rows-as-corpus; injected rows are memory-derived and deduped): recorded here; pending the owner.
- Validation finding recorded in this cycle: `tests/agent/test_agent_session.py` `TestMemoryFinalizedMarker` calls the renamed accessors directly and is not in the frozen target table nor in the Plan's testmon regression list — fixed minimally at the call site (the plan is archived; `amend_plan.py` refuses archived plans). `tests/agent/test_capacity_monitor.py` (record-call assertion) and `tests/integration/test_capacity_policy_invariant.py` (mock fixture reaching the new gate; the tuple unpack needs a concrete return) also executed the renamed path and were adapted minimally. Mock-only `memory_finalized_count.return_value` attributes in `tests/agent/test_repl.py` and `tests/agent/test_session_correlation_refresh.py` are never executed by the renamed path and left unchanged.

## Design decisions

- Session-keyed marker, not (session, generation)-keyed: message ids are monotonic across generations, so re-entry keeps the marker and finalizes only the new suffix (REQ-001); a generation-keyed record would force full re-finalization, contradicting AC-1.
- The docstring near `switch_session` records that generation gates freshness and the marker gates content position — one concept (monotonic session progress), different coverage (REQ-006).

## Alternatives considered

- Keeping the count key with a rename only: rejected — the count cannot identify the boundary after compression renumbers rows (`scripts/agent/session_message_repo.py:529` builds dicts without `message_id`).

## Implementation
### Target file
`scripts/agent/session.py`

### Procedure

- Rename `memory_finalized_count` (`:111`) to `memory_finalized_marker` (new) and `record_memory_finalized` (`:120`) to `record_memory_finalized_marker` (new); redefine the docstrings and the `:155` map as `session_id -> high-water message_id` (REQ-001).
- Add `fetch_messages_after(session_id, marker)` delegation to the cached `_message_repo` (pattern at `:229`) (REQ-003).
- Add the marker/generation adjacency sentence near `switch_session` (`:124-131`) (REQ-006).

### Method

Rename plus docstring redefinition; one additive delegation method; no behavior change in this file itself — the semantic change lands through the persister (row 3).

### Details

- `switch_session` is unchanged code: the marker map is not touched on re-entry, which is the re-entry behavior AC-1 relies on (REQ-001: ids never lower on reload).

- Companion test row: `tests/agent/test_session_message_repo.py` (row 6, own procedure document, seq 06; companion condition 2 fails — the file is named in `Related Tests` of rows 1 and 2).

## Compatibility considerations

- The renamed accessors' only production consumers are `scripts/agent/session_persister.py` (row 3, same change set); the testmon state-line modules (`test_session_restore.py`, `test_tool_round_completion.py`, `test_turn_persistence.py`, `test_undo_db_memory_parity.py`, `integration/test_session_recovery.py`) run the renamed path as regression (REQ-007, Plan Risks).
- `capture_snapshot` and `SessionPersistenceSnapshot` gain no fields (REQ-005).
- No `docs/` generated-reference references to the guard beyond the two targeted sentences (Plan check).

## Security considerations

- N/A: no trust boundary or config change.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Companion row cases (document 06) | `uv run pytest tests/agent/test_session_message_repo.py` | New `fetch_messages_after` (new) cases pass (AC-5) |
| Rename regression | `uv run pytest tests/agent/test_session_restore.py tests/agent/test_turn_persistence.py` | No missed consumer |
| Gates | `uv run python tools/run_validation_gates.py` | ruff and mypy report no finding |

## Completion criteria

- The record is a high-water `message_id` marker with marker-named accessors, the delegation exists, and the docstring documents marker/generation adjacency (REQ-001, REQ-003, REQ-006, AC-4).

## Out of Scope

- The persister gate rework (row 3); the repo query method (row 2); the `docs/` guard sentence (row 7); memory pipeline internals; cross-process marker persistence (UNK-01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 2 | Rename accessors, redefine the map, add the delegation, document marker/generation adjacency per Procedure (REQ-001, REQ-003, REQ-006) | Completed | 20261221-174500 | 20261221-180335 | Changed: `scripts/agent/session.py`; unplanned test fallout fixed minimally (see Assumptions) |
| 5 | Run the validation sequence including this document's gates (AC-6) | Completed | 20261221-174500 | 20261221-180335 | Gates Pass (ruff and mypy no finding); rename regression green; batch-end full suite 20270 passed / 1 skipped, diff-cover 97% |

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
- **Requirement ID**: `REQ-001`, `REQ-003`, `REQ-006`
- **Source issue**: `issues/20261221-012934_sessrev004_memory-finalized-length-heuristic.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-105320_sessrev004_memory-finalized-length-heuristic.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-152409
- **Related target files**: `scripts/agent/session.py`
