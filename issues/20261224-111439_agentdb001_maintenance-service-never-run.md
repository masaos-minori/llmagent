# The DB maintenance service is patched in every test and never executed

## Priority
Medium

## Summary
Give `scripts/agent/services/db_maintenance_service.py` at least one test home that runs its
methods against a real database instead of replacing the class with a mock.

## Background
`scripts/agent/services/db_maintenance_service.py` defines `DbMaintenanceService` (line 42) as the
owner of maintenance operations on `session.sqlite`: `stats`, `health`, `checkpoint`, `vacuum`,
`purge`, `run_retention`, and `recover_session`, each opening the database through `SQLiteHelper`
and the typed `DbConfig`/`DbMaintenanceConfig` values the owning process supplies. At HEAD
`d212a351c` the only test references replace the class: `rg -c 'db_session_ops.DbMaintenanceService'
tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_blocking_offload.py`
reports 28 and 3 patch sites, and `rg -c -F 'DbMaintenanceService(' tests/` reports no constructor
call anywhere in `tests/`, while `scripts/agent/commands/db_session_ops.py:43` is the only production
construction site. `rg -ln "db_maintenance_service" tests/` reports only
`tests/agent/commands/test_agent_cmd_session.py`.

## Problem
The command-layer tests assert the shape of a call into a mock — for example
`tests/agent/commands/test_agent_cmd_session.py` sets `mock_svc.run_retention.return_value` (line
1494) and asserts `mock_svc.recover_session.assert_called_once_with("/path/to/backup.db")` (line
1602). Nothing asserts
that the real methods do the thing their names state: that `stats` (line 54) counts sessions and
messages, that `checkpoint` (line 73) and `vacuum` (line 106) act on the database the config names,
that `run_retention` (line 171) applies the retention policy it is handed, or that `recover_session`
(line 214) behaves as its result type claims.
`tests/agent/services/` has no maintenance-service test file (`ls tests/agent/services/ | rg
maintenance` returns only `test_maintenance_jobs.py` and `test_rag_maintenance_persistence.py`, which
import `agent.services.maintenance_jobs` and `agent.services.rag_maintenance_service` respectively).
The 489 command-layer tests reach 51% of the module's statements:

```bash
uv run pytest tests/agent/commands -q \
  --cov=agent.services.db_maintenance_service --cov-report=term-missing
```

reports 46 of 94 statements uncovered (`65-67, 85-98, 113-122, 188-207, 223-235, 247-248, 253-254,
259-262, 280`), because every method body that opens a database runs against a mock.

## Reason for Change
Maintenance operations touch database state directly and run on operator commands; a broken
`purge`, `vacuum`, or `run_retention` would be invisible to the suite because every pin replaces the
object with a mock.

## Implementation Intent
Add the missing layer only: a test module that constructs the service with the typed configs against
a temporary database and pins each method's observable effect. Keep the existing command-layer
mock pins unchanged — they own the command contract, not the service behavior.

## Target Files or Areas
- `scripts/agent/services/db_maintenance_service.py` (read only)
- `tests/agent/services/` (new test module)
- `tests/agent/commands/test_agent_cmd_session.py` (read only; the mock pins stay)
- `scripts/agent/commands/db_session_ops.py` (the construction site whose wiring the service tests
  complement)

## Required Changes
- Add a test module that constructs `DbMaintenanceService` with a temporary `session.sqlite` and the
  typed configs.
- Pin `stats` and `health` against known row counts.
- Pin `checkpoint`, `vacuum`, and `purge` against the observable database state they change.
- Pin `run_retention` against the policy it is configured with, and `recover_session` against its
  success and failure result shapes.
- Keep each pin independent of `/opt/llm` state (temporary paths only).

## Constraints
- Existing mock-based command pins must keep passing; the new tests are an additional layer, not a
  replacement.
- Pins must use private writable state roots so no test touches production paths
  (`tools/run_tests_isolated.py` is the documented mechanism).
- Any test that runs `vacuum` or `checkpoint` must bound its runtime; the suite is already
  wall-time budgeted.

## Acceptance Criteria
- `rg -c -F 'DbMaintenanceService(' tests/` reports at least one construction in a test file.
- Each method listed in `Required Changes` has a pin, and each pin fails under a local mutation of
  the method it pins.
- `uv run pytest tests/agent/services -q` and the full filtered run pass.
- Coverage of the module is reported by the coverage sequence for the change.

## Testing Expectations
- New unit pins in `tests/agent/services/`.
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q` to confirm the existing mock pins
  are untouched.
- Full: `rules/toolchain.md` section 6 filtered run, then the section 7 coverage sequence.

## Documentation Impact
Record which layer tests the service (service layer vs. command layer) in the new module's docstring
so the split is visible. `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` is the
document that describes maintenance behavior; update it only if a pin contradicts a statement there.

## Out of Scope
- Changing any maintenance method's behavior, signature, or configuration source.
- Replacing the command-layer mock pins.
- Changing `RagMaintenanceService`.

## Dependencies
None.

## Unresolved Questions
- Resolved during verification: `run_retention` needs no participant registry. The engine entry point
  `scripts/db/episodic_retention.py` takes an `EpisodicRetentionPolicy`, and the production site builds
  exactly one from configuration (`scripts/agent/commands/db_session_ops.py:110-116`) and passes it to
  `run_retention` at `scripts/agent/commands/db_session_ops.py:117`. A configured policy is enough to
  pin the method.
- Resolved during verification: `recover_session` can be pinned through real files instead of patching
  `scripts/db/recovery.py`. The damage has to reach the main database file: `recover_corruption()`
  classifies the file through `PRAGMA integrity_check` (`scripts/db/recovery.py:41-57`), so truncating a
  file whose rows still sit in its `-wal` sidecar passes that check, while checkpointing first
  (`PRAGMA wal_checkpoint(TRUNCATE)`) and then zeroing one page answers `database disk image is malformed`
  and takes the restore path. `tests/integration/conftest.py:167-190` builds the same byte-truncated shape
  for its integration fixtures. A successful restore replaces the live path and leaves the corrupt original
  beside it as `{stem}_corrupt_{ts}` in the database's own directory (`scripts/db/recovery_restore.py:25-43`),
  not under the configured `archive_dir`.

## AI Implementation Instruction
Construct the real service; do not patch it. Use temporary database paths and the typed config
objects the production construction site builds. Assert observable database state, not internal
calls.

## Traceability
- **Workflow phase**: test-audit
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-111439
- **Related target files**: `scripts/agent/services/db_maintenance_service.py`, `tests/agent/services`, `tests/agent/commands/test_agent_cmd_session.py`, `scripts/agent/commands/db_session_ops.py`
