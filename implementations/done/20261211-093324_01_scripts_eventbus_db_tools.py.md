## Goal
Implement the approved checkpoint-before-backup rule in `scripts/eventbus/db_tools.py` (`REQ-001`): `rotate()` executes `PRAGMA wal_checkpoint(TRUNCATE)` on the source connection before `src.backup(dst)`, per the ADR-008 Recovery Policy Matrix row for `eventbus.sqlite` (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:100`, "WAL mode enforced; checkpoint before backup").

## Scope
**Release unit**: N/A: not part of a release unit (the Plan declares every phase validates alone)

Phase 1 of six; the pinning tests land in `tests/eventbus/test_eventbus_db_tools.py` (own document `implementations/20261211-093324_02_tests_eventbus_test_eventbus_db_tools.py.md`) in Plan Phase 2, and the lifecycle wording lands in seq 05/06 in Phase 5. The pragma alone changes no signature, caller, or generated surface, so each phase validates alone.

## Assumptions
- Evidence verified at the Plan's `Evidence revision` `e0993f03d6b0dd8488dc510afa5ba502f96147c3`; `tools/check_evidence_freshness.py check` reported every cited file unchanged (the two `changed` findings are adjudicated: the archived source-issue path is a content-identical rename, and `plans/20261211-080147_evbc002_authz-ttl-readiness-policy.md` changed only by this workflow's own Work Items/status bookkeeping after the dependency was approved), so the cited line anchors are current.
- `rotate()` (`scripts/eventbus/db_tools.py:96-118`) currently connects `src`, calls `src.backup(dst)`, closes both, then `_check_database(dest)`; no checkpoint call exists. WAL mode is enforced at schema application (`scripts/eventbus/schema.py:22`, `PRAGMA journal_mode=WAL`).
- `PRAGMA wal_checkpoint(TRUNCATE)` returns a `(busy, log, checkpointed)` tuple and does not raise while the connection is usable; a busy or partial result must be ignored, not treated as an error (Plan Assumptions). The online-backup API's consistency guarantee is unchanged by the pragma.
- No periodic-checkpoint timing is approved anywhere (Plan Pending decisions): add this one call to the `rotate` path only.

## Design decisions
- Single pragma call on the source connection between `src = sqlite3.connect(str(path))` and `src.backup(dst)` (Plan Design): the fold-then-copy order makes the archive contain data still sitting in the `-wal` sidecar and truncates the sidecar as an operator-visible effect; `TRUNCATE` was chosen over `PASSIVE` (Plan Assumptions — `PASSIVE` was considered and rejected for its weaker sidecar effect).
- Do not read or branch on the returned tuple: the approved contract is "checkpoint attempted before backup"; a busy checkpoint keeps the backup valid, and raising on busy would fail rotation against a live service (Plan Risks mitigation).

## Alternatives considered
- Checkpoint on a separate connection or after the backup: rejected — the approved matrix row times the checkpoint before the backup, and a post-backup checkpoint leaves the archive dependent on sidecar replay.
- Treat a busy/partial checkpoint as a rotation failure: rejected — it would make operator rotations fail under normal concurrent load while the backup guarantee already covers the partial case.
- Add explicit shutdown checkpointing: out of scope (Plan Pending decisions / UNK-02); REQ-003 tests the existing checkpoint-on-last-close behavior instead.

## Implementation
### Target file
`scripts/eventbus/db_tools.py`

### Procedure
1. In `rotate()` (`scripts/eventbus/db_tools.py:96-118`), immediately after `src = sqlite3.connect(str(path))` and before `src.backup(dst)` inside the existing `try`, add `src.execute("PRAGMA wal_checkpoint(TRUNCATE)")` with a one-line comment naming the approved rule (ADR-008 checkpoint-before-backup); discard the returned tuple.
2. Extend the `rotate()` docstring (`db_tools.py:97-101`) by one sentence: the WAL is checkpointed (`TRUNCATE`) on the source before the backup copy is taken; a busy or partial checkpoint does not fail the rotation.

### Method
Two-line additive change (one statement, one docstring sentence) inside the existing try/finally; no signature, import, CLI, or call-graph change.

### Details
- The `finally: dst.close(); src.close()` and post-try `_check_database(dest)` behavior stay byte-identical, including the leave-a-failing-archive-in-place forensic behavior (`REQ-001`).
- The pragma runs on `src` while no other statement is pending on that connection; it never disturbs an active transaction on a different connection (SQLite returns busy in that case), which the seq 02 active-writer test pins.
- Module size grows by roughly 2-4 lines; radon/vulture/bandit baselines and the C4 gates are unaffected by a single pragma call (Plan Design "Predictable fallout").

## Compatibility considerations
- `rotate` keeps its signature and CLI surface (`db_tools.main(["rotate", ...])`): no manifest or generated-reference change (`tools/generate_reference_table.py --check`, `tools/check_compat_shims.py --check-removed-names` pass unchanged).
- Existing `rotate` tests (`tests/eventbus/test_eventbus_db_tools.py:148-178`) must keep passing: naming, default-directory, and missing-source behavior are unchanged.
- The deployed `/opt/llm/scripts/eventbus/db_tools.py` refreshes through the normal deploy hand-off only (Plan Phase 6); deploy stays a user decision. `/opt/llm/db/archive` does not exist yet, so no deployed archive needs reconciliation (Plan Design "Operational inspection").

## Security considerations
- No new attack surface: the pragma is a fixed SQL string, no interpolation; the archive path resolution (`read_db_path`, config-owned) is unchanged.
- Availability posture improves: verified archives stop depending on sidecar replay, and the last verified recovery candidate is never removed (proven by the seq 02 protection test; no pruning is implemented — Plan Pending decisions).

## Rollback considerations
- Single-commit revert removes the pragma and docstring sentence; archives taken in between stay valid (the backup API guarantee never depended on the checkpoint).

## Validation plan
| Command | Expected outcome |
|---|---|
| `uv run pytest tests/eventbus/test_eventbus_db_tools.py -q` | Existing rotate/verify/CLI tests pass unchanged (new pins arrive with seq 02) |
| `uv run pytest tests/eventbus -q` | Green; retention, floor, and health behavior untouched |
| `uv run ruff format --check scripts/eventbus/db_tools.py`, `uv run ruff check`, `uv run mypy scripts/eventbus/db_tools.py` | Exit 0 |
| `uv run bandit -c pyproject.toml -r scripts/eventbus/db_tools.py` | Exit 0 |
| `uv run python tools/run_validation_gates.py` (after `git add -N` for new files) | Applicable gates Pass |

## Completion criteria
- `AC-1` (code half): `rotate()` checkpoints the WAL on the source before `src.backup(dst)`; a busy/partial checkpoint does not raise; the failing-archive-in-place behavior is unchanged (`REQ-001`).

## Out of Scope
- The archive/fault-injection/protection tests (seq 02 document), the shutdown and replay tests (seq 03, seq 04 documents), and the documentation wording (seq 05, seq 06 documents).
- Archive generation/age/size limits, minimum recovery generations, DLQ capacity policy, oldest-age signal, periodic checkpoints, and any pruning (Plan Pending decisions — implement none).
- `scripts/eventbus/retention.py`, `scripts/eventbus/app.py`, `scripts/eventbus/schema.py`, `scripts/eventbus/dlq.py` (read-only Reference Files).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the checkpoint statement and docstring sentence (Procedure 1-2) | Completed | 20261211-113530 | 20261211-113530 | pragma added inside the existing try before src.backup(dst); docstring extended; smoke check: WAL 90672 bytes truncated to 0 with an open writer connection, archive contains all rows |
| 2 | Run the Validation plan batteries | Completed | 20261211-113530 | 20261211-113546 | test_eventbus_db_tools.py 20 passed unchanged; tests/eventbus 733 passed; ruff format/check, mypy, bandit exit 0; run_validation_gates Pass; full suite at plan-batch end |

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
- **Requirement ID**: `REQ-001` (checkpoint before backup in `rotate()`)
- **Source issue**: `issues/20261209-110031_evbc004_retention-archive-wal-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-081924_evbc004_retention-archive-wal-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-093324
- **Related target files**: `scripts/eventbus/db_tools.py`
