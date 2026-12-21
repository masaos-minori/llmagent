## Goal
- Replace the length-keyed "already finalized" guard for memory finalization with a per-session `message_id` high-water marker that survives compression and session re-entry, and gate finalization on "persisted rows exist beyond the recorded boundary" so only the new suffix is finalized.

## Priority
Low

## Scope
- **In-Scope**: changing `AgentSession._memory_finalized` from `session_id -> n_messages` to `session_id -> high-water message_id` (renamed accessors); a new `SessionMessageRepository.fetch_messages_after(session_id, marker)` query and its `AgentSession` delegation; reworking `SessionPersister.persist_session_memories` to fetch the persisted suffix beyond the recorded marker, pass only that suffix to `on_session_stop`, and record the new marker atomically with successful finalization; docstring alignment in `session_transition.py` and `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`; new tests for both failure directions.
- **Out-of-Scope**: memory extraction/dedup internals (`scripts/agent/memory/`, per the issue's Constraints); cross-process finalization state (the map stays in-process; DB persistence tracked as UNK-01); the warn-only finalization failure decision in `session_transition.py` (issue's Out-of-Scope); the retired persist step context (session_transition UNK-03 note).
- **Dependencies**: `scripts/agent/services/session_transition.py` UNK-03 note (retired persist step) — context for why the duplicate guard lives in the persister now; no ordering dependency between Plans or Issues remains open.
- **Depends on**: N/A: none

## Background
`scripts/agent/session.py` stores `self._memory_finalized: dict[int, int]` (`session_id -> n_messages`, line 155) with `memory_finalized_count` (line 111) and `record_memory_finalized` (line 120); `switch_session` (lines 125-131) advances `_generation` "even when the same session id is loaded again" and does not touch the map. `scripts/agent/session_persister.py` `_already_finalized` (lines 282-293) returns True when `len(snap.history) <= finalized`; on successful `on_session_stop` the persister records `record_memory_finalized(snap.session_id, len(snap.history))` (lines 340-342). `SessionTransitionService._finalize_old_session` (lines 143-175, called from `load` at `:107` and `clear_new` at `:121`) runs the same persist path with no generation-keyed record. `tests/agent/test_session_persister.py` locks the grown-history case (`test_a_grown_history_is_finalized_again` at line 690) and the unchanged-history skip (`test_skips_an_already_finalized_history` at line 680), but has no re-entry or compressed-shorter case (line numbers corrected in this cycle). The `messages` table uses `message_id INTEGER PRIMARY KEY AUTOINCREMENT` (`scripts/db/schema_sql.py:92`), so ids never shrink: `replace_messages` (compression persistence, `scripts/agent/session_message_repo.py:210-220`) deletes the session's rows and re-inserts them with fresh, higher ids. The undo infrastructure already expresses exactly this boundary shape: `turn_start_marker` returns `MAX(message_id)` per session (lines 263-277) and `delete_messages_from` deletes rows strictly `> marker` (lines 279-300); `fetch_messages` (line 492) parses `message_id` today only for the corrupt-record warning. The issue's memory-pass resolution confirms re-running `on_session_stop` over the same history only increments `recurrence` (cost-only for direction (a)); direction (b) (compressed-shorter skip) stands unfixed by dedup.

## Problem
(a) Reloading a finalized session id and adding turns re-runs LLM memory extraction over the whole history — wasted work on the already-finalized prefix, contained only by the memory layer's hash dedup. (b) If the reloaded history is later compressed to at or below the recorded message count, `_already_finalized` skips finalization entirely even though new turns exist (compression re-inserts rows with new, higher ids while shrinking the length), silently losing memory extraction for the new turns.

## Reason for Change
Session load/switch is a normal operation and compression rewrites the rows the length key was counting. The guard's key (history length) is not a safe proxy for "these rows are already finalized"; the repository already has a monotonic, compression-surviving key (`message_id`) used the same way by the undo floor.

## Implementation Intent
Record the finalized high-water mark as a `message_id` per session id, gate finalization on "persisted rows with `message_id` beyond the recorded marker exist", finalize only those rows, and update the marker atomically with successful finalization. Document the marker next to the existing generation counter so one concept (monotonic session progress) underlies both.

## Requirements
- `REQ-001`: `AgentSession` records memory finalization as a high-water `message_id` marker (`session_id -> marker`), not a message count: rename `memory_finalized_count`/`record_memory_finalized` to marker-named accessors (`memory_finalized_marker` / `record_memory_finalized_marker`) and update their docstrings; the recorded value is the persisted `message_id` high-water at finalization time. `message_id` is monotonic across compression and re-entry (`scripts/db/schema_sql.py:92` AUTOINCREMENT; `replace_messages` re-inserts with higher ids), so the marker survives both.
- `REQ-002`: The finalization gate is "rows beyond the recorded boundary exist": with a recorded marker and no persisted rows with `message_id > marker`, finalization is skipped (the existing INFO skip log is preserved); a history compressed to fewer rows than the old recorded count still finalizes because the compressed rows carry higher ids.
- `REQ-003`: When finalizing, `on_session_stop` receives only the persisted rows with `message_id > recorded marker` (the new suffix) converted to `HistoryMessage`, and on success the marker is updated to the suffix high-water in the same call — never on failure (existing containment semantics). With no recorded marker (value 0), the full persisted row set is finalized (first-time semantics).
- `REQ-004`: The memory ingestion/dedup pipeline (`scripts/agent/memory/`) is unchanged; `on_session_stop`'s signature is unchanged.
- `REQ-005`: The map stays process-lifetime and in-process (no DB persistence, no schema change); `capture_snapshot` and `SessionPersistenceSnapshot` gain no fields (the marker is read live through the session, keyed by `snap.session_id`); the deadline-skip and capacity-admission ordering of `persist_session_memories` is preserved.
- `REQ-006`: The marker's generation semantics are documented next to `switch_session`'s generation counter: the generation gates task/snapshot freshness, the marker gates finalization by content position; both express monotonic session progress and neither covers the other's map.
- `REQ-007`: Existing persister and session-transition tests stay green (mocks adapted to the renamed accessors and the suffix fetch); new tests cover both directions: re-entry finalizes only the new suffix, and a compressed-shorter history still finalizes its new turns; `fetch_messages_after` gets repository-level coverage against a real DB.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify | Change `_memory_finalized` semantics to `session_id -> high-water message_id`; rename `memory_finalized_count` (line 111) to `memory_finalized_marker` and `record_memory_finalized` (line 120) to `record_memory_finalized_marker` with docstrings defining the marker; add a `fetch_messages_after(session_id, marker)` delegation to the cached `_message_repo` (pattern at line 229); document marker/generation adjacency near `switch_session` (lines 125-131). | REQ-001, REQ-003, REQ-006 | `scripts/agent/session.py:155` (`dict[int, int]` count map), `:111-122` (accessors), `:125-131` (`switch_session` advances generation only). | `tests/agent/test_session_persister.py`, `tests/agent/test_session_message_repo.py` | Verified |
| `scripts/agent/session_message_repo.py` | Modify | Add `fetch_messages_after(session_id, marker) -> tuple[list[LLMMessage], int]`: `SELECT message_id, role, content, tool_calls, tool_call_id FROM messages WHERE session_id = ? AND message_id > ? ORDER BY message_id`, reusing `fetch_messages`' row parsing (line 492 onward); returns (messages, new high-water marker, 0 when no rows); raises `sqlite3.Error` like the sibling queries. | REQ-002, REQ-003 | `scripts/agent/session_message_repo.py:492-545` (`fetch_messages` query shape), `:263-300` (`turn_start_marker` / `delete_messages_from` — the existing `> marker` boundary precedent). | `tests/agent/test_session_message_repo.py` new case | Verified |
| `scripts/agent/session_persister.py` | Modify | Rework the already-finalized gate in `persist_session_memories`: read `memory_finalized_marker(snap.session_id)`, fetch the persisted suffix via the session delegation; recorded marker > 0 with empty suffix -> keep the INFO skip and return; otherwise convert the suffix rows to `HistoryMessage` (existing `_history_messages` normalization) and pass only the suffix to `on_session_stop`; on success record `record_memory_finalized_marker(snap.session_id, new high-water)`; suffix-read `sqlite3.Error` falls into the existing containment (no marker recorded). Deadline skip, stale-generation check, capacity admission, and no-memory-facade skip keep their order and semantics. `_already_finalized` is replaced by this gate. | REQ-002, REQ-003, REQ-005 | `scripts/agent/session_persister.py:282-293` (length gate), `:327-347` (persist flow, `record_memory_finalized(snap.session_id, len(snap.history))` at `:340-342`, containment except at `:343-346`). | `tests/agent/test_session_persister.py` | Verified |
| `scripts/agent/services/session_transition.py` | Modify | Docstring-only: update the `memory_finalized_count` reference in `_finalize_old_session`'s docstring (line 147) to the marker accessor and boundary semantics. No code change: the finalize path already delegates to `persist_session_memories`. | REQ-001 | `scripts/agent/services/session_transition.py:143-175` (docstring mentions `memory_finalized_count`; call at `:162`). | `tests/agent/services/test_session_transition.py` (persister is mocked; expected unchanged) | Verified |
| `tests/agent/test_session_persister.py` | Modify | Adapt `_memory_ctx` (line 613) and the finalize mocks to the renamed accessors and a mocked suffix fetch (`memory_finalized_marker`, `fetch_messages_after` returning rows with ids); convert `test_skips_an_already_finalized_history` (line 680) and `test_a_grown_history_is_finalized_again` (line 690) to marker semantics; add: re-entry test (recorded marker 10, persisted rows 11-12 -> `on_session_stop` receives only those two rows, marker recorded as 12) and compressed-shorter test (recorded marker 10, snapshot history shorter than 10 rows but persisted suffix non-empty -> finalization runs, new turns included); convert `test_converts_history_and_records_finalized_after_success` (line 628) to the suffix/marker contract. | REQ-002, REQ-003, REQ-007 | `tests/agent/test_session_persister.py:613-624` (`_memory_ctx` fixture), `:628-641` (record assertion `record_memory_finalized.assert_called_once_with(7, 2)`), `:680,690` (skip/grown locks; line numbers corrected in this cycle). | new cases in this file | Verified |
| `tests/agent/test_session_message_repo.py` | Modify | New class/cases for `fetch_messages_after` against the real DB fixture: rows strictly `> marker` in `message_id` order, `(messages, marker)` tuple values, empty result for no rows beyond the marker, and the compression re-insert case (rows re-inserted via `replace_messages` all land above a marker recorded before compression). | REQ-002, REQ-007 | `tests/agent/test_session_message_repo.py:1049-1063` (`TestStrictModeReplaceMessages` — the compression-persistence fixture pattern). | new cases in this file | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Align the guard sentence (line 44): "a session whose history was already finalized is not extracted again from an unchanged history" describes the length proxy; restate it as the boundary-marker semantics (not extracted again until persisted rows exist beyond the finalized boundary). Wording only, no new page. | REQ-001, REQ-002 | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:44` (guard sentence); `docs/23_agent/agent_11_01_memory-overview-and-modes.md:64` ("A history already finalized is not extracted again" — confirmed compatible as written, no edit). | N/A (documentation gate only) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/schema_sql.py` | Line 92: `message_id INTEGER PRIMARY KEY AUTOINCREMENT` — the monotonicity guarantee the marker depends on; unchanged by this Plan. | REQ-001 |
| `scripts/agent/memory/ingestion.py` | `on_session_stop` (line 89) signature and dedup flow — the out-of-scope consumer the persister must keep calling unchanged. | REQ-004 |
| `scripts/agent/session_persister.py` | `_history_messages` (lines 262-280) conversion and the snapshot/generation gating (`_snapshot_is_live`, lines 192-198) the new gate must not disturb. | REQ-003, REQ-005 |
| `tests/agent/services/test_session_transition.py` | Finalization tests mock the persister (`persist_session_memories` at `:95,191,198`); confirms the transition service itself needs no test conversion. | REQ-007 |
| `tests/agent/test_history_compression_consistency.py` | Regression reference: exercises `replace_messages` persistence whose id behavior the marker relies on. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-002, REQ-003): A persister test re-enters a finalized session id (recorded marker 10), adds persisted rows 11-12, and asserts `on_session_stop` receives only those two rows and the marker is recorded as 12.
- `AC-2` (REQ-002): A test compresses below the old recorded message count (snapshot history shorter than the old length, persisted suffix non-empty with ids above the marker) and asserts finalization runs and includes the new turns.
- `AC-3` (REQ-003): The recorded marker is updated only after a successful `on_session_stop`; failure paths (injected error, spent deadline, stale generation, capacity refusal) leave the marker unchanged — the existing tests plus the new cases assert this.
- `AC-4` (REQ-007): Existing `tests/agent/test_session_persister.py` and `tests/agent/services/test_session_transition.py` pass with adapted mocks and unchanged transition assertions.
- `AC-5` (REQ-002, REQ-007): `fetch_messages_after` returns rows strictly above the marker in id order, verified against a real DB including the compression re-insert case.
- `AC-6` (all): `uv run ruff check` and the CI mypy form report no finding on the changed files.

## Tests
- New `tests/agent/test_session_persister.py` cases: re-entry suffix-only finalization with marker update (AC-1); compressed-shorter history still finalizes (AC-2); marker not recorded on failure (AC-3, extending the existing containment case).
- New `tests/agent/test_session_message_repo.py` cases: `fetch_messages_after` against the real DB fixture — strict `> marker` boundary, id-ordered rows, empty suffix, post-compression rows land above a pre-compression marker (AC-5).
- Conversion (behavior-preserving): `_memory_ctx` mocks and the skip/grown locks in `tests/agent/test_session_persister.py` move to the marker API with equivalent assertions.
- Regression: `tests/agent/services/test_session_transition.py` (persister mocked, expected untouched); `tests/agent/test_history_compression_consistency.py` for the id-behavior it exercises. Targeted pytest on these modules; no full-suite run, per the issue's Testing Expectations.

## Documentation Impact
One wording alignment in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` line 44, whose guard sentence names the length proxy ("not extracted again from an unchanged history"); the memory-overview sentence (`agent_11_01` line 64) is confirmed to remain true as written. No new documentation page (per the issue).

## Assumptions
- `message_id` monotonicity holds across `replace_messages`' delete-then-reinsert because the column is AUTOINCREMENT (verified `scripts/db/schema_sql.py:92`); SQLite never reuses ids after a full session wipe.
- Parity contract: persisted `messages` rows correspond to the session's turn rows (turn writes run through the persistence boundary; compensation and undo keep memory and DB converged), so finalizing persisted rows finalizes the turn content — with the deliberate corpus consequence recorded in Risks and UNK-02.
- "Snapshot capture continues to carry whatever the new record reads" is read as: no new snapshot fields; the marker and suffix are read live through `AgentSession`, keyed by `snap.session_id`.
- `ctx.session` in production is a real `AgentSession`; the persister test fixtures mock the renamed accessors, matching the existing `_memory_ctx` MagicMock pattern.
- Overlap judgments (Step 8b, post-freeze report):
  - `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` — also targeted by the memrev003 Plan (line 164, the injection/retriever dedup sentence). Judged compatible: this Plan edits only the line 44 already-finalized guard sentence; different sentence, different section, no design contradiction.
  - `scripts/agent/services/session_transition.py` — also targeted by the sessrev001 Plan (module docstring line 13, comment-only). Judged compatible: this Plan edits only the `_finalize_old_session` docstring (line 147); both changes are comment-only and disjoint; implementing either order shifts the other's cited line number by at most its own edit.
  - `scripts/agent/session_persister.py` — also targeted by the memrev004 Plan (passes the deadline callable to `on_session_stop` and records the finalized mark only on call completion). Judged compatible and complementary: memrev004 gates when the mark is recorded (completion), this Plan defines what is recorded (the suffix high-water marker) and what is passed (the persisted suffix). Both keep "record only on success", so after a partial finalization the unrecorded marker lets the next finalize re-fetch and re-finalize the same suffix — dedup makes the re-run cost-only. If memrev004 lands first, Step 3 must preserve its callable forwarding and completion-conditioned recording; if this Plan lands first, memrev004's gate applies to the marker record unchanged.
  - `tests/agent/test_session_persister.py` — the memrev004 Plan adds partial-completion and callable-forwarding cases to the same memories-test block. Judged compatible: this Plan converts `_memory_ctx` mocks and the skip/grown locks and adds two cases; whichever lands second adapts the shared fixture to both contracts (completion-conditioned recording + suffix/marker mocks).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the finalization boundary should persist to the DB so a process restart also benefits (the issue's Unresolved Questions 2; the issue assumes process-lifetime scope, and the issue's Constraints keep it). Needs confirmation. Recommended proposal: keep the map in-process for this change; DB persistence (e.g. alongside `undo_floor_message_id` in the `sessions` row) is a separate follow-up. | Owner decision. | Confirm with the owner after the Plan is implemented; file a follow-up issue if DB persistence is wanted. | False |
| UNK-02 | First-time finalization (no recorded marker) now feeds `on_session_stop` the persisted rows rather than the live memory history, excluding rows never persisted (e.g. memory-injected ephemeral rows that `replace_messages` filters out). Needs confirmation. Recommended proposal: accept it — persisted rows are the recovery source and the parity contract makes them the turn corpus; injected rows are memory-derived and already deduped by the ingestion pipeline. | Whether any consumer depends on finalizing unpersisted memory rows (none found in the consumer scan). | Owner decision; if unpersisted rows must be finalized, report before changing the corpus in this Plan. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session.py` | Modify | Medium: identity-state accessor rename touches the persister and mock-based tests; one new delegation method | 7 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/session_message_repo.py` | Modify | Low: one additive query method; existing queries untouched | 3 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/session_persister.py` | Modify | Medium: shutdown + transition finalization behavior; single production call site pair (`scripts/agent/repl.py:134`, `scripts/agent/services/session_transition.py:162`) | 14 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/session_transition.py` | Modify | Low: docstring only | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_persister.py` | Modify | Low: test only | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_message_repo.py` | Modify | Low: test only | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low: one sentence | 9 | High (100% single author) | not applicable (docs rsynced, not deploy target) |

## Design
- Marker shape (per the AI instruction, designed before editing and confirmed against infrastructure): `session_id -> high-water message_id`. `message_id` is `INTEGER PRIMARY KEY AUTOINCREMENT` (`scripts/db/schema_sql.py:92`), so it is globally monotonic in the DB: it survives compression (`replace_messages`, `scripts/agent/session_message_repo.py:210-220`, re-inserts with higher ids) and re-entry (reload never lowers ids). The existing infrastructure expresses the boundary exactly: `turn_start_marker` (MAX message_id per session, `scripts/agent/session_message_repo.py:263`) and `delete_messages_from` (`> marker`, `scripts/agent/session_message_repo.py:279`) already use this shape for compensation; `fetch_messages_after` is the read-side sibling, confirming the issue's instruction requirement before editing.
- Session-keyed, not (session, generation)-keyed: message ids are monotonic across generations, so a single session-keyed high-water satisfies both acceptance directions — a generation-keyed record would force re-entry (new generation, empty record) to re-finalize the full history, contradicting AC-1. The (id, generation) pair stays owned by `SessionTarget`/`switch_session` for task and snapshot freshness (`scripts/agent/session.py:77-84`); the marker docstring near `switch_session` records that the two counters express one concept — monotonic session progress — with different coverage (REQ-006).
- Atomicity (per the AI instruction): the marker is updated only in the same statement sequence after a successful `on_session_stop` (today `record_memory_finalized` sits at `scripts/agent/session_persister.py:340` inside the success block; the failure containment at `scripts/agent/session_persister.py:343-346` records nothing). Suffix-read failures raise into the same containment before any finalization runs, so a failed read cannot advance the marker.
- Corpus choice: finalization content becomes the persisted suffix (DB rows with `id > marker`) instead of the snapshot history. This is what makes "finalize only the new suffix" expressible at all: memory rows carry no `message_id` (`fetch_messages` builds role/content/tool_calls dicts, `scripts/agent/session_message_repo.py:529`), so no memory-side slice can identify the boundary after compression renumbers rows. Consequence for first-time finalization recorded as UNK-02; risk recorded below.
- Gate ordering preserved: deadline skip -> stale-generation -> (new) marker+suffix read -> capacity admission -> memory facade check -> `on_session_stop` -> marker record. The suffix read is one bounded DB read placed after the deadline check, consistent with the persister's existing synchronous bounded-read pattern; the INFO "already finalized" skip log is kept for the recorded-marker/empty-suffix case.
- Path B analysis record (7 target rows): architecture — `lint-imports` was reported 10 contracts kept / 0 broken at this HEAD in this batch; the Plan adds no import edges (persister keeps using `ctx.session` delegation; repo method is internal to `session_message_repo`). Dependency graphing — the concrete change list is the seven target rows; consumer scan (`scan_change_consumers.py --seed memory_finalized_count`) found no production consumer outside `session_persister.py` (the only call sites) and a docstring mention in `session_transition.py`; testmon state line lists test files that execute `scripts/agent/session.py` (`test_session_restore.py`, `test_tool_round_completion.py`, `test_turn_persistence.py`, `test_undo_db_memory_parity.py`, `integration/test_session_recovery.py`) as the rename regression scope. Historical — churn per `tools/fill_affected_areas.py` 30-day counts (single-author, `High` bus factor). Operational dependency inspection — not applicable (no MCP/dependency change); persisted schema check — not applicable (no DDL change: the marker stays in the in-process map; UNK-01 covers any future DB persistence).
- Predictable fallout check: no new module, inventory/tool change, or covered instruction file text; `session_message_repo.py` and `session_persister.py` gain one method/branch each and stay within module-size headroom (reported by `fill_affected_areas.py`). Generated-reference docs do not list `memory_finalized_count`/`record_memory_finalized` (grep found no `docs/` references to the guard beyond the two targeted sentences), so no generated-doc regeneration is required; the doc gate in `run_validation_gates.py` still covers the edited sentence.
- Size class: Path B (7 target rows; semantic change to the finalization record across the session, repo, persister, and their tests).

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Step 1: Add `fetch_messages_after` to `scripts/agent/session_message_repo.py` plus real-DB tests in `tests/agent/test_session_message_repo.py` (strict `> marker`, id order, empty suffix, post-compression rows above a pre-compression marker) (REQ-002, REQ-007, AC-5; `scripts/agent/session_message_repo.py`, `tests/agent/test_session_message_repo.py`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Step 2: Convert `scripts/agent/session.py` to the marker record: rename `memory_finalized_count`/`record_memory_finalized` to marker accessors, redefine `_memory_finalized` docstrings as the high-water marker, add the `fetch_messages_after` delegation, and document marker/generation adjacency near `switch_session` (REQ-001, REQ-003, REQ-006; `scripts/agent/session.py`)
   - [ ] Step 3: Rework `scripts/agent/session_persister.py`: replace `_already_finalized` with the marker + suffix gate, feed `on_session_stop` only the converted suffix, record the new marker after success inside the existing containment, and update the `scripts/agent/services/session_transition.py:147` docstring reference (REQ-002, REQ-003, REQ-005; `scripts/agent/session_persister.py`, `scripts/agent/services/session_transition.py`)
   - [ ] Step 4: Convert `tests/agent/test_session_persister.py` mocks/locks to the marker API and add the re-entry suffix test and the compressed-shorter test (plus the failure-path marker-not-recorded assertion) (REQ-003, REQ-007, AC-1, AC-2, AC-3, AC-4; `tests/agent/test_session_persister.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Step 5: Align the guard sentence in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` line 44 with the boundary-marker semantics, then run targeted pytest on the touched test modules and `uv run python tools/run_validation_gates.py`; no deploy.sh change (no new module) (REQ-007, AC-4, AC-6; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/session_message_repo.py` | Unit (real DB fixture) | `uv run pytest tests/agent/test_session_message_repo.py` | New `fetch_messages_after` cases pass, including the post-compression id case. |
| `scripts/agent/session_persister.py` + `scripts/agent/session.py` | Unit (mocked-session persister tests) | `uv run pytest tests/agent/test_session_persister.py` | Re-entry finalizes only the suffix; compressed-shorter history finalizes; marker recorded only on success. |
| `scripts/agent/services/session_transition.py` | Unit (persister mocked) | `uv run pytest tests/agent/services/test_session_transition.py` | Finalization-order and containment locks pass unchanged. |
| Rename regression | Unit (testmon state line) | `uv run pytest tests/agent/test_session_restore.py tests/agent/test_turn_persistence.py` | No missed consumer of the renamed accessors. |
| All changed files | Static gates | `uv run python tools/run_validation_gates.py` | ruff, mypy, and doc gates report no finding. |

## Risks
- **Risk**: Finalization content becomes persisted DB rows, so memory rows that were never persisted (memory-injected ephemeral rows) are no longer fed to `on_session_stop` on first finalize. → **Mitigation**: injected rows are memory-derived and already handled by ingestion dedup; the parity contract makes persisted rows the turn corpus; UNK-02 records the owner confirmation before any corpus change beyond this.
- **Risk**: The accessor rename leaks into a dynamic/mock consumer invisible to the text scan. → **Mitigation**: consumer scan found the only call sites in `session_persister.py`; the testmon state line's five modules run the renamed code path in the regression pass; the AttributeError would surface at import/call time in those tests.
- **Risk**: A new DB read on the shutdown/transition path could stall bounded shutdown. → **Mitigation**: the read runs after the existing deadline check (spent deadline still skips the whole step), is a single indexed query on `(session_id, message_id)` ordering, and its failure is contained by the existing except without recording the marker.
- **Risk**: After any compression, all re-inserted ids exceed the recorded marker, so a compressed snapshot's retained (already-finalized) prefix is re-extracted at finalize. → **Mitigation**: the issue's memory pass verified re-extraction is cost-only (`recurrence` increments, no new rows); the cost is bounded by the dedup-scan work item named in the issue.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `fetch_messages_after` plus its real-DB cases (documents 02, 06) (REQ-002, REQ-007, AC-5) | Completed | — | 20261221-180335 | Documents 02/06 executed; red-first verified; 84 passed. Diff coverage 97% (session.py delegation line uncovered: real-DB fixture constructs the repo directly, recorded in document 06). |
| 2 | Convert `scripts/agent/session.py` to the marker record (document 01) (REQ-001, REQ-003, REQ-006) | Completed | — | 20261221-180335 | Document 01 executed. Unplanned test fallout fixed minimally: test_agent_session.py renamed calls, test_capacity_monitor.py assertion, test_capacity_policy_invariant.py mock fixture needs a concrete tuple for the new gate. |
| 3 | Rework `scripts/agent/session_persister.py` gate/record (document 03) and the `session_transition.py:147` docstring (document 04) (REQ-002, REQ-003, REQ-005) | Completed | — | 20261221-180335 | Documents 03/04 executed; memrev004 completed check and deadline_spent forwarding preserved inside the containment; suffix read placed after deadline/stale checks and before capacity admission. |
| 4 | Convert `tests/agent/test_session_persister.py` locks and add the re-entry, compressed-shorter, failure-path cases (document 05) (REQ-003, REQ-007, AC-1, AC-2, AC-3) | Completed | — | 20261221-180335 | Document 05 executed; memrev004 landed cases converted to the marker API too (plan archived, amend refused); 46 passed. |
| 5 | Align the `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:44` guard sentence (document 07), then run targeted pytest and gates (REQ-007, AC-4, AC-6) | Completed | — | 20261221-180335 | Document 07 line 44 aligned; batch-end full suite 20270 passed / 1 skipped, diff-cover 97%, gates Pass. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-152409_01_scripts_agent_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-152409_02_scripts_agent_session_message_repo.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-152409_03_scripts_agent_session_persister.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-152409_04_scripts_agent_services_session_transition.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-152409_05_tests_agent_test_session_persister.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-152409_06_tests_agent_test_session_message_repo.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-152409_07_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-012934_sessrev004_memory-finalized-length-heuristic.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-105320
- **Evidence revision**: a3f83d5809f3e769857d172fa4dab53b89fec9c9
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_message_repo.py`, `scripts/agent/session_persister.py`, `scripts/agent/services/session_transition.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_session_message_repo.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; Required Changes 1 | `scripts/agent/session.py` | 2 | AC-1, AC-3 | `tests/agent/test_session_persister.py` marker locks | Confirmed by repository evidence |
| REQ-001 | Documentation Impact | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 5 | AC-4 | doc gates in `run_validation_gates.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes 1; Problem (b) | `scripts/agent/session_message_repo.py` | 1 | AC-5 | new `fetch_messages_after` cases | Confirmed by repository evidence |
| REQ-002 | Required Changes 1; Acceptance Criteria 2 | `scripts/agent/session_persister.py` | 3 | AC-2 | compressed-shorter test | Confirmed by repository evidence |
| REQ-003 | Implementation Intent (atomic marker update); Acceptance Criteria 1 | `scripts/agent/session_persister.py` | 3 | AC-1, AC-3 | re-entry + failure-path tests | Confirmed by repository evidence |
| REQ-003 | Constraints 2 (snapshot unchanged) | `scripts/agent/session.py` | 2 | AC-1 | `capture_snapshot` untouched; `TestSessionPersistenceSnapshot` locks | Confirmed by repository evidence |
| REQ-004 | Constraints 1 | N/A: `scripts/agent/memory/` untouched | 3 | AC-4 | ingestion tests stay green by non-touch | Explicit in issue |
| REQ-005 | Constraints 3 | `scripts/agent/session.py` | 2 | AC-4 | map stays in-process (no schema change; schema check N/A) | Explicit in issue |
| REQ-006 | Implementation Intent (generation semantics) | `scripts/agent/session.py` | 2 | AC-4 | docstring review at Step 2 | Confirmed by repository evidence |
| REQ-007 | Testing Expectations; Acceptance Criteria 3 | `tests/agent/test_session_persister.py` | 4 | AC-1, AC-2, AC-3, AC-4 | new cases + converted locks | Confirmed by repository evidence |
| REQ-007 | Testing Expectations | `tests/agent/test_session_message_repo.py` | 1 | AC-5 | new repo cases | Confirmed by repository evidence |
| REQ-001 | `_finalize_old_session` docstring consumer | `scripts/agent/services/session_transition.py` | 3 | AC-4 | `tests/agent/services/test_session_transition.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-152409 -->
