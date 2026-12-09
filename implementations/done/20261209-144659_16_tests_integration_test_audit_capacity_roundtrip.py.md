## Goal
Move the real-socket capacity round trip to the megabyte configuration keys, the new levels, and the `free_disk_mb` reading, so the end-to-end path (Writer, socket, client, health) is validated with the aligned vocabulary (`REQ-002`, `REQ-004`, `REQ-006`; AC-2, AC-4, AC-6).

## Scope
**Release unit**: capacity-vocabulary

- **In scope**: `tests/integration/test_audit_capacity_roundtrip.py`.
- **Not in scope**: the shipped TOML and the production paths (the test uses a temporary directory and its own configuration).

## Assumptions
- Release unit `capacity-vocabulary` (rows 1 to 16): this test is the end of the unit and runs the real Writer subprocess, so it passes only after rows 1 to 15 land.
- A test host's free space is far above 2 MB, so the free-disk pair stays uncrossed and the store-size measure is the only contributor, as in the current test.
- The test keeps the `integration` marker, so it stays out of the default suite and runs by path.

## Design decisions
- Name the free-disk pair in MB (`FREE_DISK_WARNING_MB` (new) = 2 and `FREE_DISK_CRITICAL_MB` (new) = 1, warning above critical) and write them as the MB keys into the generated Writer configuration.

## Alternatives considered
N/A: constants and assertions follow the renamed keys and levels.

## Implementation
### Target file
`tests/integration/test_audit_capacity_roundtrip.py`

### Procedure
1. Replace the constants `FREE_DISK_WARNING_PERCENT` and `FREE_DISK_CRITICAL_PERCENT` with `FREE_DISK_WARNING_MB` (new) = 2 and `FREE_DISK_CRITICAL_MB` (new) = 1, keeping the comment that the pairs cannot be crossed by a test store.
2. In the generated configuration text, write `free_disk_warning_mb` and `free_disk_critical_mb` from those constants.
3. Import `CapacityLevel` from `shared.capacity_metrics`; keep the `capacity` import for `capacity.BYTES_PER_MB`.
4. Replace every `capacity.STATE_CRITICAL` (the `_state` wait helper, the reply assertions, the client assertions, and the health-body assertion) with `CapacityLevel.CRITICAL`.
5. In the status test, use `free_disk_mb` in the expected key set and assert `readings["free_disk_mb"] > FREE_DISK_WARNING_MB`.

### Method
Edit the constants, the configuration writer, the helper, and the assertions in place; keep the subprocess handling and the other tests.

### Details
The `_state` helper polls the `status` reply until the sampler reports the state the thresholds describe; with the tracker the first sample at `critical` publishes `critical` directly, so the wait needs no change beyond the comparison.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: the test writes only under a temporary directory.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/integration/test_audit_capacity_roundtrip.py -v` after rows 1 to 15 land.
- `uv run ruff format tests/integration/test_audit_capacity_roundtrip.py && uv run ruff check tests/integration/test_audit_capacity_roundtrip.py`.

## Completion criteria
- The round trip writes the MB keys, observes `critical` over a real socket, refuses an intent and accepts a completion, and reports `free_disk_mb` in the readings.
- No free-disk percentage name and no audit state constant remains in the file.

## Out of Scope
- The shipped TOML, the deployment, and any production path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `tests/integration/test_audit_capacity_roundtrip.py` per Implementation > Procedure | Completed | 20261209-153015 | 20261209-153015 |  |
| 2 | Run the validation commands after rows 1 to 15 have landed | Completed | 20261209-153015 | 20261209-153015 | release unit capacity-vocabulary: rows 1 to 16 end-of-unit run 2026-12-09: 18630 passed, 22 failed; all 22 are tests/audit_store/test_maintenance_cli.py reading the stale deployed /opt/llm/config/audit_writer.toml (old percentage keys, rejected by the new loader); with AUDIT_WRITER_CONFIG_PATH pointing at no file the 544 audit tests pass; diff-cover 100%; mypy, lint-imports, ruff clean; bandit shows only the 4 pre-existing findings in scripts/db/episodic_retention.py; detect_stale_references flags removed names until archival |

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
- **Requirement ID**: `REQ-002` (MB keys in the generated configuration), `REQ-004` (levels and readings over a real socket), `REQ-006` (tests)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `tests/integration/test_audit_capacity_roundtrip.py`
