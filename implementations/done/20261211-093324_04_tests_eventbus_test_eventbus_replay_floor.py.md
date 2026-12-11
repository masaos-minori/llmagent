## Goal
Pin replay-offset immutability in `tests/eventbus/test_eventbus_replay_floor.py` (`REQ-004`): a successful `/replay` (cursor at or above the floor) leaves every `consumer_offsets` row unchanged — count and values identical before and after — turning the code fact that `replay_route.py` writes no offset rows into a pinned regression.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Plan Phase 4, independent of seq 01-03 (it tests route behavior, not storage lifecycle). It lands with the Plan's own phase numbering after the test additions of Phases 2-3.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this document's cited files unchanged (both `changed` findings adjudicated in the seq 01 document).
- The file already seeds and reads offsets: the `consumer_offsets` upsert helper at `tests/eventbus/test_eventbus_replay_floor.py:88-95` (`INSERT INTO consumer_offsets (consumer_id, offset) VALUES (?, ?) ON CONFLICT ...`), the read helper at `:101`, the floor-seed helper at `:78-84`, and the JSON `/replay` helper at `:108`; the boundary suite at `:141-290` covers rejection-without-offset-writes (`test_rejection_writes_no_consumer_offsets` at `:182`) but no success-path offset assertion (Plan row 4).
- `scripts/eventbus/replay_route.py` performs no `consumer_offsets` write (read-only fetch under `run_with_db_lock`, Plan Design); this test pins that, it does not change the route.
- The Plan's broader "replay boundary test gap" claim was disproven this cycle (Background: floor-zero, below/at/above, resume, `Last-Event-ID`, monotonicity already covered elsewhere); only this one case is added.
- Verification correction (2026-12-11 cycle): `/replay`'s `since_seq` is an **exclusive** cursor — the route returns events with `seq > since_seq` (`scripts/eventbus/replay_route.py:23-26`, `fetch_events_since`) — so with 4 published events and floor 3, the at-floor call (`since_seq = 3`) carries items `[4]` and the above-floor call (`since_seq = 4`) carries `[]`. The landing test pins those contents; the floor-comparison itself (`since_seq < floor` is 410, `replay_route.py:61`) is inclusive and unaffected.

## Design decisions
- One success-path test in the existing `/replay` boundary class (Plan row 4 placement): the class fixtures, seeded floor, and helpers already exist, so the new test adds only the before/after snapshot assertions.
- Snapshot the whole table (`SELECT consumer_id, offset FROM consumer_offsets ORDER BY consumer_id`), not just the requesting consumer: "every row unchanged" is the contract, and a second consumer row in the snapshot proves no collateral write.

## Alternatives considered
- Assert only the requesting consumer's offset: rejected — the AC says every `consumer_offsets` row is unchanged; a collateral write to another consumer must fail the test.
- Extend the existing rejection test (`:182`) with a success branch: rejected — rejection and success are separate contracts already kept in separate tests in this class.

## Implementation
### Target file
`tests/eventbus/test_eventbus_replay_floor.py`

### Procedure
1. In the `/replay` boundary class (`:160` region), add a test: seed events via the file's publish helper, seed a floor the cursor will satisfy, and seed `consumer_offsets` rows for `consumer-A` (the `:88-95` helper) and one additional consumer id so the snapshot is multi-row.
2. Snapshot `SELECT consumer_id, offset FROM consumer_offsets ORDER BY consumer_id` (the `:101` read pattern widened to all rows); issue a successful `/replay` through the `:108` helper twice: once with the cursor exactly at the floor and once above it (both 200).
3. Re-snapshot and assert the row list is identical to the first snapshot (same count, same `consumer_id`/`offset` pairs) after each call.

### Method
Additive test using only existing helpers and fixtures; deterministic (seeded floors, no timing); no changes to existing tests or helpers.

### Details
- The floor must be below both cursors so the requests take the success path (the class already seeds floors by writing `retention_state` directly at `:78-84`; no floor value is stubbed).
- Do not ack during this test: ack-driven offset writes belong to `tests/eventbus/test_eventbus_ack_endpoint.py` (Reference, read-only); the point here is that `/replay` alone mutates nothing.
- The docstring should cite ADR-006 Replay Contract / INV-20 (the decision that refusals never advance offsets) so the success-side pin is traceable to the same invariant.

## Compatibility considerations
- Existing boundary tests at `:141-290` stay unchanged (the Plan verified them sufficient); no duplication of `test_rejection_writes_no_consumer_offsets`.
- Test-only change: no exported symbols; manifests and generated reference unaffected.
- `scripts/eventbus/replay_route.py`, `scripts/eventbus/subscribe_route.py`, `tests/eventbus/test_eventbus_crash_ack.py`, `tests/eventbus/test_eventbus_ack_endpoint.py` stay byte-identical (read-only).

## Security considerations
- Pins availability/integrity of consumer state: a read endpoint cannot silently advance consumer positions, so an operator replaying history never corrupts delivery progress.

## Rollback considerations
- Revert the commit removes the test only; no other Plan artifact depends on it.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run pytest tests/eventbus/test_eventbus_replay_floor.py -q` | New success-path snapshot test passes; existing boundary tests unchanged |
| `uv run pytest tests/eventbus -q` | Green |
| `uv run ruff format --check tests/eventbus/test_eventbus_replay_floor.py` and `uv run ruff check` (same file) | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-4`: a successful `/replay` at and above the floor leaves `consumer_offsets` unchanged in count and values.

## Out of Scope
- The `rotate()` checkpoint change and its tests (seq 01, seq 02 documents) and the shutdown test (seq 03 document).
- Any change to `scripts/eventbus/replay_route.py` or `scripts/eventbus/subscribe_route.py` (read-only, code-confirmed correct).
- Ack/offset-write coverage owned by `tests/eventbus/test_eventbus_ack_endpoint.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the success-path offset-immutability test (Procedure 1-3) | Completed | 20261211-114827 | 20261211-114827 | test_successful_replay_leaves_all_consumer_offsets_unchanged added to TestReplayFloor; two-consumer snapshot (consumer-A 5, consumer-B 2) before/after at-floor and above-floor /replay calls; correction applied: since_seq is an exclusive cursor (items [4] then []) |
| 2 | Run the Validation plan batteries | Completed | 20261211-114827 | 20261211-114827 | test_eventbus_replay_floor.py 12 passed (11 existing unchanged); tests/eventbus -n logical 739 passed; ruff format/check + mypy exit 0; run_validation_gates Pass |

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
- **Requirement ID**: `REQ-004` (successful replay never mutates consumer offsets)
- **Source issue**: `issues/20261209-110031_evbc004_retention-archive-wal-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081924_evbc004_retention-archive-wal-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093324
- **Related target files**: `tests/eventbus/test_eventbus_replay_floor.py`
