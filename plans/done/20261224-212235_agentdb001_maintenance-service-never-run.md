## Goal
- Add the one test home `DbMaintenanceService` lacks: a module that constructs the real service against a
  real `session.sqlite` under `tmp_path` and pins the measured outcome of each of its seven public methods.
- Raise the module's statement coverage from the measured 51% to 98% without touching `scripts/`, and record
  the two statements that stay unexercised with the reason.

## Priority
Medium

## Scope
- **In-Scope**: one new module `tests/agent/services/test_db_maintenance_service.py` (36 defs) with its
  fixture recipe (`SessionFile`, `session`, `filled_session`, `_stopped`), its pins for `stats()`, `health()`,
  `checkpoint()`, `vacuum()`, `purge()`, `run_retention()`, and `recover_session()`, its two cases that patch a
  collaborator the real file cannot produce (`checkpoint_wal` for the checkpoint interrupt, `_pragma_text` for
  a failing re-check answer), and the recorded residual coverage gap `scripts/agent/services/db_maintenance_service.py:261-262`.
- **Out-of-Scope**: any change to `scripts/`, including `scripts/agent/services/db_maintenance_service.py` and
  `scripts/db/recovery.py`; the 489 command-layer mock pins and their 28 + 3 patch sites;
  `tests/agent/commands/test_agent_cmd_session.py::TestCmdSessionRecover::test_recover_with_backup_path` and its
  `except Exception` swallow at `tests/agent/commands/test_agent_cmd_session.py:1600-1604`, which the frozen
  `taudit002` Plan owns; `RagMaintenanceService`; `rules/toolchain.md` and `pyproject.toml`, owned by the frozen
  `taudit001` and `taudit003` Plans; `docs/*.md` files (see Documentation Impact).
- **Dependencies**: None blocking. `taudit002` REQ-007 is not implemented at this HEAD — the recover command pin
  still ends in the swallow — and this Plan neither depends on it nor touches it. Phase 1 re-verifies every
  citation and count at the then-current HEAD.

## Background
Counts and behavior measured at HEAD 9cdb3814b974931fcf3b8b6979fca3fe1f89d883 (2026-12-24). The cited
production and test files are unchanged since the Issue's audit, and the Issue's coverage claim was re-run here:
`uv run pytest tests/agent/commands --cov=agent.services.db_maintenance_service --cov-report=term-missing -p no:randomly -q`
reports `489 passed` and `94` statements with `46` missed (`51%`, missing `65-67, 85-98, 113-122, 188-207,
223-235, 247-248, 253-254, 259-262, 280`).

The module this Plan freezes was written during the Issue's adversarial verification, as the instrument that
produced every number below, and it landed with the corrected Issue in commit
`1c2d9733242be0516270b5ea26c79e00647fc5e6`, whose message names the service `AC-12` requires. A three-line
docstring follow-up in commit `a1dc4407aab118dde3ac796a5c8e46b2e8fe754f` records the layer split the Issue's
Documentation Impact asks for. `## Traceability` records the later commit as the Plan's evidence revision, and
`uv run python tools/check_evidence_freshness.py check` against it reports
`unchanged: 33; changed: 0; uncommitted: 0; unrecorded: 0`. The Implementation steps are the procedure that
produced and validated this module, and the Execution Status table records that each step ran.

- Patch-site counts, re-run at this HEAD: `rg -c 'db_session_ops.DbMaintenanceService'
  tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_blocking_offload.py` → 28 and
  3; `git grep -c -F 'DbMaintenanceService(' 9cdb3814b974931fcf3b8b6979fca3fe1f89d883 -- tests/` reports no match (exit 1); the only construction
  site in the repository is `scripts/agent/commands/db_session_ops.py:43`. The service class is
  `scripts/agent/services/db_maintenance_service.py:42` `class DbMaintenanceService`.
- Coverage with the measured module added: the same command plus
  `tests/agent/services/test_db_maintenance_service.py` reports `525 passed` and `94` statements with `2` missed
  (`98%`, missing `261-262`).
- Area totals at this HEAD, module absent → module present: `uv run pytest tests/agent/commands … -q` 489 → 525,
  `uv run pytest tests/agent/services -q -p no:randomly` 781 → 817, `uv run pytest tests/agent -p no:randomly -q`
  5900 → `5936 passed, 1 warning in 137.20s`, `uv run pytest tests/ --collect-only -q` `20786 tests collected` →
  `20822 tests collected`, and the documented selection `uv run pytest tests/ -m "not integration and not
  production_paths_allowed and not repo_scan" --collect-only -q` `20625/20786` → `20661/20822 tests collected
  (161 deselected)`. The selection ran `20661 passed, 54 warnings in 305.75s` with the module present.
- The measured module ran `36 passed in 34.38s` on its own, `uv run ruff check` and `uv run ruff format --check`
  clean, `uv run mypy` `Success: no issues found in 1 source file`, and `uv run python tools/check_test_taxonomy.py`
  `test taxonomy: no findings`.
- Mutation evidence (`/tmp/opencode/agentdb001_mutate2.py`, 24 mutations of the service file, each followed by a
  `-k` run of the def that claims to pin it, service file restored after every mutation): `24/24 mutations killed`.
- Probe scripts, all under `/tmp/opencode/`: `agentdb001_wal_modes.py` and `agentdb001_wal_probe.py` (checkpoint
  mode counters and interrupt reachability), `agentdb001_recovery_probe.py` and `agentdb001_recover_stop.py`
  (recovery classifications, restore, archive location, stopped runs), `agentdb001_corrupt_shapes.py` (which
  corruption shapes raise and which answer with an error string), `agentdb001_mutate2.py` (the mutation battery).
  A scratch copy of the module was used for the collect-only baseline and is recorded at
  `/tmp/opencode/agentdb001_test_module_ref.py`; `git status --porcelain` lists no scratch file after each probe.

Verification update (plan archival, 20261225): the work was already committed in `1c2d97332`; all seven Execution Status steps read `Completed`. Re-run at HEAD `9d31185f6`: `tests/agent/services/test_db_maintenance_service.py` reports `36 passed`, `check_test_taxonomy` reports no findings, and the coverage command of `AC-9` reports `98%` with missing `261-262`; the combined run now reports `541 passed` instead of the plan-time `525` because other plans added command-layer tests since (not a regression of this change). `rg -c -F 'DbMaintenanceService('` finds the construction in the new module. No further implementation is needed; the Plan is archived. (Explicit in code)

## Problem
Every test that names the service replaces it with a mock, so no pin can see the code that opens the database.

- The 31 references are patch sites (`tests/agent/commands/test_agent_cmd_session.py`, 28, and
  `tests/agent/commands/test_command_blocking_offload.py`, 3), and no test constructs the class
  (`git grep -c -F 'DbMaintenanceService(' 9cdb3814b974931fcf3b8b6979fca3fe1f89d883 -- tests/` → no match). A representative pin sets
  `mock_svc.run_retention.return_value` at `tests/agent/commands/test_agent_cmd_session.py:1494` and another
  asserts `mock_svc.recover_session.assert_called_once_with("/path/to/backup.db")` at
  `tests/agent/commands/test_agent_cmd_session.py:1602`.
- `scripts/agent/services/db_maintenance_service.py:54-61` `stats`, `:63-71` `health`, `:73-104` `checkpoint`,
  `:106-128` `vacuum`, `:130-169` `purge`, `:171-212` `run_retention`, and `:214-242` `recover_session` each open
  `session.sqlite` through `SQLiteHelper`; 46 of the module's 94 statements, which are exactly those bodies, are
  uncovered.
- `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:55-60` states the ownership this service
  carries — `session.sqlite` stats, health, checkpoint, vacuum, purge, session recovery, and Episodic retention —
  and `docs/23_agent/agent_09_02_data-layer-access-patterns.md:29` names `DbMaintenanceService.stats()` as the
  statistics path. None of those written statements is pinned.

## Reason for Change
Maintenance operations change database state directly and run behind operator commands. A `purge()`, `vacuum()`,
`run_retention()`, or `recover_session()` that reported a wrong count, skipped its postcondition, or archived the
wrong copy would pass the whole suite, because every pin asserts the shape of a call into a mock.

## Implementation Intent
Add the missing layer only: construct the real service with the typed configuration pair the production site
builds, run it against a real `session.sqlite` under `tmp_path`, and pin each method's observable effect and its
postcondition. Keep the command-layer mock pins where they are: they own the command contract.

## Requirements
- `REQ-001`: Create `tests/agent/services/test_db_maintenance_service.py` as a `pytest.mark.contract` module whose
  fixture builds the file with `build_session_schema_sql(1024, vector_enabled=False)` from
  `scripts/db/schema_sql.py:98-196`, keeps one WAL-mode writer connection open, and builds the service from
  `dataclasses.replace(MIN_MAINTENANCE_CONFIG, **overrides)` and a `MIN_DB_CONFIG` replacement whose
  `session_db_path` names that file with `session_vector_enabled=False`, patching nothing of the service class.
- `REQ-002`: Pin `stats()` and `health()` against the file: the session and message counts the fixture inserted,
  zero RAG counters (`DbStats(docs=0, chunks=0, ...)` at `scripts/agent/services/db_maintenance_service.py:54-61`),
  `size_bytes` equal to `PRAGMA page_count` times `PRAGMA page_size`, `wal_pages == 0` while the `-wal` sidecar
  holds frames, and `integrity_ok is False` for a file whose `PRAGMA quick_check` answers an error string.
- `REQ-003`: Pin `checkpoint()` mode resolution and its postcondition: the configured
  `wal_checkpoint_mode` when the argument is `None`, the explicit argument over the configured value, the
  `ValueError` naming the four modes for an unknown mode, `pages_written == 0` with `wal_size_bytes == 0` and
  `verified is True` for `TRUNCATE`, and `verified is False` with a nonzero `wal_size_bytes` for `PASSIVE` while a
  writer holds frames.
- `REQ-004`: Pin the cancellation contract of every method that takes `stop`: `interrupted is True` with
  `verified is False` and no postcondition values for `vacuum()`, `purge()`, `run_retention()`, and
  `recover_session()` when the event is already set; `interrupted is False` for a real `TRUNCATE` checkpoint with
  the same pre-set event; and `interrupted is True` for a checkpoint whose collaborator reports the interrupt.
- `REQ-005`: Pin `vacuum()`: `mode == "strict"`, `page_count_before > page_count_after`, `pages_reclaimed` equal
  to their difference and greater than zero, `verified is True` with the freelist the postcondition reads equal to
  zero, and the `sqlite3.OperationalError` naming `database is locked` when a writer holds `BEGIN IMMEDIATE`.
- `REQ-006`: Pin `purge()`: the age rule deleting only the expired sessions, the count-rule override
  (`purge(1, None)`) and the age rule disabled by `purge(None, 0)`, `kept_active_session` naming a guarded session
  only when the age rule would have deleted it and `None` when it would not, and `rows_before`/`rows_after` with
  `verified` decided by `after == before - removed` at `scripts/agent/services/db_maintenance_service.py:130-169`.
- `REQ-007`: Pin `run_retention()` against the policy it is handed, using the five protection rules of
  `scripts/db/episodic_retention.py:26-45` and `scripts/db/episodic_retention.py:48-58`: one deleted candidate and
  five protected rows (unresolved state, importance at or above `importance_threshold`, event type absent from
  `periods`, relation-linked, inside the period), the fail-closed `blocked` count for an empty `periods` mapping,
  the threshold deciding the same row under `0.8` and `0.99`, and `verified` from the re-count.
- `REQ-008`: Pin the failure contract of `run_retention()`: a store without `episodic_events` yields
  `result == "failed"`, `deleted == 0`, `verified is False`, a `failure_reason` naming
  `no such table: episodic_events`, one `WARNING` record for `retention run failed`, and no exception raised to
  the caller (`scripts/agent/services/db_maintenance_service.py:188-212`).
- `REQ-009`: Pin `recover_session()` on the `_run_integrity_check` classification at `scripts/db/recovery.py:41-57`: a healthy file as
  `integrity_ok is True`, `recovered is False`, `verified is True`, `post_check == "ok"`, `detail == ""`; a missing
  file as `integrity_ok is False`, `verified is False`, a `detail` naming `database file not found`; a corrupted
  file plus a session-shaped backup as `recovered is True`, `logical_ok is True`, `detail` equal to the backup
  path, the live file healthy and holding the backup's rows, and the corrupt original preserved as a separate
  `session_corrupt_*` file; a corrupt file with no backup and a corrupt or foreign backup each as
  `recovered is False` with the corrupt live file preserved; and `verified` following the answer of the re-check.
- `REQ-010`: Keep the 489 command-layer tests and their 28 + 3 patch sites unchanged: no edit to
  `tests/agent/commands/test_agent_cmd_session.py` or `tests/agent/commands/test_command_blocking_offload.py`.
- `REQ-011`: Record the residual gap: `scripts/agent/services/db_maintenance_service.py:257-262` `_file_size`
  keeps its `except OSError` fallback unexercised, because every measured checkpoint run finds a `-wal` sidecar
  (drained to size zero) rather than a missing file, and leave those two statements uncovered.
- `REQ-012`: Record the mutation evidence for every pinned method: the 24-entry battery at
  `/tmp/opencode/agentdb001_mutate2.py`, whose mutations each make the named def fail, and re-run it at the
  implementation HEAD.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/services/test_db_maintenance_service.py` | Create: a 36-def contract module with the `SessionFile` fixture pair and pins for `stats()`, `health()`, `checkpoint()`, `vacuum()`, `purge()`, `run_retention()`, and `recover_session()`, including the two collaborator patches the measured file states cannot produce. | The service is patched at 28 + 3 sites and never constructed (`git grep -c -F 'DbMaintenanceService(' 9cdb3814b974931fcf3b8b6979fca3fe1f89d883 -- tests/` reports nothing) while `scripts/agent/services/db_maintenance_service.py:54-61`, `:63-71`, `:73-104`, `:106-128`, `:130-169`, `:171-212`, `:214-242` carry the untested database behavior; measured coverage is 46 missed of 94 statements (checked in Step 1, Step 7) | REQ-001 to REQ-009, REQ-011, REQ-012; AC-1 to AC-11 | itself | Verified |

### Direct route details
- `tests/agent/services/test_db_maintenance_service.py`: location: a new module in `tests/agent/services/`, defs in
  the order `stats()` and `health()`, `checkpoint()`, the checkpoint interrupt pair, `vacuum()`, `purge()`,
  `run_retention()`, `recover_session()`; method: build a real `session.sqlite` under `tmp_path` from
  `build_session_schema_sql(1024, vector_enabled=False)`, keep one WAL-mode writer open through the fixture,
  construct `DbMaintenanceService` from `dataclasses.replace(MIN_DB_CONFIG, session_db_path=...,
  session_vector_enabled=False)` and `dataclasses.replace(MIN_MAINTENANCE_CONFIG, **overrides)`, assert the
  measured result fields and the file state the run left, and patch only `checkpoint_wal` and `_pragma_text` in
  the two cases Design item 8 records; validation: `uv run pytest tests/agent/services/test_db_maintenance_service.py -q`,
  then `uv run pytest tests/agent/commands -q`, `uv run python tools/check_test_taxonomy.py`, the coverage
  command in `AC-9`, and the filtered full run in `AC-10`.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/db_maintenance_service.py` | The code under test: the seven method bodies, the postcondition reads, `_file_size`'s fallback, and `_resolve_retention`. | REQ-002 to REQ-009, REQ-011 |
| `scripts/agent/services/models.py` | The result dataclasses the pins assert, `DbStats` at `:217` through `DbRecoverResult` at `:309`. | REQ-002, REQ-005 to REQ-009 |
| `scripts/agent/commands/db_session_ops.py` | The only production construction site at `:43` and the policy the command layer builds for `run_retention()` at `:105-117`, which the fixture pair mirrors. | REQ-001, REQ-007 |
| `scripts/db/maintenance.py` | The primitives the service delegates to: `_install_stop` at `:195`, `checkpoint_wal` at `:346-371`, `vacuum_db` at `:374-398`, `purge_old_sessions` at `:485`, and the `DbMaintenanceConfig` defaults the fixture overrides. | REQ-003 to REQ-006 |
| `scripts/db/helper.py` | `health_check` at `:520-535` (the `PRAGMA quick_check` read `health()` uses) and `checkpoint` at `:537-553` (the mode `ValueError`). | REQ-002, REQ-003 |
| `scripts/db/models.py` | `WalCheckpointCounts` at `:17-27`, the value the patched `checkpoint_wal` returns in the interrupt case. | REQ-004 |
| `scripts/db/recovery.py` | `_run_integrity_check` at `:41-57` (`PRAGMA integrity_check`), the backup domain rejection at `:118-132`, and the `missing_database` action at `:498-501`. | REQ-009 |
| `scripts/db/recovery_restore.py` | `build_restore_paths` at `:25-43`, which names the `{stem}_corrupt_{ts}` copy in the database's own directory. | REQ-009 |
| `scripts/db/rotation.py` | `resolve_archive_dir` at `:16-24`, whose `/opt/llm/db/archive` fallback no recovery pin in this Plan reaches. | REQ-001, REQ-009 |
| `scripts/db/episodic_retention.py` | `_EXPIRING_STATES` and `_PROTECTION_SQL` at `:26-45`, `EpisodicRetentionPolicy` at `:48-58`, and `run_retention` at `:175`. | REQ-007, REQ-008 |
| `scripts/db/schema_sql.py` | `build_session_schema_sql` at `:98-196`, the schema the fixture executes. | REQ-001 |
| `scripts/shared/episodic_values.py` | `EXPIRING_RESOLUTION_STATES` at `:53`, the states the age rule may delete. | REQ-007 |
| `tests/agent/_config_test_defaults.py` | `MIN_DB_CONFIG` and `MIN_MAINTENANCE_CONFIG` at `:104-113`, the typed pair the fixture replaces. | REQ-001 |
| `tests/agent/commands/test_agent_cmd_session.py` | The mock pins that must keep passing, including `:1494` and `:1600-1604`. | REQ-010 |
| `tests/agent/services/test_rag_maintenance_persistence.py` | The closest existing service-layer-on-real-file module: its docstring form, REQ citations, and baseline entry. | REQ-001 |
| `tests/integration/conftest.py` | `corrupt_wal_db` at `:167-190`, the byte-truncated shape the recovery recipe matches. | REQ-009 |
| `tests/conftest.py` | The production-path guard the fixture design must satisfy, at `:42-50` and `:234`. | REQ-001 |
| `tools/check_test_taxonomy.py` | The contract marker and the `contract-without-citation` rule at `:387-392` the new module must satisfy. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -c -F 'DbMaintenanceService(' tests/` reports at least one match in
  `tests/agent/services/test_db_maintenance_service.py`, and the module patches neither `DbMaintenanceService`
  nor any of its methods.
- `AC-2` (`REQ-001`): every def lives under `tmp_path` paths only — `rg -n "/opt/llm" tests/agent/services/test_db_maintenance_service.py`
  reports nothing outside the `MIN_DB_CONFIG` import line — and the module passes under the `tests/conftest.py`
  production-path guard.
- `AC-3` (`REQ-002`, `REQ-003`, `REQ-005`, `REQ-006`, `REQ-007`, `REQ-008`, `REQ-009`): each of the seven methods
  has at least one def that reads the file or the result fields the run measured, and no def asserts only that a
  result object exists.
- `AC-4` (`REQ-003`, `REQ-004`): the checkpoint pair is pinned both ways — a real `TRUNCATE` run with a pre-set
  stop event reports `interrupted is False` and `verified is True`, and the patched-collaborator run reports
  `interrupted is True`, `verified is False`, `journal_mode == ""`, and `wal_size_bytes == 0`.
- `AC-5` (`REQ-004`): each of `vacuum()`, `purge()`, `run_retention()`, and `recover_session()` has a def with an
  already-set event that asserts `interrupted is True` and `verified is False`.
- `AC-6` (`REQ-009`): the restore def asserts all four facts on one run — the live file is healthy and holds the
  backup's rows, the corrupt original survives as a distinct `session_corrupt_*` file in the same directory, the
  backup file is still healthy, and `detail` names the backup path.
- `AC-7` (`REQ-010`): `uv run pytest tests/agent/commands -q` reports `489 passed` before and after the change, and
  `rg -c 'db_session_ops.DbMaintenanceService' tests/agent/commands/test_agent_cmd_session.py
  tests/agent/commands/test_command_blocking_offload.py` still reports 28 and 3.
- `AC-8` (`REQ-012`): the 24-mutation battery reports `24/24 mutations killed` at the implementation HEAD, with
  every mutation reverted before any commit.
- `AC-9` (`REQ-011`): `uv run pytest tests/agent/commands tests/agent/services/test_db_maintenance_service.py
  --cov=agent.services.db_maintenance_service --cov-report=term-missing -p no:randomly -q` reports `525 passed`
  and `98%` with missing `261-262`, and `tools/TOOL_DESCRIPTIONS.md` and `docs/` carry no claim about that module
  that this change makes stale.
- `AC-10` (`REQ-001` to `REQ-012`): `uv run pytest tests/agent/services/test_db_maintenance_service.py -q` reports
  `36 passed`, `uv run pytest tests/agent -p no:randomly -q` reports no failure, and the filtered full run
  `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -p no:randomly`
  reports no failure beyond the recorded baseline.
- `AC-11` (`REQ-001` to `REQ-012`): `uv run ruff check tests/`, `uv run ruff format --check tests/`,
  `uv run mypy tests/agent/services/test_db_maintenance_service.py`, `uv run python tools/check_test_taxonomy.py`,
  and `uv run python tools/check_conftest_integrity.py` each report no finding, and `git status --porcelain` after
  the cycle lists only the new module.
- `AC-12` (`REQ-001` to `REQ-012`): the module lands in one commit whose message names the service it pins, so a
  later regression is attributable to that commit.

## Tests
- Per-method: `uv run pytest tests/agent/services/test_db_maintenance_service.py -q` (36 defs) and the pair
  `uv run pytest tests/agent/commands tests/agent/services/test_db_maintenance_service.py -q` (525 defs) that the
  coverage command reads.
- Untouched pins: `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q` (92 defs) and
  `uv run pytest tests/agent/commands/test_command_blocking_offload.py -q`.
- Area and selection: `uv run pytest tests/agent -p no:randomly -q` (5936 defs expected),
  `uv run pytest tests/agent/services -q -p no:randomly` (817 defs expected), and the two collect-only counts in
  the Validation plan.
- Mutation: `uv run python /tmp/opencode/agentdb001_mutate2.py` (or its re-created equivalent) after the module is
  in place, then `git checkout -- scripts/agent/services/db_maintenance_service.py` and `git status --porcelain`.
- Full: `rules/toolchain.md` section 6 filtered run, then the section 7 coverage sequence with
  `--cov=agent.services.db_maintenance_service`. `uv run python tools/run_validation_gates.py --full` is the gate
  battery; it skips `diff-cover` when the diff carries no `scripts/` file, which is the case here.

## Documentation Impact
No `docs/*.md` change: every measured contract agrees with the written statements the Plan cites —
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md:21-23` for `checkpoint_wal`, `vacuum_db`, and `purge_old_sessions`,
`docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md:55-60` for `DbMaintenanceService` ownership of stats,
health, checkpoint, vacuum, purge, session recovery, and Episodic retention on `session.sqlite`, and
`docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md:86` for `session.sqlite` being "restored from backup".
The layer split is recorded in the new module's docstring, as
the Issue's Documentation Impact asks: the module owns the service layer against a real file, and
`tests/agent/commands/test_agent_cmd_session.py` keeps the command layer against a mock.

## Assumptions
- `tmp_path` is a sufficient private writable state root for these pins; the Issue's Constraint names
  `tools/run_tests_isolated.py` as the documented mechanism, and the `tests/conftest.py` guard is what makes the
  choice checkable (`AC-2`).
- The typed pair `MIN_DB_CONFIG` / `MIN_MAINTENANCE_CONFIG` with `session_db_path` replaced is equivalent to the
  configuration the production site builds at `scripts/agent/commands/db_session_ops.py:43` for the purpose of
  these pins, because the service reads only `session_db_path` and the maintenance fields.
- `session_vector_enabled=False` keeps the fixture out of the `sqlite-vec` extension load; no pin in this Plan
  depends on the vector table.

## Unknowns
- `UNK-01`: Whether upstream commits between this freeze and the implementation change the module under test or the
  489-test denominator. Risk: the coverage percentages and area totals quoted here move. Decision: adopt — Phase 1
  re-runs the coverage command and the collect-only counts at the then-current HEAD, and `AC-7` and `AC-9` are
  checked against the values that run prints, each stated as a delta from it. Owner: the implementer. Blocking: False.
- `UNK-02`: Whether the checkpoint interrupt stays unreachable on a real WAL file, which is why `REQ-004` patches
  `checkpoint_wal` for that one case. Measured: every real run with a pre-set event completed
  (`interrupted is False`), at WAL sizes up to 13785552 bytes, because `PRAGMA wal_checkpoint` does not yield to
  the connection's progress handler that `scripts/db/maintenance.py:195` `_install_stop` installs. Decision: keep
  the patched case and keep the real-file case that states the unreachability; re-measure both in Phase 3.
  Owner: the implementer. Blocking: False.
- `UNK-03`: Whether a file state exists whose `PRAGMA integrity_check` (the classification read at
  `scripts/db/recovery.py:41-57`) and `PRAGMA quick_check` (the postcondition read at
  `scripts/agent/services/db_maintenance_service.py:214-242`) disagree. Six measured corruption shapes made both
  raise, one made both answer `ok`, and none made one answer an error string while the other said `ok`. Decision:
  pin that link by patching the module's own `_pragma_text` read, and record the measured shape table. Owner: the
  implementer. Blocking: False.

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/services/test_db_maintenance_service.py` | Create | Low: one new test module; no existing module in `tests/agent/services/` changes, and the 489 defs in the commands area are the guard run first. | 0 (new file) | Low (1 author) | not applicable: no `deploy/`, script, config, or schema file is touched |

- `scripts/agent/services/db_maintenance_service.py` (read only, churn 4, 1 author): the file is unchanged; only
  its measured coverage moves from 51% to 98%, with `261-262` recorded as the residual gap.
- `tests/agent/commands/` (read only): unchanged. Its 489 passing tests and 28 + 3 patch sites are the regression
  guard `AC-7` checks.
- Selection denominators: the suite total moves 20786 to 20822 and the filtered selection 20625 to 20661.
- Gates: `tools/check_test_taxonomy.py` gains one `contract` module with citations; no baseline file changes.

## Design
1. **Fixture shape.** `SessionFile` builds `tmp_path/session.sqlite` with
   `build_session_schema_sql(1024, vector_enabled=False)`, opens a writer with `PRAGMA journal_mode=WAL` and
   `PRAGMA foreign_keys=ON`, and carries `writer_closed` so a case that replaces the path never closes a stale
   handle. Helpers: `insert_sessions(ages)` (one session per age in days through `strftime('%Y-%m-%dT%H:%M:%SZ',
   'now', '-N days')`), `insert_messages(session_id, count)`, `insert_events((id, type, state, importance, age))`,
   `count`, `pragma`, `wal_size`, `backup_to` (the SQLite backup API), `corrupt` (checkpoint the WAL, close the
   writer, zero one 4096-byte page at a third of the file, reopen), `rows_in`, and `integrity_of_live_file`.
   Fixtures: `session` (schema only), `filled_session` (one session plus 200 messages, WAL checkpointed into the
   main file so `corrupt()` damages committed rows), and `_stopped()` (an already-set `threading.Event`).
   The retention policy constant is `EpisodicRetentionPolicy(periods={"work_result": 90}, batch_size=500,
   max_rows_per_cycle=1000, importance_threshold=0.8, recurrence_step=0)`; a case that needs a variant uses
   `dataclasses.replace`.
2. **Production-path shape.** Every path the service opens derives from
   `dataclasses.replace(MIN_DB_CONFIG, session_db_path=str(tmp_path / "session.sqlite"), session_vector_enabled=False)`.
   `MIN_MAINTENANCE_CONFIG` is `DbMaintenanceConfig()` (`scripts/db/rotation.py:16-24` `resolve_archive_dir`
   keeps its `/opt/llm/db/archive` fallback, and no recovery classification or restore path reaches it). Overrides
   are passed as keyword names (`wal_checkpoint_mode`, `retention_max_age_days`, `retention_max_sessions`).
3. **`stats()` and `health()`.** `stats()` reports the inserted counts and zeros for the RAG counters. `health()`
   reports `integrity_ok` from `SQLiteHelper.health_check`'s `PRAGMA quick_check` value (`scripts/db/helper.py:520-535`),
   `size_bytes` as `page_count * page_size`, and `wal_pages` as the constant `0` at
   `scripts/agent/services/db_maintenance_service.py:63-71`; the pin asserts `wal_pages == 0` while
   `wal_size()` reports a sidecar with frames, recording that the metric carries no WAL count.
4. **`checkpoint()`.** Measured contract: with a writer holding frames, `TRUNCATE` leaves `pages_written=0`,
   `journal_mode='wal'`, `wal_size_bytes=0`, `verified=True` — the pragma's counters describe the WAL after the
   truncation — while `PASSIVE` reports `pages_written > 0` with `wal_size_bytes` equal to the size before and
   `verified=False`. With the writer closed, `PASSIVE` reports `0`/`0`/`verified=True`. An unknown mode raises
   `ValueError: checkpoint mode must be one of ['FULL', 'PASSIVE', 'RESTART', 'TRUNCATE']` from the
   `checkpoint` helper at `scripts/db/helper.py:537-556`. The interrupt pair: patching the module's own
   `checkpoint_wal` name to return `WalCheckpointCounts(0, 0, 0, interrupted=True)` reaches the interrupted branch
   of `checkpoint` at `scripts/agent/services/db_maintenance_service.py:73-104`, and the companion def runs a
   real `TRUNCATE` with the same pre-set event and asserts `interrupted is False`, the measured reason for the patch.
5. **`vacuum()`.** Measured contract: `mode='strict'`, a page delta equal to `pages_reclaimed`, `verified=True`
   with `PRAGMA freelist_count` zero afterwards, and a `sqlite3.OperationalError` naming `database is locked` when
   a second connection holds `BEGIN IMMEDIATE`. A pre-set event reaches the `raw.interrupted` branch because
   `scripts/db/maintenance.py:195` `_install_stop` installs a progress handler that `VACUUM` does yield to; the
   fixture uses 500 sessions with messages so the run is long enough to be observed.
6. **`purge()` and `run_retention()`.** `purge()` overrides map to `_resolve_retention` at
   `scripts/agent/services/db_maintenance_service.py:265-283`: `purge(1, None)` exercises the count rule and
   `purge(None, 0)` disables the age rule. `kept_active_session` is reported only for a guarded session the age
   rule would have deleted. `run_retention()` deletes exactly the row no rule protects when the five protection
   rows of `scripts/db/episodic_retention.py:26-45` are present (`deleted=2, blocked=5` measured with two
   deletable candidates), reports `blocked=1` for an empty `periods` mapping, and separates the same row under
   `importance_threshold` `0.8` and `0.99`. The engine failure case builds the schema without `episodic_events`
   and asserts the terminal result plus the `WARNING` record, with no raise.
7. **`recover_session()`.** Measured recipe: commit rows, `PRAGMA wal_checkpoint(TRUNCATE)`, then zero a page —
   `PRAGMA integrity_check` answers `database disk image is malformed` and the classification at
   `scripts/db/recovery.py:41-57` takes the corruption path. A byte-tail truncation of a file whose rows are still
   in the `-wal` sidecar does **not** reach that path, which is why the fixture checkpoints first. Outcomes:
   healthy → `action='vacuum'`, `post_check='ok'`; missing → `action='missing_database'` and a `detail` naming
   `database file not found`, with the postcondition's `SQLiteHelper.open()` creating an empty file there (recorded
   by an `assert path.exists()`); corrupt plus session-shaped backup → `action='restored'`, `logical_ok=True`, the
   corrupt original preserved as `{stem}_corrupt_{ts}` in the database's own directory
   (`scripts/db/recovery_restore.py:25-43`); corrupt with no backup → `action='no_backup'`, `detail='no backup_path provided'`;
   foreign backup → a `detail` naming `backup missing required table 'sessions' for domain 'session'`
   (`scripts/db/recovery.py:118-132`); corrupt backup → not restored. All cases read the live file through fresh
   connections, because a restore replaces the path a pre-opened connection still points at.
8. **Two deliberate collaborator patches.** `checkpoint_wal` (interrupt unreachable on a file, `UNK-02`) and
   `_pragma_text` (the re-check answer that decides `verified`, `UNK-03`). Both patch a module-level name of the
   module under test, never the service class, and each def carries the measured reason in its docstring.
9. **Residual gap.** `_file_size`'s `except OSError` fallback at `scripts/agent/services/db_maintenance_service.py:257-262`
   stays uncovered: every measured checkpoint run finds the sidecar (drained to zero) rather than a missing file.
   Record it in the module docstring rather than fake it with a patch.

## Implementation steps
1. **Phase 1: Preparation — re-verify every citation, count, and the coverage baseline at the implementation HEAD**
   - [x] Re-run `uv run pytest tests/agent/commands --cov=agent.services.db_maintenance_service --cov-report=term-missing -p no:randomly -q` and record the
        def count and the missed-statement list `tests/agent/services/test_db_maintenance_service.py` must lift (`REQ-010`, `REQ-011`).
   - [x] Re-run `rg -c 'db_session_ops.DbMaintenanceService' tests/agent/commands/test_agent_cmd_session.py
        tests/agent/commands/test_command_blocking_offload.py` and `git grep -c -F 'DbMaintenanceService(' 9cdb3814b974931fcf3b8b6979fca3fe1f89d883 -- tests/`,
        confirming the 28 + 3 patch sites and that no test constructed the class at that revision (`REQ-010`).
   - [x] Re-run `uv run pytest tests/ --collect-only -q` and the filtered `--collect-only` selection, and
        `uv run python tools/check_plan_citations.py plans/20261224-212235_agentdb001_maintenance-service-never-run.md --drift`, recording every citation that moved (`REQ-001`).
2. **Phase 2: Create `tests/agent/services/test_db_maintenance_service.py` — docstring, marker, fixtures, `stats()` and `health()` defs**
   - [x] Write the module docstring naming the layer split, the REQ ids, and the residual gap (`REQ-001`, `REQ-011`).
   - [x] Add `pytestmark = pytest.mark.contract`, the `SessionFile` fixture pair, `session`, `filled_session`, and
        `_stopped()` as Design item 1 and Design item 2 specify, then `test_stats_reports_the_rows_the_file_holds`
        and the four `health()` defs (`REQ-002`).
   - [x] Run `uv run pytest tests/agent/services/test_db_maintenance_service.py -q` and `uv run python tools/check_test_taxonomy.py`.
3. **Phase 3: `checkpoint()` defs and the interrupt pair in `tests/agent/services/test_db_maintenance_service.py`**
   - [x] Add the five mode/postcondition defs and the unknown-mode `ValueError` def (`REQ-003`).
   - [x] Re-measure the real `TRUNCATE` run with a pre-set event before adding the patched-collaborator def, and
        keep both (`REQ-004`).
4. **Phase 4: `vacuum()` and `purge()` defs in `tests/agent/services/test_db_maintenance_service.py`**
   - [x] Add the four `vacuum()` defs and the `vacuum`/`purge` pre-set-event defs (`REQ-004`, `REQ-005`).
   - [x] Add the six `purge()` defs covering both rules and the guard exemption (`REQ-006`).
   - [x] Run `uv run pytest tests/agent/services -q -p no:randomly`.
5. **Phase 5: `run_retention()` defs in `tests/agent/services/test_db_maintenance_service.py`**
   - [x] Add the four policy defs covering the five protection rows, the fail-closed case, and the threshold pair
        (`REQ-007`), then the interrupt def (`REQ-004`).
   - [x] Add `test_run_retention_reports_a_failed_run_on_the_result_and_logs_a_warning` (`REQ-008`).
6. **Phase 6: `recover_session()` defs in `tests/agent/services/test_db_maintenance_service.py`**
   - [x] Add the seven defs with the checkpoint-then-zero-a-page recipe, reading every result through fresh
        connections and asserting the four restore facts of `AC-6` (`REQ-004`, `REQ-009`).
7. **Phase 7: Gates and evidence for `tests/agent/services/test_db_maintenance_service.py`**
   - [x] Run `uv run ruff check tests/`, `uv run ruff format --check tests/`, and `uv run mypy` on the module.
   - [x] Run the 24-mutation battery (`AC-8`), restore `scripts/agent/services/db_maintenance_service.py`, and
        confirm `git status --porcelain` lists no mutation (`REQ-012`).
   - [x] Run `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_conftest_integrity.py`.
   - [x] Run the coverage command (`AC-9`), record the residual `261-262` gap and its reason (`REQ-011`), the two
        collect-only counts, `uv run pytest tests/agent/commands -q`, and `uv run pytest tests/agent -p no:randomly -q`.
   - [x] Run the filtered full suite (`AC-10`) and the `rules/toolchain.md` section 7 coverage sequence, then land
        the single commit `AC-12` requires.

### Release units
**Unit**: service-layer pins | **Phases**: 2, 3, 4, 5, 6 | **Reason**: every def is a pin on one method of the same new module, and each phase leaves the module green, so the phases are one releasable increment rather than independent units.
**Unit**: evidence and gates | **Phases**: 1, 7 | **Reason**: the baseline counts (Phase 1) and the mutation, coverage, and suite denominators (Phase 7) are measurements of the module the first unit lands, and only the Phase 7 commit is publishable.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/services/test_db_maintenance_service.py` | Unit (real file under `tmp_path`) | `uv run pytest tests/agent/services/test_db_maintenance_service.py -q` | 36 defs pass, no failure, no skipped def | the measured module ran `36 passed in 34.38s` at HEAD 9cdb3814b974931fcf3b8b6979fca3fe1f89d883 |
| `tests/agent/services/test_db_maintenance_service.py` | Coverage | `uv run pytest tests/agent/commands tests/agent/services/test_db_maintenance_service.py --cov=agent.services.db_maintenance_service --cov-report=term-missing -p no:randomly -q` | `525 passed`; 94 statements, 2 missed, `98%`, missing `261-262` | without the module the same command reports `489 passed`, 94 statements, 46 missed, `51%`, missing `65-67, 85-98, 113-122, 188-207, 223-235, 247-248, 253-254, 259-262, 280` |
| `tests/agent/commands/test_agent_cmd_session.py` | Regression | `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`; `rg -c 'db_session_ops.DbMaintenanceService' tests/agent/commands/test_agent_cmd_session.py` | 92 defs pass; 28 patch sites unchanged | `92 passed` and 28 sites at HEAD; `:1494` and `:1600-1604` unchanged |
| `tests/agent/commands/` | Regression | `uv run pytest tests/agent/commands -q` | `489 passed`, unchanged | `489 passed, 2 warnings in 2.45s` at HEAD |
| `tests/agent/services/` | Regression | `uv run pytest tests/agent/services -q -p no:randomly` | 817 defs pass | `781 passed` without the module at HEAD |
| `tests/agent/` | Regression | `uv run pytest tests/agent -p no:randomly -q` | no failure | `5936 passed, 1 warning in 137.20s` with the module; 5900 without it |
| mutation battery | Mutation | `uv run python /tmp/opencode/agentdb001_mutate2.py` then `git checkout -- scripts/agent/services/db_maintenance_service.py` | `24/24 mutations killed`, no survivor, `git status --porcelain` lists only the new module | `24/24 mutations killed` at HEAD, every survivor line empty |
| selection counts | Selection | `uv run pytest tests/ --collect-only -q`; `uv run pytest tests/ -m "not integration and not production_paths_allowed and not repo_scan" --collect-only -q` | total rises by exactly 36 from the module-absent count at the same HEAD | `20786 tests collected` and `20625/20786 tests collected (161 deselected)` without the module; `20822` and `20661/20822` with it |
| full suite | Regression | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -p no:randomly` | no new failure | the selection ran `20661 passed, 54 warnings in 305.75s (0:05:05)` with the module present at HEAD |
| lint and test gates | Static gate | `uv run ruff check tests/`; `uv run ruff format --check tests/`; `uv run mypy tests/agent/services/test_db_maintenance_service.py`; `uv run python tools/check_test_taxonomy.py`; `uv run python tools/check_conftest_integrity.py` | all clean | all clean with the module present at HEAD: `All checks passed!`, module `Success: no issues found in 1 source file`, `test taxonomy: no findings` |
| full gate battery | Static and coverage gate | `uv run python tools/run_validation_gates.py --full` | every routed gate reports `Pass`; the coverage line reports `no scripts/ Python file changed, so pytest ran without --cov and diff-cover was skipped (N/A)` | run at plan time at HEAD 9cdb3814b974931fcf3b8b6979fca3fe1f89d883: exit 0, `mode: full`, 3 changed files, every gate `Pass` |

## Risks
- **Risk**: a pin encodes an accident of the fixture (a page count, a WAL size) rather than the contract. →
  **Mitigation**: every asserted number is either read back from the file in the same def (`PRAGMA page_count`,
  `PRAGMA freelist_count`, `wal_size()`, `rows_in()`) or is a constant the code writes (`wal_pages=0`,
  `mode='strict'`); the mutation battery (`AC-8`) is the check that each assertion is load-bearing.
- **Risk**: the recovery pins replace a path a connection still holds and read a stale file. → **Mitigation**: the
  recipe checkpoints and closes the writer before the damage, and every recovery assertion reads through fresh
  connections (`Design` item 7, `AC-6`).
- **Risk**: a corruption shape that raises instead of answering with an error string makes a pin depend on the
  SQLite build. → **Mitigation**: the recipe is the measured one (zero one 4096-byte page after a `TRUNCATE`
  checkpoint), the alternative shapes are recorded in the module docstring, and the pins assert `!= "ok"` and the
  `malformed` text rather than a full error string.
- **Risk**: the two collaborator patches become the pins people trust for the interrupt and the re-check. →
  **Mitigation**: each is paired with a real-file def that states the measured unreachability or the shape table,
  and both are documented in `UNK-02` and `UNK-03`.
- **Risk**: the module slows the suite. → **Mitigation**: measured cost is 34.38s for the module and 305.75s for
  the filtered full run against the 295.75s module-absent baseline recorded in the frozen `taudit002` Plan; the
  heaviest defs (500 sessions for `vacuum`, 600 events for `run_retention`) are the ones that make an interrupt
  observable, and Phase 7 records the run time.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-verify citations, counts, and the coverage baseline at the implementation HEAD | Completed | 2026-12-24 | 2026-12-24 | re-ran at 9cdb3814b974931fcf3b8b6979fca3fe1f89d883: `489 passed`, 94 statements with 46 missed (51%); 28 + 3 patch sites; `--drift` reports `absent 0` |
| 2 | Create the module: docstring, marker, fixtures, `stats()` and `health()` defs | Completed | 2026-12-24 | 2026-12-24 | committed in 1c2d9733242be0516270b5ea26c79e00647fc5e6; `36 passed` |
| 3 | `checkpoint()` defs and the interrupt pair | Completed | 2026-12-24 | 2026-12-24 | the real pre-set-event run reported `interrupted=False`, which is why the patched case is kept |
| 4 | `vacuum()` and `purge()` defs | Completed | 2026-12-24 | 2026-12-24 | `tests/agent/services` ran green with the module present |
| 5 | `run_retention()` defs including the failure-and-log case | Completed | 2026-12-24 | 2026-12-24 | `deleted=2, blocked=5`; `blocked=1` for an empty `periods`; `result='failed'` with one WARNING record |
| 6 | `recover_session()` defs | Completed | 2026-12-24 | 2026-12-24 | the checkpoint-then-zero-a-page recipe reached the restore path; the corrupt original archived beside the DB |
| 7 | Gates, mutation battery, coverage, collect-only counts, area runs, filtered full run, single commit | Completed | 2026-12-24 | 2026-12-24 | `24/24 mutations killed`; `98%` (missing `261-262`); `20822` and `20661/20822` collect counts; `20661 passed, 54 warnings in 305.75s`; `run_validation_gates.py --full` exit 0; commit 1c2d9733242be0516270b5ea26c79e00647fc5e6 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111439_agentdb001_maintenance-service-never-run.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-212235
- **Evidence revision**: eeafa7a2a04d2ed7e8c2472ddf250dcb313d2fbc
- **Related target files**: `tests/agent/services/test_db_maintenance_service.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; Required Changes (first bullet); Constraints | `tests/agent/services/test_db_maintenance_service.py` | 1, 2 | AC-1, AC-2, AC-11 | `uv run pytest tests/agent/services/test_db_maintenance_service.py -q` | Explicit in issue |
| REQ-002 | Problem (third bullet); Required Changes (second bullet) | `tests/agent/services/test_db_maintenance_service.py` | 2 | AC-3 | `test_stats_reports_the_rows_the_file_holds` and the four `health()` defs | Explicit in issue |
| REQ-003 | Problem (third bullet); Required Changes (third bullet) | `tests/agent/services/test_db_maintenance_service.py` | 3 | AC-3, AC-4 | the five `checkpoint()` defs and `test_checkpoint_rejects_a_mode_the_pragma_does_not_support` | Explicit in issue |
| REQ-004 | Required Changes (second to fifth bullets); Unresolved Questions | `tests/agent/services/test_db_maintenance_service.py` | 3, 4, 5, 6 | AC-4, AC-5 | the interrupt pair and the four pre-set-event defs | Explicit in issue |
| REQ-005 | Problem (third bullet); Required Changes (third bullet) | `tests/agent/services/test_db_maintenance_service.py` | 4 | AC-3 | the four `vacuum()` defs | Explicit in issue |
| REQ-006 | Problem (third bullet); Required Changes (third bullet) | `tests/agent/services/test_db_maintenance_service.py` | 4 | AC-3 | the six `purge()` defs | Explicit in issue |
| REQ-007 | Problem (third bullet); Required Changes (fourth bullet); Unresolved Questions (first item) | `tests/agent/services/test_db_maintenance_service.py` | 5 | AC-3 | the four `run_retention()` policy defs | Explicit in issue |
| REQ-008 | Required Changes (fourth bullet) | `tests/agent/services/test_db_maintenance_service.py` | 5 | AC-3 | `test_run_retention_reports_a_failed_run_on_the_result_and_logs_a_warning` | Explicit in issue |
| REQ-009 | Problem (third bullet); Required Changes (fourth bullet); Unresolved Questions (second item) | `tests/agent/services/test_db_maintenance_service.py` | 6 | AC-3, AC-6 | the seven `recover_session()` defs | Explicit in issue |
| REQ-010 | Constraints (first bullet); Out of Scope (second bullet); Testing Expectations (second bullet) | `tests/agent/commands/test_agent_cmd_session.py` (read only) | 1, 7 | AC-7 | `uv run pytest tests/agent/commands -q` | Explicit in issue |
| REQ-011 | Acceptance Criteria (fourth bullet) | `tests/agent/services/test_db_maintenance_service.py` | 7 | AC-9 | the coverage row of the Validation plan | Inferred from issue: the issue requires the coverage sequence, and the residual statements must be recorded |
| REQ-012 | Acceptance Criteria (second bullet); Testing Expectations | `/tmp/opencode/agentdb001_mutate2.py` (external evidence) | 7 | AC-8 | the mutation row of the Validation plan | Explicit in issue |
