# Catch sqlite3.Error in SQLiteHelper.close

## Priority
Medium

## Summary

`SQLiteHelper.close` wraps `conn.close()` in `except OSError`, but `sqlite3.Error` is not an `OSError` subclass, so the failure class `conn.close()` actually raises propagates out of `close()`, `__exit__`, and the re-open branch of `open()` — the log-and-continue behavior documented there never applies.

## Background

`scripts/db/helper.py` `close()`: `try: self.conn.close() except OSError as e: logger.warning("Error while closing SQLite connection: %s", e)` with a `finally` that resets `self.conn` and clears read-only sidecar residue. `__exit__` calls `close()` when the connection is not reused, and `open()` calls `close()` on any existing connection before reconnecting. A reproduction (`/tmp/opencode/dbreview_probe2.py`, throwaway script): `issubclass(sqlite3.Error, OSError)` is `False`; a connection whose `close()` raises `sqlite3.OperationalError("disk I/O error")` propagated the exception out of `helper.close()` with no warning log, while the `finally` block still cleared `self.conn` and the residue list. No resource leak occurs; the broken guarantee is the swallowing.

## Problem

A close-time SQLite failure — checkpoint or flush failure, `SQLITE_BUSY`, disk I/O error — escapes into teardown code that expects recording, not raising: `__exit__` of a `with SQLiteHelper(...)` block can raise over the caller's own in-flight exception, replacing it, and a re-open `open()` can abort after its previous connection is already closed. Both sit in shutdown teardown and maintenance paths that the shutdown contract says are each independent and protected.

## Reason for Change

`docs/23_agent/agent_02_runtime-architecture.md` states every shutdown step is independent and protected, one failing does not block the others, and each records one outcome; a helper `close()` that re-raises a SQLite error violates that from inside the db layer. The handler as written is dead code for the exception type the call can produce.

## Implementation Intent

Change the handler to `except sqlite3.Error` (keeping an `OSError` branch if the owners want the residual file-system case covered), keep the existing `finally` reset, and pin the behavior with a test that a `sqlite3.OperationalError` raised by `close()` is logged as a warning and swallowed, including through `__exit__` and the re-open path.

## Target Files or Areas

- `scripts/db/helper.py` (`close`, `__exit__`, `open`)
- `tests/db/test_sqlite_helper.py`

## Required Changes

- A simulated `conn.close()` failure of type `sqlite3.OperationalError` produces one warning log and no propagated exception.
- `__exit__` does not raise when the guarded close fails, so the context manager's own exception is not masked.

## Constraints

- The `finally` reset (`self.conn = None`, read-only sidecar cleanup) must keep running on every path; REQ-006 sidecar cleanup unchanged.
- No change to `commit`'s existing `except sqlite3.OperationalError` log-and-raise semantics — this issue is about `close` only.
- Non-SQLite exceptions such as `KeyboardInterrupt` must keep propagating.

## Acceptance Criteria

- The reproduction shows a logged warning and a swallowed `sqlite3.OperationalError`.
- `tests/db/test_sqlite_helper.py` stays green with the new case.

## Testing Expectations

Targeted pytest on `tests/db/test_sqlite_helper.py`. No full-suite run.

## Documentation Impact

Expected none: `helper.close`'s documented behavior is already log-and-continue; the code is what changes. If owners decide teardown should propagate close failures instead, the docstring and the shutdown-step description must be updated rather than the handler.

## Out of Scope

- `commit`, `checkpoint`, and `vacuum` error semantics (`plans/done/20261115-050112_dbreview006_maintenance-error-semantics.md`, landed).
- The shutdown coordinator's own handling of step failures.

## Dependencies

- `issues/done/20261114-092853_dbreview005_helper-open-leak.md` and `plans/done/20261115-043850_dbreview005_helper-open-leak.md` (landed) — the `open()` reconnect teardown this issue's re-open path interacts with.
- `plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` (`Completed; In Progress`) — the teardown contract whose independence claim this failure mode breaks.

## Unresolved Questions

- Whether shutdown teardown is meant to tolerate a close-time SQLite failure at all, or to surface it in the shutdown report (`Needs confirmation`; the cliplc004 plan is still `Completed; In Progress`, so what to check is how the coordinator treats an exception raised from `SQLiteHelper.__exit__`). The log-and-continue fix assumes tolerance.

## AI Implementation Instruction

Widen the except clause and add a failure-injection test; do not restructure `close`.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-055130
- **Related target files**: `scripts/db/helper.py`
