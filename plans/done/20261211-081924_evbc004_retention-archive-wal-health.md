# Retention, verified archives, WAL checkpoints, and replay-health boundaries

## Goal
- Close the one approved-but-unimplemented storage-lifecycle rule (WAL checkpoint before backup for `eventbus.sqlite`), pin the recovery-candidate protection, shutdown checkpoint, and replay-offset immutability behaviors with tests, deduplicate the replay boundary wording, and register the unapproved archive-limit, DLQ-capacity, and oldest-age decisions as pending instead of inventing thresholds.

## Priority
High

## Scope
- **In-Scope**: add the approved checkpoint-before-backup step to `rotate()` in `scripts/eventbus/db_tools.py`; add archive/checkpoint/fault-injection/recovery-protection tests in `tests/eventbus/test_eventbus_db_tools.py`, a shutdown WAL checkpoint test in `tests/eventbus/test_eventbus_shutdown.py`, and a successful-replay offset-immutability test in `tests/eventbus/test_eventbus_replay_floor.py`; deduplicate the duplicated floor-advance explanation in `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` and add the archive-recovery pointer to `docs/24_eventbus/eventbus_11_replay_endpoint.md`; record the pending-decision registration in this Plan.
- **Out-of-Scope**: any archive generation/age/size pruning rule, any minimum-recovery-generation value, any DLQ artifact capacity limit, the oldest-retained-event-age signal, periodic WAL checkpoints around retention cycles, and any change to the already-covered health-versus-readiness test tier. These are unapproved (see Pending decisions below) and MUST NOT be invented.
- **Dependencies**: Depends on `plans/20261211-080147_evbc002_authz-ttl-readiness-policy.md` | phase all | the approved sweep-failure readiness contract (ADR-013 Decision Detail 19) is the TTL state this Plan's boundary verification reads; the `readiness` assertions for sweep failure are owned by that Plan's rows, not this one. Approved sources: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` Decision Details 18-20 and `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` Recovery Policy Matrix (checkpoint-before-backup row, backup-retention row). Blocks the EventBus documentation reconciliation issue (evbc005) for lifecycle wording.

## Background
- The retention engine (`scripts/eventbus/retention.py`, ADR-006 Decision Details 18-20, INV-19/INV-22) is implemented: blocker-only purge, one Event per cycle in one transaction, failure rollback with a `failed` record, dedicated maintenance task. Purge-transaction fault injection already exists (`tests/eventbus/test_eventbus_retention.py:427-452`). No archive or DLQ-file deletion path exists anywhere: `retention.py` and `dlq.py` never delete files, and `db_tools.rotate` never removes existing archives (confirmed by code read this cycle).
- ADR-008 (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`) Recovery Policy Matrix records the approved `eventbus.sqlite` row "WAL mode enforced; checkpoint before backup" (line 100). WAL mode is enforced (`scripts/eventbus/schema.py:22`, `PRAGMA journal_mode=WAL`), but `rotate()` (`scripts/eventbus/db_tools.py:96-118`) calls `src.backup(dst)` with no explicit checkpoint step: the implementation is behind the approved policy. This resolves the Issue's "不明: WAL checkpoint timing": the approved timing is before backup (the `rotate` path); no periodic-checkpoint timing is approved anywhere, so none may be implemented.
- The unapproved decisions the Issue lists are already registered as stated gaps in the current documentation: archive bounded growth by generation/age/size with protection of the latest verified recovery candidate — "No such rule or values exist" (`docs/24_eventbus/eventbus_07_configuration-and-operations.md:199-201`, `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md:203`); DLQ artifact sizes unmeasured and orphans never deleted (`eventbus_05:195`, `eventbus_10:98`); oldest-retained-event age not reported because Events carry no EventBus-generated timestamp (`scripts/eventbus/health_route.py:221-225`, `eventbus_10:98`). These are registrations, not implementable rules: they stay pending.
- Replay/subscribe boundary code matches the canonical table in `docs/24_eventbus/eventbus_11_replay_endpoint.md:73-90`: `/replay` rejects `since_seq < floor` (`scripts/eventbus/replay_route.py:60-61`) and `/subscribe` compares the resolved start position (`scripts/eventbus/subscribe_route.py:112-142`). Boundary coverage is already extensive: `tests/eventbus/test_eventbus_replay_floor.py:141-290` covers floor-zero, below/at/above, resume-position and `Last-Event-ID` below floor, start-at-floor delivery, floor advance, and rejection-without-offset-writes; `Last-Event-ID` precedence and 412 are covered (`tests/eventbus/test_eventbus_subscribe.py:394,446,456,524`, `tests/eventbus/test_eventbus_subscribe_transition.py:327,404`); offset monotonicity is covered (`tests/eventbus/test_eventbus_ack_endpoint.py:301`). The review's boundary-test-gap claim is therefore mostly disproven; the one real gap is that no test asserts a successful `/replay` leaves `consumer_offsets` unchanged (`replay_route.py` writes no offset rows — code-confirmed).
- Health-versus-readiness tiering is already proven: parameterized signal tests for `db_size_high`, `wal_size_high` (critical keeps readiness true), `free_disk_low`, `purge_lag`, retention-blocked warning/critical, `last_retention_result` failed/unknown, warning-only readiness, and the gate predicate (`tests/eventbus/test_eventbus_health.py:540-855`). The review's health-coverage claim is disproven; no health-test change is needed here (the sweep-failure `readiness` assertion belongs to the evbc002 Plan).
- Documentation deduplication status: `eventbus_06:81` already defers floor/410/boundary wording to `eventbus_11`; the one remaining duplicate is the floor-advance sentence repeated at `eventbus_06:77` ("A purge advances `earliest_available_seq` ... never claims that a still-retained Event is gone") and `eventbus_11:71`, where `eventbus_11` declares itself canonical (line 69).
- Operational inspection: the deployed tree has no `/opt/llm/db/archive` directory yet (no archives to protect or migrate); the earlier operational scan this session found no process holding `/opt/llm/db/eventbus.sqlite`. The deployed `db_tools.py` refreshes through the normal deploy hand-off.

## Problem
The approved checkpoint-before-backup rule is unimplemented, and the safety behaviors operators rely on — the last verified recovery candidate is never removed, shutdown leaves the WAL checkpointed, and replay never mutates consumer offsets — are unpinned by tests. Meanwhile several storage limits remain unapproved; implementing arbitrary values for them could delete the only recoverable copy.

## Reason for Change
The storage lifecycle is operationally coupled: archive integrity, WAL handling, and replay-boundary guarantees must be proven as one package without reimplementing working retention logic, and the unapproved limits must be tracked as explicit pending decisions rather than silently invented.

## Implementation Intent
Implement only the approved rule (checkpoint on the source connection before the backup copy in `rotate()`), pin the existing-but-unproven safety behaviors with fault-injection tests, keep every unapproved limit unimplemented and registered with its repository-relative registration path, and align the two replay/persistence pages with the canonical boundary wording.

## Requirements
- `REQ-001`: In `scripts/eventbus/db_tools.py`, `rotate()` executes `PRAGMA wal_checkpoint(TRUNCATE)` on the source connection before `src.backup(dst)`. The result tuple is not treated as an error: a busy or partial checkpoint must not raise, must not disturb an active writer transaction, and must not touch the retention floor. The existing backup + verify + leave-a-failing-archive-in-place behavior is unchanged.
- `REQ-002`: In `tests/eventbus/test_eventbus_db_tools.py`, add: (a) a WAL-consistency test — published events still in the `-wal` sidecar appear in the archive, and the sidecar is truncated after `rotate`; (b) a concurrency test — `rotate` while another connection holds an open transaction succeeds, the writer's transaction still commits afterward, and `get_earliest_available_seq` is unchanged; (c) a fault-injection test — a failing `backup` raises and the destination file stays in place for forensics; (d) a recovery-candidate protection test — repeated `rotate` calls never delete or modify existing archive files (bytes and count of prior archives preserved).
- `REQ-003`: In `tests/eventbus/test_eventbus_shutdown.py`, add a test that after the lifespan shutdown sequence completes on a written database, no unconsumed WAL remains (the `-wal` sidecar is absent or zero-length), proving the checkpoint-on-last-close behavior without changing runtime code.
- `REQ-004`: In `tests/eventbus/test_eventbus_replay_floor.py`, add a test that a successful `/replay` (cursor at or above the floor) leaves every `consumer_offsets` row unchanged (count and values before and after).
- `REQ-005`: Update `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`: replace the duplicated floor-advance sentence at line 77 with a reference to the canonical `eventbus_11` wording (keep the `consumer_offsets`-never-deleted and purge-unit statements), and state in the recovery section that `db_tools rotate` checkpoints the WAL before taking the verified backup copy. Update `docs/24_eventbus/eventbus_11_replay_endpoint.md`: in "Retained History and Expired Positions" add one pointer that expired or lost history is recoverable only through a verified archive (see `eventbus_06`, Recovery Conditions). No other documentation changes; the stated-gap wording on `eventbus_05`, `eventbus_07`, and `eventbus_10` stays as the pending-decision registration.
- `REQ-006`: Record in this Plan (section Pending decisions below) the registered, unapproved decisions with their repository-relative registration paths, and implement none of them: archive generation/age/size limits and minimum recovery generations (`docs/24_eventbus/eventbus_07_configuration-and-operations.md:199-201`, `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md:203`); DLQ artifact capacity policy (`docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md:195`, `docs/24_eventbus/eventbus_10_health_endpoint.md:98`); oldest-retained-event age signal (`docs/24_eventbus/eventbus_10_health_endpoint.md:98`, `scripts/eventbus/health_route.py:221-225`); periodic WAL checkpoints around retention cycles (no approved timing exists).

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/db_tools.py` | Approved checkpoint-before-backup | Add `PRAGMA wal_checkpoint(TRUNCATE)` on the source connection before `src.backup(dst)` in `rotate()` | REQ-001 / AC-1 | `rotate()` at lines 96-118 has no checkpoint call; ADR-008 matrix line 100 approves "checkpoint before backup" (checked in Step 2) | `tests/eventbus/test_eventbus_db_tools.py` | Verified |
| `tests/eventbus/test_eventbus_db_tools.py` | Archive and fault-injection tests | Add WAL-consistency, active-writer, backup-failure, and archive-protection tests | REQ-002 / AC-1, AC-2 | Existing `rotate` tests at lines 148-178 cover naming/verification only (checked in Step 2) | self | Verified |
| `tests/eventbus/test_eventbus_shutdown.py` | Shutdown checkpoint test | Add the no-unconsumed-`-wal`-after-shutdown assertion | REQ-003 / AC-3 | No `wal`/checkpoint assertion exists in the file (`rg` this cycle) | self | Verified |
| `tests/eventbus/test_eventbus_replay_floor.py` | Replay offset-immutability test | Add the successful-replay leaves `consumer_offsets` unchanged test | REQ-004 / AC-4 | Boundary suite at lines 141-290 covers rejection paths only; no success-path offset assertion (checked in Step 2) | self | Verified |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | Lifecycle wording and dedup | Replace the duplicated floor-advance sentence (line 77) with a canonical reference; add the rotate checkpoint statement | REQ-005 / AC-5 | Duplicate sentence at line 77 vs canonical `eventbus_11:71`; recovery section lines 83-98 (checked in Step 2) | `tools/check_docs_consistency.py --domain eventbus` | Verified |
| `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Boundary-versus-recovery pointer | Add the verified-archive recovery pointer to "Retained History and Expired Positions" | REQ-005 / AC-5 | Canonical section at lines 67-97 contains no archive-recovery pointer (checked in Step 2) | `tools/check_docs_consistency.py --domain eventbus` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/retention.py` | The replay-floor and purge semantics the checkpoint and boundary tests must not disturb; Issue-listed but needs no modification | REQ-001, REQ-004 |
| `scripts/eventbus/app.py` | The lifespan shutdown sequence the REQ-003 test observes; Issue-listed but needs no modification | REQ-003 |
| `scripts/eventbus/replay_route.py` | The floor comparison and offset-write absence the REQ-004 test pins; Issue-listed but needs no modification | REQ-004 |
| `scripts/eventbus/subscribe_route.py` | The resolved-start-position floor comparison cited by the canonical wording; Issue-listed but needs no modification | REQ-005 |
| `scripts/eventbus/health_route.py` | The stated age-signal gap (`:221-225`) and the readiness tier the boundary review records; read-only | REQ-006 |
| `scripts/eventbus/schema.py` | `_apply_eventbus_pragmas` proves `journal_mode=WAL` is enforced (`:22`) | REQ-001, REQ-003 |
| `scripts/eventbus/dlq.py` | Proves no DLQ-file deletion path exists (recovery-candidate and capacity registration) | REQ-002, REQ-006 |
| `tests/eventbus/test_eventbus_crash_ack.py` | The existing crash-before-ack boundary coverage; verified sufficient, Issue-listed but needs no modification | REQ-004 |
| `tests/eventbus/test_eventbus_retention.py` | The existing purge fault-injection pattern (`:427-452`) the new tests echo; needs no modification | REQ-002 |
| `tests/eventbus/test_eventbus_health.py` | The health-versus-readiness tier already proven (`:540-855`); needs no modification | REQ-006 |
| `tests/eventbus/eventbus_helpers.py` | Shared publish/subscribe fixtures the new tests reuse | REQ-002, REQ-004 |
| `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` | Canonical DLQ-artifact lifecycle and the registered archive-gap wording (`:195-203`) | REQ-005, REQ-006 |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Registered stated gaps (`:183`, `:195-201`) the new statement must stay consistent with | REQ-005, REQ-006 |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | Registered unreported-signal gaps (`:98`) | REQ-006 |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Approved retention/floor decisions (Details 18-20, INV-19/INV-20/INV-22) | REQ-004, REQ-005 |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Approved checkpoint-before-backup row (`:100`) and backup-retention ownership (`:98-99`) | REQ-001, REQ-006 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `rotate()` checkpoints before backing up: events still in the `-wal` sidecar are present in the verified archive, an active writer transaction survives the checkpoint unchanged, a busy/partial checkpoint does not raise, and the retention floor is untouched.
- `AC-2` (REQ-002): A failed backup raises with the destination file left in place, and repeated rotations never delete or modify existing archives — the last verified recovery candidate always survives.
- `AC-3` (REQ-003): After a clean lifespan shutdown of a written database, the `-wal` sidecar is absent or zero-length.
- `AC-4` (REQ-004): A successful `/replay` leaves `consumer_offsets` byte-for-byte unchanged.
- `AC-5` (REQ-005): The floor-advance wording appears canonically once (in `eventbus_11`), `eventbus_06` references it and states the checkpoint-before-backup behavior, and `eventbus_11` points expired-position recovery at the verified-archive procedure; `tools/check_docs_consistency.py --domain eventbus` exits 0.
- All Requirements have evidence-backed outcomes; no unapproved limit was implemented, and no approved ADR invariant or safety guarantee was changed silently.

## Tests
- `tests/eventbus/test_eventbus_db_tools.py`: (a) publish events without checkpointing, confirm a non-empty `-wal` sidecar, `rotate`, assert the archived database contains those events and the sidecar shrank to zero; (b) open a second connection with `BEGIN` + an insert, `rotate`, assert the writer commits normally afterward and `get_earliest_available_seq` is unchanged; (c) monkeypatch `sqlite3.Connection.backup` to raise, assert `rotate` raises and the destination archive file exists (forensic retention) while the source is intact; (d) run `rotate` twice and assert the first archive's bytes and mtime are unchanged and only new files were added.
- `tests/eventbus/test_eventbus_shutdown.py`: run the existing lifecycle fixture with at least one published event, complete shutdown, then assert `Path(config.db_path + "-wal")` is missing or zero-length and `PRAGMA integrity_check` still reports `ok` on a re-open.
- `tests/eventbus/test_eventbus_replay_floor.py`: seed an acked consumer offset, issue a successful `/replay` with cursor at and above the floor, and assert the `consumer_offsets` rows are identical before and after.
- Suite gates: `uv run pytest tests/eventbus -q`; `uv run mypy scripts/eventbus/db_tools.py`; `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) including `tools/check_docs_consistency.py --domain eventbus`.

## Documentation Impact
The `docs/00_index.md` "Document References by Task" mapping for EventBus persistence/replay work points to the eventbus documentation domain row whose named pages `eventbus_06` and `eventbus_11` are already in the frozen table; REQ-005 edits them. The stated-gap wording on `eventbus_05`, `eventbus_07`, and `eventbus_10` is the pending-decision registration and stays untouched. No exported symbol changes beyond none (`rotate` keeps its signature), so the manifest and generated reference are untouched.

## Pending decisions (registered, not implemented)
Per the Issue's instruction, these approvals are missing and are recorded here with their repository-relative registration paths; no value for any of them may be invented by implementation:
- Archive bounded growth by generation, age, and total size, including the minimum number of verified recovery generations: registered as stated gaps in `docs/24_eventbus/eventbus_07_configuration-and-operations.md:199-201` and `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md:203`; the decision home is ADR-006/ADR-008 with EventBus operations-document ownership (ADR-008 `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:98-99`). Approval needed from: repository owner.
- DLQ artifact capacity policy (limits or cleanup for `{deadletter_dir}` files): registered at `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md:195` and `docs/24_eventbus/eventbus_10_health_endpoint.md:98`; today's approved behavior is "never deleted automatically". Approval needed from: repository owner.
- Oldest-retained-event age signal: listed in ADR-006 Decision Detail 20 but unimplementable without an EventBus-generated event timestamp; registered at `docs/24_eventbus/eventbus_10_health_endpoint.md:98` and `scripts/eventbus/health_route.py:221-225`. Needs a schema decision before any threshold. Approval needed from: repository owner.
- Periodic WAL checkpoints around retention cycles: no approved timing exists in any ADR; only checkpoint-before-backup is approved (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:100`). Out of scope.

## Assumptions
- The Issue's Target Files list is read together with its Testing Expectations, which name `test_eventbus_retention.py`, `test_eventbus_replay_floor.py`, and `test_eventbus_health.py`: verification this cycle proved the retention and health suites already cover their boundaries, so those two files become Reference Files, and the new tests land in `tests/eventbus/test_eventbus_db_tools.py` and `tests/eventbus/test_eventbus_shutdown.py` where the archive and shutdown behavior is owned. `tests/eventbus/test_eventbus_crash_ack.py` is Issue-listed but verified already-covered and needs no modification.
- `PRAGMA wal_checkpoint(TRUNCATE)` is the recommended checkpoint form: it attempts to fold the WAL into the main database and truncate the sidecar (the operator-visible effect), and a busy/partial result is a returned tuple, not an error, so active transactions are never disturbed. `PASSIVE` was considered (weaker sidecar effect) and rejected.
- Shutdown checkpointing relies on SQLite's checkpoint-on-last-close through the existing lifespan close path (`scripts/eventbus/app.py`); REQ-003 tests it rather than adding a runtime checkpoint call, because no approved rule mandates an explicit shutdown checkpoint.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner values for archive generation/age/size limits and minimum recovery generations | Approved decision | Registered as pending (Pending decisions section); blocks future pruning work, not this Plan — this Plan implements no pruning | False |
| UNK-02 | Whether the owner later prefers an explicit shutdown checkpoint call instead of the tested checkpoint-on-last-close behavior | Approved decision beyond the ADR-008 matrix row | Recommended option (test the existing behavior) proceeds; an explicit call would be a later approved amendment | False |
| UNK-03 | Whether the DLQ artifact capacity policy and oldest-age signal will be approved, and with which thresholds | Approved decision | Registered as pending (Pending decisions section); out of this Plan's scope | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/db_tools.py` | Modify | Medium | 2 | High (100% single author) | rsync (operator tool on the deployed tree) |
| `tests/eventbus/test_eventbus_db_tools.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_shutdown.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_replay_floor.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | Modify | Medium | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Modify | Medium | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- **Checkpoint-before-backup (REQ-001)**: in `rotate()` (`scripts/eventbus/db_tools.py:96-118`), after `src = sqlite3.connect(str(path))` and before `src.backup(dst)`, execute `src.execute("PRAGMA wal_checkpoint(TRUNCATE)")`. The pragma returns `(busy, log, checkpointed)` and never raises while the connection is usable; the backup API's consistency guarantee is unchanged, so the archive stays valid even when a concurrent writer keeps the checkpoint partial. No new exported symbol; the CLI path is unchanged.
- **Recovery-candidate protection (REQ-002d)**: no pruning is implemented, so protection is proven by pinning the current no-delete invariant: `rotate` only adds files (`dest_dir.mkdir` + one new `dest`), `reconcile_missing_dlq_files` never deletes (`scripts/eventbus/dlq.py`), and no other EventBus module writes to the archive directory. The test pins rotation-only-grows; future approved pruning must amend that test with the minimum-generations rule.
- **Fault injection (REQ-002b/c)**: monkeypatching `sqlite3.Connection.backup` mirrors the existing retention fault-injection style (`tests/eventbus/test_eventbus_retention.py:427-452`); the active-writer case uses a second connection in manual transaction mode to prove neither the writer nor the floor is disturbed.
- **Shutdown checkpoint (REQ-003)**: SQLite checkpoints and removes the `-wal` sidecar when the last connection closes; the lifespan close path (`scripts/eventbus/app.py:137-142`) closes the shared connection last, so a test asserting the sidecar's absence after shutdown pins the behavior without a runtime change (Assumptions).
- **Replay offset immutability (REQ-004)**: `scripts/eventbus/replay_route.py` performs no `consumer_offsets` write (read-only fetch under `run_with_db_lock`); the new test turns that code fact into a pinned regression.
- **Documentation (REQ-005)**: `eventbus_11` remains the canonical boundary definition (line 69); `eventbus_06:77` loses the duplicated floor-advance clause and references it; `eventbus_06` recovery section states the checkpoint-before-backup behavior of `rotate`; `eventbus_11` gains one recovery pointer (expired position → verified archive procedure in `eventbus_06`). The stated-gap wording on the other pages is the pending-decision registration and is not rewritten.
- **Predictable fallout**: no manifest/reference changes (no exported symbol change). `db_tools.py` grows by roughly 2-4 lines (module-size gate unaffected). radon/vulture/bandit baselines unaffected by a single pragma call. Health, retention, and route behavior are untouched, so the previously recorded eventbus behavior contracts stay valid.
- **Operational inspection**: `/opt/llm/db/archive` does not exist yet on the deployed tree (checked this cycle), so there is no deployed archive to reconcile; the `db_tools.py` change reaches production only through the normal user-approved deploy rsync hand-off (`skills/deploy/SKILL.md`).
- **Validation baseline**: this cycle's recorded baseline (full suite 19106 passed / 1 skipped; diff-cover clean) applies; this Plan adds tests plus the single runtime pragma.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

1. **Phase 1: Checkpoint before backup**
   - [ ] Add the `PRAGMA wal_checkpoint(TRUNCATE)` call to `rotate()` in `scripts/eventbus/db_tools.py` (REQ-001)
2. **Phase 2: Archive, fault-injection, and protection tests**
   - [ ] Add the WAL-consistency, active-writer, backup-failure, and archive-protection tests to `tests/eventbus/test_eventbus_db_tools.py` (REQ-002)
3. **Phase 3: Shutdown checkpoint test**
   - [ ] Add the no-unconsumed-`-wal`-after-shutdown test to `tests/eventbus/test_eventbus_shutdown.py` (REQ-003)
4. **Phase 4: Replay offset immutability test**
   - [ ] Add the successful-replay offset-unchanged test to `tests/eventbus/test_eventbus_replay_floor.py` (REQ-004)
5. **Phase 5: Documentation alignment**
   - [ ] Deduplicate the floor-advance wording and add the rotate checkpoint statement in `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` (REQ-005)
   - [ ] Add the verified-archive recovery pointer in `docs/24_eventbus/eventbus_11_replay_endpoint.md` (REQ-005)
6. **Phase 6: Verification and close-out**
   - [ ] Run `uv run pytest tests/eventbus -q`, `uv run mypy scripts/eventbus/db_tools.py`, `git add -N` new files, and `uv run python tools/run_validation_gates.py` including `tools/check_docs_consistency.py --domain eventbus` (all Requirements)
   - [ ] Deploy hand-off: `scripts/eventbus/db_tools.py` is rsynced by `scripts/deploy.sh`; deploy stays a user decision (`skills/deploy/SKILL.md` approval gate). Record the Pending decisions section in the implementation report (REQ-006)

### Release units
N/A: every phase passes validation alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/eventbus/db_tools.py` | Unit (WAL fixture, concurrent writer, injected backup failure) | `uv run pytest tests/eventbus/test_eventbus_db_tools.py -q` | Checkpoint-before-backup proven; failure leaves the archive in place; existing archives untouched |
| `tests/eventbus/test_eventbus_shutdown.py` | Integration (lifespan + filesystem assertion) | `uv run pytest tests/eventbus/test_eventbus_shutdown.py -q` | `-wal` absent or zero-length after shutdown |
| `tests/eventbus/test_eventbus_replay_floor.py` | Integration (seeded offsets + `/replay`) | `uv run pytest tests/eventbus/test_eventbus_replay_floor.py -q` | `consumer_offsets` unchanged after successful replay |
| whole diff | Suite and coverage gates | `uv run pytest tests/eventbus -q`; `uv run python tools/run_validation_gates.py --full` | All tests pass; diff-cover >= 90 %; gates exit 0 |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`, `docs/24_eventbus/eventbus_11_replay_endpoint.md` | Documentation consistency | `uv run python tools/check_docs_consistency.py --domain eventbus` | Exit 0; single canonical floor wording; checkpoint statement present |

## Risks
- **Risk**: `wal_checkpoint(TRUNCATE)` during a live service could return busy and leave the WAL partially checkpointed → **Mitigation**: a partial checkpoint is a returned tuple, not an error; the backup API guarantees a consistent snapshot regardless, and the REQ-002 active-writer test pins that the rotation succeeds and the writer is unaffected.
- **Risk**: pinning "archives are never removed" could calcify the current unbounded-growth state → **Mitigation**: the test pins candidate protection specifically, and the Pending decisions section records the future bounded-growth rule as an approved-decision prerequisite, so the pruning change is a deliberate, traceable amendment.
- **Risk**: the shutdown `-wal` assertion is filesystem-timing sensitive (e.g. a stale sidecar from a crashed run) → **Mitigation**: the test asserts only after a clean lifespan close within one fixture instance, so the sidecar state belongs solely to that instance.
- **Risk**: unapproved limits get implemented by a later implementer under pressure → **Mitigation**: REQ-006 lists each pending decision with its registration path and approval owner; the Issue's instruction and this Plan's Out-of-Scope forbid invention.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Checkpoint before backup | Completed | — | 20261211-115614 |  |
| 2 | Phase 2: Archive, fault-injection, and protection tests | Completed | — | 20261211-115614 |  |
| 3 | Phase 3: Shutdown checkpoint test | Completed | — | 20261211-115614 |  |
| 4 | Phase 4: Replay offset immutability test | Completed | — | 20261211-115614 |  |
| 5 | Phase 5: Documentation alignment | Completed | — | 20261211-115614 |  |
| 6 | Phase 6: Verification and close-out | Completed | — | 20261211-115614 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-093324_01_scripts_eventbus_db_tools.py.md | 1,6 | Procedure | Completed | — | — |
| implementations/20261211-093324_02_tests_eventbus_test_eventbus_db_tools.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-093324_03_tests_eventbus_test_eventbus_shutdown.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-093324_04_tests_eventbus_test_eventbus_replay_floor.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-093324_05_docs_24_eventbus_eventbus_06_persistence_schema_and_replay.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261211-093324_06_docs_24_eventbus_eventbus_11_replay_endpoint.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261209-110031_evbc004_retention-archive-wal-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-081924
- **Evidence revision**: e0993f03d6b0dd8488dc510afa5ba502f96147c3
- **Related target files**: scripts/eventbus/db_tools.py, tests/eventbus/test_eventbus_db_tools.py, tests/eventbus/test_eventbus_shutdown.py, tests/eventbus/test_eventbus_replay_floor.py, docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md, docs/24_eventbus/eventbus_11_replay_endpoint.md

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (EVB-H04 checkpoint timing); ADR-008 matrix row `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:100` vs `scripts/eventbus/db_tools.py:96-118` gap | `scripts/eventbus/db_tools.py` | 1 | AC-1 | WAL-consistency and active-writer tests in `tests/eventbus/test_eventbus_db_tools.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (EVB-H04 fault injection, recovery candidate); existing `rotate` tests `tests/eventbus/test_eventbus_db_tools.py:148-178` naming-only | `tests/eventbus/test_eventbus_db_tools.py` | 2 | AC-1, AC-2 | New checkpoint/concurrency/failure/protection tests in `tests/eventbus/test_eventbus_db_tools.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (EVB-H04 checkpoint around shutdown); no `-wal` assertion in `tests/eventbus/test_eventbus_shutdown.py` | `tests/eventbus/test_eventbus_shutdown.py` | 3 | AC-3 | New shutdown sidecar test in `tests/eventbus/test_eventbus_shutdown.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (EVB-M03 replay not mutating offsets); gap confirmed against `tests/eventbus/test_eventbus_replay_floor.py:141-290` (review's broader gap claim disproven; only this case added) | `tests/eventbus/test_eventbus_replay_floor.py` | 4 | AC-4 | New offset-immutability test in `tests/eventbus/test_eventbus_replay_floor.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact; duplicate sentence `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md:77` vs canonical `docs/24_eventbus/eventbus_11_replay_endpoint.md:71` | `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | 5 | AC-5 | `tools/check_docs_consistency.py --domain eventbus` | Confirmed by repository evidence |
| REQ-005 | Documentation Impact; missing archive-recovery pointer at `docs/24_eventbus/eventbus_11_replay_endpoint.md:67-97` | `docs/24_eventbus/eventbus_11_replay_endpoint.md` | 5 | AC-5 | `tools/check_docs_consistency.py --domain eventbus` | Explicit in issue |
| REQ-006 | Unresolved Questions and Constraints ("thresholds come from approved decisions only"); stated gaps `docs/24_eventbus/eventbus_07_configuration-and-operations.md:199-201`, `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md:195-203`, `docs/24_eventbus/eventbus_10_health_endpoint.md:98` | `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | 5 | AC-5 | Pending decisions section review in the implementation report | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-093324 -->
