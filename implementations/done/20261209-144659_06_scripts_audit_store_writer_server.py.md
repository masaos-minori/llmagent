## Goal
Build the Writer's thresholds from the megabyte keys, publish its capacity state through a shared `RevalidationTracker`, and compare the intent gate and the status reply against `CapacityLevel` (`REQ-003`, `REQ-004`; AC-3, AC-4).

## Scope
**Release unit**: capacity-vocabulary

- **In scope**: `scripts/audit_store/writer_server.py` and its companion test `tests/audit_store/test_writer_server.py`.
- **Not in scope**: the capacity module (row 1), the configuration (rows 3 and 4), and the clients (rows 7 and 13).

## Assumptions
- Release unit `capacity-vocabulary` (rows 1 to 16): this module depends on the renamed threshold fields (row 1) and configuration fields (row 3).
- The sampling method runs one call at a time (once in `start` before the sampler task exists, then in the sampler loop through `asyncio.to_thread`), so the tracker, which is not thread-safe, is never entered concurrently.
- The tracker's first record sets the level directly, so a Writer whose first sample is `critical` stays `critical` until two consecutive normal samples.
- The integrity input is true while the Writer serves: a chain that fails the startup verification refuses to start, and the sampling thread holds no store connection; feeding a later verification result into the single `record` call is a follow-up outside this Plan (UNK-03).
- The status reply publishes the level as its string value, so the reply encoding does not depend on how the encoder treats an enum.

## Design decisions
- One tracker per server instance, keyed by a module constant `_CAPACITY_STORE` (new), records `decision.state` each sample and returns the level the Writer reports; recovery from `critical` follows the shared two-sample rule.
- `status_snapshot` publishes `None` before any sample and the level's string value after; the intent gate compares with `CapacityLevel.CRITICAL`, so the refusal rule, the typed capacity code, and the completion-record rule are unchanged.

## Alternatives considered
- Feed the integrity input from `integrity.verify_recent`: rejected for this Plan, because the sampler has no store connection and the check would need a new worker request.
- Publish the enum member itself: rejected, because the string value keeps the reply independent of the encoder's enum handling.

## Implementation
### Target file
`scripts/audit_store/writer_server.py`

### Procedure
1. Import `CapacityLevel` and `RevalidationTracker` from `shared.capacity_metrics`.
2. In `thresholds_from_config`, pass `free_disk_warning_mb=float(config.free_disk_warning_mb)` and `free_disk_critical_mb=float(config.free_disk_critical_mb)` to `capacity.Thresholds` in place of the two percentage arguments.
3. Add the module constant `_CAPACITY_STORE` (new), the key the tracker records under.
4. In `AuditWriterServer.__init__`, type `self._state` as `CapacityLevel | None` and add `self._tracker = RevalidationTracker()`.
5. In `AuditWriterServer._sample`, keep the reading and the classification, then set `self._state` to the level returned by `self._tracker.record(_CAPACITY_STORE, decision.state, integrity_ok=True)` where `decision` is the result of `capacity.classify`.
6. In `AuditWriterServer.status_snapshot`, publish `capacity_state` as `None` when `self._state` is None, else `self._state.value`.
7. In the intent gate of `AuditWriterServer._append`, compare `self._state` with `CapacityLevel.CRITICAL` instead of `capacity.STATE_CRITICAL`.

### Method
- Edit the named places only; do not change the queue, the error replies, the maintenance routing, or the frame limits.
- Keep the `capacity` import (the module still uses `capacity.Thresholds`, `capacity.Window`, `capacity.sample`, and `capacity.classify`).

### Details
After the change the published state follows this path: sample, classify to a `CapacityLevel`, record in the tracker, publish the returned level. A first `critical` sample publishes `critical`; the next two consecutive `ok` samples publish `ok`; a non-normal sample in between resets the count (the tracker's rule).

The `status` reply's `readings` object is `dataclasses.asdict` of the reading, so its key set follows the `Reading` field rename of row 1 (`free_disk_mb` replaces `free_disk_percent`) with no code change here.

### Companion test files
- `tests/audit_store/test_writer_server.py`
  - Procedure: Import `CapacityLevel` from `shared.capacity_metrics`; give `CRITICAL_THRESHOLDS` and `HEALTHY_THRESHOLDS` the fields `free_disk_warning_mb` and `free_disk_critical_mb` (keep the tiny values for the critical set and 1.0 and 0.5 for the healthy set, now in MB); replace `capacity.STATE_HEALTHY` and `capacity.STATE_CRITICAL` with `CapacityLevel.OK` and `CapacityLevel.CRITICAL`; in the status test assert `readings["free_disk_mb"] > 0.0` and use `free_disk_mb` in the expected key set; add a test that, after a server starts `critical`, switching `instance._thresholds` to `HEALTHY_THRESHOLDS` and sampling once leaves the state `critical` and sampling a second time publishes `ok`, and a test that a non-normal sample between two normal ones resets the count (switch to `CRITICAL_THRESHOLDS` and back).
  - Validation: `uv run pytest tests/audit_store/test_writer_server.py -v` after the release unit has landed.

## Compatibility considerations
- The `status` reply's `capacity_state` values change to `ok`, `warning`, `critical` and its readings key changes from `free_disk_percent` to `free_disk_mb`; the `--status` probe prints the reply unchanged and the Writer is not running, so no running consumer exists.
- Recovery from `critical` takes two samples instead of one (about 20 seconds at the default interval), as the owner approved on 2026-12-09.

## Security considerations
N/A: the reply still carries sizes, counts, and the level only; no path or identity is added.

## Rollback considerations
Revert the commit of the release unit; the tracker holds no persisted state.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_server.py -v` after the unit's last row lands.
- `uv run ruff format scripts/audit_store/writer_server.py && uv run ruff check scripts/audit_store/writer_server.py && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`.
- `PYTHONPATH=scripts uv run lint-imports`.
- `rg -n 'capacity\.STATE_|free_disk_percent' scripts/audit_store/writer_server.py` finds nothing.

## Completion criteria
- The server publishes `ok`, `warning`, `critical`, or no value, and leaves `critical` only after two consecutive normal samples.
- An intent record is still refused at `critical` with the typed capacity code, a completion record is still appended, and a full queue still answers its own code.
- The thresholds are built from the megabyte keys and the status readings carry `free_disk_mb`.
- `tests/audit_store/test_writer_server.py` pins the new levels, the readings key set, the two-sample recovery, and the reset.

## Out of Scope
- Feeding a maintenance verification result into the integrity input (UNK-03 of the Plan).
- The queue, error replies, maintenance routing, and frame limits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-153015 | 20261209-153015 |  |
| 2 | Update `tests/audit_store/test_writer_server.py` per the companion procedure | Completed | 20261209-153015 | 20261209-153015 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) after the release unit has landed | Completed | 20261209-153015 | 20261209-153015 | release unit capacity-vocabulary: rows 1 to 16 end-of-unit run 2026-12-09: 18630 passed, 22 failed; all 22 are tests/audit_store/test_maintenance_cli.py reading the stale deployed /opt/llm/config/audit_writer.toml (old percentage keys, rejected by the new loader); with AUDIT_WRITER_CONFIG_PATH pointing at no file the 544 audit tests pass; diff-cover 100%; mypy, lint-imports, ruff clean; bandit shows only the 4 pre-existing findings in scripts/db/episodic_retention.py; detect_stale_references flags removed names until archival |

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
- **Requirement ID**: `REQ-003` (tracker, published level), `REQ-004` (status reply and intent gate)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`
