## Goal
- Prove the fail-closed rule in a real Writer process: an induced critical state refuses an intent append, accepts a completion append, reports the state in `status`, and closes the client gate (REQ-003, REQ-004; AC-3, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/integration/test_audit_capacity_roundtrip.py` (new): one real-process case set for the capacity path. No other test file is changed by this document.

## Assumptions
- The Writer runs as a subprocess with a temporary configuration file, the way `tests/integration/test_audit_writer_roundtrip.py` does: the test writes its own `audit_writer.toml` and passes `--config`, so the shipped file is not read.
- The critical state is induced by thresholds written in that temporary file, not by filling the filesystem, so the run does not depend on the host's free space and stays deterministic.
  Verification 2026-12-07: the thresholds alone do not classify a test store as critical. A store the Writer creates is about 57 KB, and `store_size_*_mb` are positive integers, so the smallest possible pair (warning 1, critical 2) is not crossed by a store of that size. The run therefore extends the store file to the critical value with `os.truncate` after the process has opened it, which keeps the classification the Writer's own reading of the file it holds and keeps the run deterministic without writing thousands of rows. Extending the file leaves the store valid: `PRAGMA integrity_check` reports `ok` and later appends are acknowledged.
  Verification 2026-12-07: the other two pairs cannot be left at the approved values if the assertion is that the store-size measure alone decides the state, because the host's free space can cross `free_disk_critical_percent` on its own. The test pins the free-disk pair below any reading a test filesystem produces and asserts that the wal and free-disk readings stay below their warning values, so the contributor the test names is the one that decides.
- The `integration` marker keeps the run out of the default suite, as the model file states.
- The readiness wait reuses the model file's timeout (20 seconds).

## Design decisions
- Induce the state through one pair only, the store-size pair, and leave the other pairs at the approved values, so the reading that decides the state is the one the test names; the loader refuses a pair that contradicts the severity direction, so the induced pair keeps warning below critical.
- Use an intent event and a completion event of the same operation, so the case proves the distinction AC-3 and AC-4 depend on: the same store state refuses one and accepts the other.
- Assert the reply's typed code, not only the refusal, so `capacity_critical` is distinguished from `queue_full` at the protocol level.

## Alternatives considered
- Drive the state through a stand-in server in a unit test: rejected, the Plan asks for real-process evidence that the gate, the reply and the client read agree, which a stand-in cannot show.
- Fill the store with rows until the size threshold is crossed: rejected, the row count is slow and the free-space pair would be unpredictable on the test host.

## Implementation
### Target file
`tests/integration/test_audit_capacity_roundtrip.py` (new)
### Procedure
- Build the subprocess helper as the model file does: temporary store, socket, and a configuration file carrying `store_path` plus `store_size_warning_mb` 1 and `store_size_critical_mb` 2, so the small test store classifies as critical.
- `TestCapacityRoundtrip` (new): one case per assertion below.
  - `status` reports the state as critical and carries the readings, with no path or identity in them (AC-5).
  - An intent append (`event_type` `tool_exec` with `outcome` `allowed`) is refused with `capacity_critical`.
  - A completion append for the same operation succeeds on the same state and returns a record hash.
  - The client attached to the socket Writer reports `accepts_new_operations()` false while `is_available()` stays true.
  - `dispatch_tool` refuses a side-effecting call in the same process, and a read-only call is not refused.
  - `--status` prints the reply as JSON with the state, and `--check` still exits 0 for a ready Writer.
### Method
- Test-only change; no production module is imported for its behavior beyond the public entry points and the client seam.
### Details
- The test waits for the first sample before asserting, so the first `status` answer is not empty. The sampling interval is set to 1 second in the temporary file so the extended store is reflected in the state without waiting the default 10 seconds.

## Compatibility considerations
- `tests/integration/test_capacity_policy_invariant.py` (INV-23) asserts that every store it covers has a `CAPACITY_STORE_PATH_KEYS` entry, and `audit.sqlite` has none, so this behavior cannot be covered there; the exclusion is recorded in `docs/41_db/db_08_active_databases.md` (row 22). Verification 2026-12-07: the assertion is `test_every_store_in_the_invariant_has_a_path_key` at `tests/integration/test_capacity_policy_invariant.py:291-300`; the map itself is `scripts/db/config.py:150` and holds the five keys `rag`, `session`, `workflow`, `mcp_dedup`, `mdq`, with no audit key.
- The fixture client used through `dispatch` comes from the shared factory, so this row depends on the stand-in writer change recorded in row 13's document.

## Security considerations
- `N/A: test-only row; the run uses a temporary store and socket under the test working directory.`

## Rollback considerations
- Revert the commit; the file is new and nothing else references it.

## Validation plan
- `uv run pytest tests/integration/test_audit_capacity_roundtrip.py -q` — AC-3 and AC-4 end-to-end.
- `uv run pytest tests/integration/test_audit_writer_roundtrip.py -q` — the model run still passes.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this test file.

## Completion criteria
- The same Writer process refuses the intent append with `capacity_critical`, accepts the completion append, reports the state in `status`, and closes the gate for a side-effecting call while a read-only call still runs.

## Out of Scope
- The classification implementation, the configuration keys, the client methods, and the docs statements.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the roundtrip test per Procedure | Completed | 20261208-000335 | 20261208-000335 | tests/integration/test_audit_capacity_roundtrip.py created with the subprocess helper in the model file's shape and class TestCapacityRoundtrip, 6 cases: status reports critical with the readings and no path or identity, intent append refused with ERR_CAPACITY_CRITICAL (not queue_full), completion append of the same operation_id succeeds, client gate false while is_available stays true, dispatch_tool refuses a side-effecting call and runs a read-only call, --status prints the state as JSON and --check still exits 0. The store-size assumption and the other pairs were corrected by Step 3b; the store is extended to the critical value after the process opens it. |
| 2 | Run the targeted tests | Completed | 20261208-000335 | 20261208-000335 | uv run pytest tests/integration/test_audit_capacity_roundtrip.py -q: 6 passed. Model run tests/integration/test_audit_writer_roundtrip.py -q: 11 passed, unchanged. ruff format and check pass; mypy clean on this file. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | INV-23 cannot cover this store because `audit.sqlite` has no `CAPACITY_STORE_PATH_KEYS` entry; an owner decision is needed on whether the invariant test gains a target row | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (the typed capacity refusal at critical) and `REQ-004` (the fail-closed gate for new side-effecting operations)
- **Source issue**: `issues/20261207-100130_auditops002_audit-capacity-health.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112511_auditops002_audit-capacity-health.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-160457
- **Related target files**: `tests/integration/test_audit_capacity_roundtrip.py`
