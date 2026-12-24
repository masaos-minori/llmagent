# Split the WAL checkpoint step into phase methods

## Priority
Medium

## Summary
Decompose `WalCheckpointManager._checkpoint_step` (radon C(18), nesting depth 5, three
interleaved try blocks) into private phase methods — the PASSIVE attempt, the
TRUNCATE-with-retries loop, and one consolidated stop/deadline check — so the
shutdown-critical worst path can be followed in one screen. Behavior-preserving; the
database connection never leaves the worker thread.

## Background
- `scripts/agent/wal_checkpoint_manager.py:195-282`: `_checkpoint_step` runs inside
  `asyncio.to_thread` (L193); its docstring pins the contract "the connection never leaves
  this worker thread" (L198).
- radon cc (measured 2026-12-24): `M 195:4 WalCheckpointManager._checkpoint_step - C (18)`.
  The module's other hotspot, `_backup_step` (C(11)), is out of scope.
- Structure (code reading, 2026-12-24): journal-mode guard, then the PASSIVE attempt
  (interrupt check, no-progress detection), then the TRUNCATE retry loop
  (`_MAX_TRUNCATE_ATTEMPTS`, `_stop_reason`, `_backoff_sleep`) — eight scattered
  `return False, errors` sites — all inside one `with SQLiteHelper(...)` block and a
  `finally` that clears the interrupt handler.
- Outcomes are a `(success: bool, errors: list[tuple[str, str]])` pair with three distinct
  error kinds (`_interrupted_error`, `wal_checkpoint_no_progress`,
  `wal_checkpoint_truncate`) — the result contract consumed by `checkpoint_sync` callers.

Adversarial verification (2026-12-24):
- Confirmed C(18).
- The suite asserts no `wal_checkpoint_truncate` result, so retry exhaustion is uncovered.
- A consolidated stop/deadline check would merge three different error messages; it is left out.

## Problem
Tracing the worst path (PASSIVE fails, TRUNCATE retries, backoff interrupted by stop or
deadline) requires holding three interleaved try blocks and eight exit sites in mind. A new
checkpoint mode or retry-policy change means editing inside the interleaving, risking the
interrupt-handler cleanup or a stop-seen check. This is the shutdown path, where a
regression stays invisible until an incident.

## Reason for Change
Pure maintainability on a shutdown-critical path: each phase becomes a named method with one
exit vocabulary, and the controller keeps only connection ownership and control flow. No
behavior change is intended; the existing suite is the characterization baseline.

## Implementation Intent
Extract private methods on the class, each receiving the open `db` handle and never opening
its own connection (the L198 contract):

- `_run_passive(db)`: the PASSIVE attempt, its interrupt check, and the no-progress
  detection; returns the outcome plus any error entry.
- `_run_truncate_with_retries(db, deadline, stop)`: the retry loop, the stop-reason and
  backoff checks, and its error entries.
- Consolidate the stop/deadline outcome construction (`_stop_seen` to `_interrupted_error`,
  `_stop_reason`) so each check lives in one place. The existing module helpers `_stop_seen`,
  `_stop_reason`, `_backoff_sleep`, and `_interrupted_error` keep their signatures and
  semantics.

`_checkpoint_step` keeps: opening the connection (`SQLiteHelper(...).open(write_mode=True)`),
the `interrupt_when` wiring, the journal-mode guard, dispatch to the two phase methods, and
the `finally` cleanup; target roughly 20 lines. Exact return shapes are an implementation
choice as long as the public `(bool, list[tuple[str, str]])` result is value-identical.

## Target Files or Areas
- `scripts/agent/wal_checkpoint_manager.py`
- `tests/agent/test_wal_checkpoint_manager.py` (reuse as characterization; additive tests
  only)

## Required Changes
- Extract the two phase methods and the consolidated stop/deadline check.
- Rewire `_checkpoint_step` to the controller shape; keep the `finally` interrupt-clear
  block in the controller.
- No changes to `checkpoint_sync`, `backup_sync`, `_backup_step`, or the public result
  contract.

## Constraints
- Behavior-preserving refactor: follow the `python-refactoring` skill's staged process. Same
  result values, same error tuple names and messages, same log lines and order, same
  `sqlite3.Error` handling on every path.
- The connection never leaves the worker thread: helpers receive the open handle; no helper
  opens its own `SQLiteHelper`.
- Keep the existing error-log masking behavior (error type name plus masked message)
  untouched.
- Single-file source change; no public API change.

## Acceptance Criteria
- `radon cc` reports `_checkpoint_step` at B or better, and each new method at C or better
  (2026-12-24 baseline: C(18)).
- The worst path (PASSIVE fail, TRUNCATE retries, interrupted during backoff) reads in one
  screen without nested try blocks (verified by inspection).
- `tests/agent/test_wal_checkpoint_manager.py` passes with no edits to existing
  expectations.
- ruff and mypy clean; full validation sequence per `rules/toolchain.md`.

## Testing Expectations
- Characterization: read `tests/agent/test_wal_checkpoint_manager.py` first to confirm which
  paths it covers, then run it before and after unchanged as the baseline.
- Additive unit tests only if a phase-method boundary (e.g., interruption during backoff)
  lacks coverage after reading the suite.
- Manual verification: none.

## Documentation Impact
None expected: internal decomposition. The `_checkpoint_step` docstring contract ("the
connection never leaves this worker thread") must be preserved, and the new methods'
docstrings should restate the handle-passing rule.

## Out of Scope
- `_backup_step` / `backup_sync` (C(11), separate concern).
- Retry counts (`_MAX_TRUNCATE_ATTEMPTS`), backoff policy, and deadline semantics.
- Connection handling, `SQLiteHelper`, and the interrupt-handler mechanics.
- The `asyncio.to_thread` boundary in `checkpoint_sync`.

## Dependencies
N/A: none. Sibling check (2026-12-24, `uv run python tools/view_workitem.py list --dir all
--target wal_checkpoint_manager.py`): only archived implementation procedures reference the
file; `issues/` and `plans/` contain no open item targeting it.

## Unresolved Questions
- Whether the phase methods return outcome objects or `(bool, error-entry)` tuples:
  implementation choice; both satisfy the acceptance criteria.

## AI Implementation Instruction
Keep the change minimal and confined to `scripts/agent/wal_checkpoint_manager.py` plus
additive tests. Preserve every result value, error tuple, log line, and the
connection-thread contract exactly. If an existing test expectation would need editing, stop
and report rather than editing it — that would indicate a behavior change, which is out of
scope. Do not implement out-of-scope items.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-105215
- **Related target files**: scripts/agent/wal_checkpoint_manager.py, tests/agent/test_wal_checkpoint_manager.py