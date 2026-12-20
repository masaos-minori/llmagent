# Gate write statements issued through SQLiteHelper.fetchall

## Priority
Medium

## Summary

`SQLiteHelper.fetchall` executes arbitrary SQL without consulting the write gate or the statement classifier, so a write statement issued through it during `closing` or `closed` is neither refused nor counted, and a later authorized `commit()` can make it durable — while every other statement entry point in the helper is gated.

## Background

`scripts/db/helper.py`: `execute` and `executemany` call `_ensure_statement_allowed(operation, sql)`, which consults `write_gate.is_write_statement` before any work; `executescript` is always gated; `commit` is gated when `conn.in_transaction` is true; `checkpoint`, `vacuum`, `_begin_transaction` and `open(write_mode=True)` are gated. `fetchall`'s body is `conn = self._require_conn(); return conn.execute(sql, params).fetchall()` with no classification. A reproduction (throwaway script, scratch database, `/tmp/opencode/dbreview_probe.py`): after `get_write_gate().close_now()`, `helper.execute("DELETE ...")` raised `WriteGateClosed` and `refused_count` went 0 to 1, while `helper.fetchall("DELETE ... RETURNING id, v")` returned the rows, left `conn.in_transaction` True, and left `refused_count` unchanged; a later `with gate.authorize("settle"): helper.commit()` persisted the deletion. `rg` for `fetchall(` carrying `INSERT|UPDATE|DELETE` in `scripts/` finds no call site, so the defect is latent: the assumption that `fetchall` only receives reads is nowhere enforced — no code check, no test, no lint rule.

## Problem

The bounded-shutdown contract counts every refused write so the shutdown report can show what was suppressed. A write through `fetchall` escapes both the refusal and the count, and its transaction survives into the settle step, where an authorized commit persists it after the write window is supposed to be closed.

## Reason for Change

`plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` built the gate so that shutdown-bound writes cannot slip past it uncounted; `implementations/done/20261125-000005_03_scripts_db_helper.py.md` step 5 listed `fetchall` among "read paths ... gain no check (REQ-006, REQ-008)" on the assumption its callers only read. That assumption needs enforcement, not restatement.

## Implementation Intent

Call `self._ensure_statement_allowed("fetchall", sql)` at the top of `fetchall`, mirroring `execute`: reads stay ungated (the classifier is write-only), so the documented "Reads are never gated" behavior is unchanged. Add regression tests in `tests/db/test_sqlite_helper.py` or `tests/db/test_write_gate.py` that a write issued via `fetchall` raises `WriteGateClosed` and increments `refused_count` in both the `closing` and `closed` states, and that `test_fetchall_succeeds_when_closed`'s read assertion stays green.

## Target Files or Areas

- `scripts/db/helper.py` (`fetchall`)
- `tests/db/test_write_gate.py` (gate-state tests, `test_fetchall_succeeds_when_closed`)
- `tests/db/test_sqlite_helper.py`
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` (the gated-entry-point sentence in section 4)

## Required Changes

- A `DELETE`/`INSERT`/`UPDATE` passed to `fetchall` is refused and counted whenever `execute` would refuse it.
- Tests pin refusal and counting in both shutdown states, and pin that a read through `fetchall` still succeeds when the gate is closed.
- `db_01` section 4's entry-point enumeration names `fetchall` on a write statement.

## Constraints

- Reads must remain ungated in every gate state (REQ-006, REQ-008 unchanged); the existing read-state test must not weaken.
- No exception is caught inside the helper: `WriteGateClosed` propagates, as for the other statement entry points.
- Statements the classifier cannot resolve stay fail-closed (refused), consistent with `is_write_statement`'s documented posture.

## Acceptance Criteria

- The reproduction case: the `fetchall` write raises `WriteGateClosed`, `refused_count` increments, and nothing is committed.
- `tests/db/test_write_gate.py` and `tests/db/test_sqlite_helper.py` are green, including the existing read-succeeds-when-closed test.

## Testing Expectations

Targeted pytest on `tests/db/test_write_gate.py` and `tests/db/test_sqlite_helper.py`. No full-suite run.

## Documentation Impact

`db_01` section 4's "Every write entry point ... consults the write gate" sentence gains `fetchall` on a write statement; section 4d's "Reads are never gated" statement remains true and unchanged.

## Out of Scope

- `fetchall`'s `list[Any]` result boundary (`implementations/done/20261217-192508_02_scripts_db_helper.py.md`, landed).
- Gate state-machine design and the authorization context in `scripts/db/write_gate.py`.
- Whether `health_check` or `interrupt_when` need classification — they issue no caller-supplied statement.

## Dependencies

- `implementations/done/20261125-000005_03_scripts_db_helper.py.md` (cliplc004, landed) — the procedure whose step 5 left `fetchall` ungated; this issue reverses that scoping line and needs the owner's confirmation recorded below.
- `plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` (landed; its status line is still `Completed; In Progress`) — the shutdown contract the counted-refusal serves.

## Unresolved Questions

- Gating `fetchall` reverses an explicit scoping decision in the landed procedure. The change is compatible with REQ-006/REQ-008 because reads stay ungated, but it should be confirmed as intended before implementation (`Needs confirmation`, owner decision).

## AI Implementation Instruction

One guard call plus tests and one doc sentence; do not change the classifier's read/write rules.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-055129
- **Related target files**: `scripts/db/helper.py`, `tests/db/test_write_gate.py`
