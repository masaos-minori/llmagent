## Goal
Pin the storage-lifecycle safety behaviors of `rotate()` in `tests/eventbus/test_eventbus_db_tools.py` (`REQ-002`): WAL data lands in the archive and the sidecar is truncated (checkpoint-before-backup), rotation succeeds against an active writer without disturbing it or the retention floor, a failing backup raises with the destination left in place, and repeated rotations never delete or modify existing archives (recovery-candidate protection).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Plan Phase 2: run after `implementations/20261211-093324_01_scripts_eventbus_db_tools.py.md` lands — the WAL-truncation assertion depends on the new pragma, so landing this file first fails. This file is the Plan's frozen companion test row (row 2) carrying its own procedure document.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported this document's cited files unchanged (both `changed` findings adjudicated: archived-issue rename content-identical; the evbc002 Plan file changed only by this workflow's Work Items/status bookkeeping).
- File-local fixtures: the `db_path` fixture (`tests/eventbus/test_eventbus_db_tools.py:17-25`) points `EVENTBUS_CONFIG_PATH` at a minimal TOML owning a tmp `db_path`, which is what `rotate()`'s `read_db_path()` resolves; existing rotate tests at `:148-178` cover naming, default directory, and missing source only.
- Seeding uses the canonical `retention_state` single-row table (`scripts/eventbus/schema.sql:79-85`) with the upsert pattern already proven in `tests/eventbus/test_eventbus_replay_floor.py:78-84`; no ad-hoc table may be created inside the eventbus database because `_check_database` fingerprint-validates the canonical shape.
- Determinism levers: `PRAGMA wal_autocheckpoint = 0` on the seeding connection keeps committed frames in the `-wal` sidecar until `rotate` checkpoints (the default 1000-page autocheckpoint would otherwise truncate a small transaction at commit); `datetime.now(UTC)` in `db_tools.rotate` (`scripts/eventbus/db_tools.py:108`) has second resolution, so the two-rotation test monkeypatches `eventbus.db_tools.datetime` (or patches the stamp source) to guarantee distinct archive names.
- Backup-failure injection cannot monkeypatch `sqlite3.Connection.backup` directly (C-implemented type); the test patches the `connect` lookup used inside `db_tools` to return a `sqlite3.Connection` subclass instance whose `backup` raises, capturing the original `connect` before patching so `_check_database` and the destination connection still work.
- Verification corrections (2026-12-11 cycle, implementation-time findings applied to the landing tests): (a) `get_earliest_available_seq` reads `row["earliest_available_seq"]`, so the test reader connection must set `row_factory = sqlite3.Row` (the production path gets it through `open_db`; a raw `sqlite3.connect` reader raises `TypeError: tuple indices must be integers`). (b) Procedure-4's directory assertion must scope to `arch_dir.glob("*.sqlite")`, not `iterdir()`: `_check_database` (`scripts/eventbus/db_tools.py:71-85`) opens the archived, WAL-marked copy with `mode=ro`, and a read-only connection cannot checkpoint or clean `-wal`/`-shm` sidecars on close, so sidecar files legitimately remain in the archive directory. (c) `datetime.now(UTC)` in `rotate` moved to `scripts/eventbus/db_tools.py:110` (was `:108` at the Plan's Evidence revision) after the seq 01 docstring extension; the monkeypatch target `eventbus.db_tools.datetime` is unchanged. (d) Busy-tolerance pre-check confirmed by smoke: rotation against an uncommitted writer transaction (`BEGIN` + upsert into `retention_state`) succeeds, the writer's `COMMIT` survives afterward, and the committed floor is unchanged across the rotation.

## Design decisions
- Four focused tests (Plan Tests a-d), one behavior each, added to the file's existing `TestVerifyAndRotate` class (`tests/eventbus/test_eventbus_db_tools.py:124-166`): (a) proves the approved checkpoint-before-backup effect end-to-end (sidecar rows land in the archive, sidecar truncates); (b) proves busy/partial tolerance with a live writer transaction (the Plan Risks mitigation); (c) proves forensic retention of a failed archive; (d) pins the no-pruning invariant the Pending decisions section will later amend deliberately.
- The floor is asserted via `eventbus.retention.get_earliest_available_seq` (read-only import) in test (b), tying rotation to the retention contract the checkpoint must not disturb (`REQ-001` "must not touch the retention floor").

## Alternatives considered
- Assert only that the pragma string appears (unit-level spy): rejected — the Plan freezes observable outcomes (archive content, sidecar size, writer survival), which a spy does not prove.
- A shared "rotate everything" mega-test: rejected — the four behaviors rollback and fail independently; one test per behavior keeps CI signals attributable.

## Implementation
### Target file
`tests/eventbus/test_eventbus_db_tools.py`

### Procedure
1. (a) WAL consistency: with the `db_path` fixture, `db_tools.ensure()`; open a connection, set `PRAGMA wal_autocheckpoint = 0`, upsert a `retention_state` row (the `:78-84` pattern) and commit; assert `Path(str(db_path) + "-wal")` exists with size > 0; call `db_tools.rotate(tmp_path / "arch")`; assert the archive contains the seeded row (query the archive connection) and the sidecar is absent or zero-length; close the seeding connection.
2. (b) Active writer: `db_tools.ensure()`; open a second connection with `isolation_level=None`, `BEGIN` and an insert into `retention_state` (transaction left open); call `db_tools.rotate` and assert it returns an archive path; assert the writer's transaction still commits afterward and `get_earliest_available_seq` (from `eventbus.retention`, read-only) is unchanged before/after.
3. (c) Backup failure: `db_tools.ensure()`; define a module-local `sqlite3.Connection` subclass whose `backup` raises `RuntimeError`; monkeypatch the `connect` attribute used by `db_tools` to construct source/destination connections through that subclass (capture the original `connect` first); assert `db_tools.rotate(tmp_path / "arch")` raises, the destination archive file exists in the archive directory (forensic retention), and the source database still passes `db_tools.verify`.
4. (d) Recovery-candidate protection: `db_tools.ensure()`; monkeypatch `eventbus.db_tools.datetime` so successive `now(UTC)` calls yield distinct second-resolution stamps; `rotate` once, record the archive's bytes, size, and mtime; `rotate` again; assert the first archive is byte-identical with unchanged mtime, the archive directory contains both files, and no existing file was modified or removed.

### Method
Additive tests inside the existing test-class layout; each test uses the file's `db_path` fixture and its own `tmp_path` archive directory; monkeypatching via the `monkeypatch` fixture only (auto-undone); no sleeps, no wall-clock dependence beyond the patched stamp source.

### Details
- Test (a) closes the seeding connection only after `rotate`, so the sidecar state under test belongs to the open-connection phase; SQLite checkpoints on last close would otherwise erase the sidecar before the assertion.
- Test (b) expects the checkpoint to return busy or partial: `rotate` must still succeed; do not assert the sidecar truncated in this test — that is test (a)'s job.
- Test (c): the destination file exists because `rotate` opens it before `backup`; the raise happens through the patched `backup` and `_check_database` behavior on the partial file stays as implemented (assert only that the file remains and the source verifies).
- No archive-pruning assertion beyond "never removes or modifies": the future bounded-growth rule (Plan Pending decisions) will amend test (d) with its minimum-generations requirement.

## Compatibility considerations
- Existing tests in this file (naming, default directory, missing source, CLI at `:148-199`) stay unchanged and green (AC-1 includes them via the suite run).
- Test-only change: no exported symbols; manifests and generated reference unaffected.
- `tests/eventbus/test_eventbus_retention.py:427-452` (the fault-injection style being echoed) is a Reference File: do not modify or import private fixtures from it.

## Security considerations
- Pins availability-critical invariants: the last verified recovery candidate always survives rotation, a failed rotation preserves forensic evidence, and rotation never disturbs a live writer or the replay floor.
- No secrets are involved; the seeded `retention_state` rows carry no credential material.

## Rollback considerations
- Revert the commit removes the four tests; if the seq 01 pragma reverted while these remain, test (a)'s truncation assertion fails — revert in reverse plan order.

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run pytest tests/eventbus/test_eventbus_db_tools.py -q` | Four new tests pass deterministically; existing rotate/CLI tests unchanged |
| `uv run pytest tests/eventbus -q` | Green across the EventBus suite |
| `uv run ruff format --check tests/eventbus/test_eventbus_db_tools.py` and `uv run ruff check` (same file) | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-1`: sidecar events appear in the archive and the sidecar truncates; an active writer survives rotation and the floor is unchanged.
- `AC-2`: a failing backup raises with the destination archive file left in place; repeated rotations preserve prior archive bytes, mtime, and count.

## Out of Scope
- The `rotate()` pragma itself (seq 01 document).
- The shutdown sidecar test (seq 03 document) and the replay offset test (seq 04 document).
- Archive pruning, capacity limits, and periodic checkpoints (Plan Pending decisions).
- `scripts/eventbus/retention.py`, `scripts/eventbus/schema.py`, `scripts/eventbus/schema.sql`, `scripts/eventbus/dlq.py`, `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/eventbus_helpers.py` (read-only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the four tests (Procedure 1-4) | Completed | 20261211-114129 | 20261211-114129 | After seq 01 lands four tests added to TestVerifyAndRotate; module-local _BackupFails subclass + SimpleNamespace stamp fake; verification corrections applied (reader needs sqlite3.Row; archive-dir assertion scoped to *.sqlite because read-only _check_database leaves WAL sidecars; busy-tolerance smoke-confirmed) |
| 2 | Run the Validation plan batteries | Completed | 20261211-114129 | 20261211-114129 | test_eventbus_db_tools.py 24 passed (20 existing unchanged); tests/eventbus -n logical 737 passed; ruff format/check + mypy exit 0; run_validation_gates Pass; full suite at plan-batch end |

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
- **Requirement ID**: `REQ-002` (archive, checkpoint, fault-injection, and recovery-protection tests)
- **Source issue**: `issues/20261209-110031_evbc004_retention-archive-wal-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081924_evbc004_retention-archive-wal-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093324
- **Related target files**: `tests/eventbus/test_eventbus_db_tools.py`
