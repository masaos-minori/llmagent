# Give the workflow status-vocabulary guard one implementation

## Priority
Medium

## Summary
`update_task_status()`, `finish_attempt()`, and `finalize_tool_call()` each open with the same four-line guard: membership test against a `models.py` frozenset, then `raise ValueError(f"invalid <table>.<column> {value!r} (allowed: {sorted(...)})")`. The guard body and message shape exist three times, and the tests already pin the same three vocabularies to the DDL `CHECK` constraints. Extract one vocabulary-check helper so the message contract has one owner while each writer keeps its own vocabulary and its own UPDATE.

## Background
- `scripts/agent/workflow/task_ops.py:118-121`: `if status not in TASK_STATUSES: raise ValueError(f"invalid tasks.status {status!r} (allowed: {sorted(TASK_STATUSES)})")`, then `UPDATE tasks SET status=?, updated_at=? WHERE task_id=?` with `_now()` and an optional `db.commit()` (`commit: bool = True`, used with `commit=False` by the recovery path).
- `scripts/agent/workflow/attempt_ops.py:53-62`: identical shape against `ATTEMPT_STATUSES` with the label `attempts.status`, then `UPDATE attempts SET status=?, ended_at=?, error_msg=?, error_kind=?, error_detail=? WHERE attempt_id=?` and `db.commit()`.
- `scripts/agent/workflow/tool_call_state_ops.py:113-121`: identical shape against `TOOL_CALL_STATES` with the label `tool_call_state.state`, then `UPDATE tool_call_state SET state=?, updated_at=? WHERE idempotency_key=?` using `time.time()` and `db.commit()`.
- `rg "invalid " scripts/agent/workflow` returns exactly these three matches; the message template is byte-identical apart from the column label and the vocabulary name. `tests/agent/workflow/test_workflow_status_vocabulary.py` asserts it per table (`match="invalid tasks.status 'done'"` at lines 115 and 189, `invalid attempts.status` at 128, `invalid tool_call_state.state` at 145), so the message contract is already pinned for all three tables.
- A fourth membership test on the same vocabulary exists but is not a guard: `tool_call_state_ops.py:196` (`if value not in TOOL_CALL_STATES: return "outcome_unknown"`) normalizes a resolver answer and does not raise.
- The vocabularies themselves are already single-sourced: `scripts/agent/workflow/models.py` declares `TASK_STATUSES`, `ATTEMPT_STATUSES`, `TOOL_CALL_STATES` with the comment "mirroring the CHECK constraints in the DDL (db/schema_sql.py) ... The writers in task_ops, attempt_ops, and tool_call_state_ops validate against these before writing; tests/db/test_create_schema.py pins the DDL to these sets". `scripts/db/schema_sql.py:202,213,253` carry the matching `CHECK (status IN ...)` / `CHECK (state IN ...)` clauses.
- The `updated_at` types differ per table on purpose: `tasks.updated_at` and `attempts.ended_at` are ISO strings from `shared.json_utils.now_iso`, while `tool_call_state.updated_at` is a REAL written with `time.time()`.
(Explicit in code, Confidence: High.)

## Problem
The guard is the second line of defense after the SQL `CHECK`, and it is the layer that produces the operator-facing message. A change to the message contract - naming the offending table differently, sorting versus listing in vocabulary order, or switching from `ValueError` to a typed error so callers can distinguish "invalid status" from a genuine `ValueError` in the SQL layer - has to be applied in three files, and history shows this path has repeatedly needed such changes (`wfaudit005` introduced the guards, `turn003` and `wfreview007` fixed status semantics on the same columns).
Three copies also invite drift in what the guard covers: today only `update_task_status` has a `commit=` flag, and only `finalize_tool_call` documents that intermediate dispatch states pass the same gate as terminal ones. Nothing forces the fourth writer added next month to copy the guard at all.

## Reason for Change
`wfaudit005` established the rule "declare the vocabulary, validate before writing". This issue finishes that rule by removing the duplication the fix itself created, so the vocabulary has one declaration site (`models.py`) and the validation has one implementation site.

## Implementation Intent
Add one private helper next to the vocabularies it validates, for example in `scripts/agent/workflow/models.py`:

```
def require_vocabulary(value: str, column: str, allowed: frozenset[str]) -> str:
    """Return value, or raise ValueError naming the column and the allowed set."""
```

Keep the message text exactly `invalid {column} {value!r} (allowed: {sorted(allowed)})` so no log-scanning or test assertion changes. Each writer calls it with its own column label and frozenset and keeps its own UPDATE, timestamp source, and commit behavior. Do not unify the timestamp types and do not merge the three writers into one generic function: the tables have different columns, different `updated_at` types, and one of them needs `commit=False`.

## Target Files or Areas
- `scripts/agent/workflow/models.py` (helper owner)
- `scripts/agent/workflow/task_ops.py`
- `scripts/agent/workflow/attempt_ops.py`
- `scripts/agent/workflow/tool_call_state_ops.py`
- `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/db/test_create_schema.py`

## Required Changes
- Add the helper beside the three frozensets in `models.py`.
- Replace the three inline guard blocks with helper calls that pass the same column labels.
- Keep the three writers' UPDATE statements, timestamp sources, and commit behavior unchanged.
- State in the `models.py` comment which helper enforces the vocabularies, so the DDL-mirroring note stays traceable.

## Constraints
- Error type stays `ValueError` and the message text stays byte-identical: `tests/agent/workflow/test_workflow_status_vocabulary.py` asserts the current message shape, and adapters/recovery code catch `ValueError` from these writers.
- Per-table vocabularies stay per-table; the helper must not accept a merged vocabulary.
- `update_task_status(..., commit=False)` semantics inside the recovery transaction (`state_store.recover_stale_attempts()`, `wfaudit007`) must not change.
- No DDL change here: the `CHECK` constraints and their pinning test are already correct.
- Sequence with `issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md`, which may move `attempt_ops.py`'s contents; either order is safe if the guard replacement is applied to the surviving file.

## Acceptance Criteria
- `rg "not in TASK_STATUSES|not in ATTEMPT_STATUSES|not in TOOL_CALL_STATES" scripts/agent/workflow` returns exactly one match - the read-side fallback `if value not in TOOL_CALL_STATES: return "outcome_unknown"` in `tool_call_state_ops._resolved_target()` (line 196, verified 2026-12-16), which is a resolver-answer classifier, not a write guard, and must stay unchanged - and the write-guard membership test exists once, in the helper. (The first draft required zero matches, which that fallback would have failed.)
- `rg "invalid " scripts/agent/workflow` returns the helper only.
- The three writers still reject an out-of-vocabulary value with the same message, and `tests/agent/workflow/test_workflow_status_vocabulary.py` passes unmodified.
- Recovery-path behavior is unchanged: `tests/agent/workflow/test_stale_recovery_lease.py` and `tests/agent/workflow/test_workflow_state_store.py` stay green.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_workflow_status_vocabulary.py tests/db/test_create_schema.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/db`.
- Mutation check: make the helper skip the membership test and confirm the vocabulary tests fail for all three tables.
- `uv run mypy scripts/agent/workflow` (the helper must be typed with `frozenset[str]`, not `Any`) and `uv run ruff check scripts/agent/workflow`.

## Documentation Impact
No narrative doc states the guard's message format today, so no prose update is required if the message stays identical. Add one sentence to the `models.py` module docstring naming the enforcing helper. If the message text is changed instead, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` (status transitions section) must be checked for quoted wording.

## Out of Scope
- Adding status transitions or a state-machine validator (`wfaudit005` and `wfaudit007` are resolved).
- Merging the three writers into one generic UPDATE helper.
- Changing `updated_at` types or the `commit=` flag surface.
- DDL `CHECK` changes.

## Dependencies
- Builds on `issues/done/20261107-203218_wfaudit005_unvalidated-status-writes.md` (resolved: introduced the three guards this issue deduplicates).
- Sequence with `issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md` on `attempt_ops.py`.

## Unresolved Questions
- Needs confirmation: whether the guard should stay a plain `ValueError` or move to a dedicated `agent.workflow` error type so callers can distinguish vocabulary rejection from other `ValueError`s. No caller distinguishes them today; changing the type would touch the engine's `except` blocks and is out of scope until confirmed.

## AI Implementation Instruction
Add one helper next to the frozensets, replace three inline guards with calls that pass the same labels and sets, and keep every message byte-identical. Write the "message unchanged" assertion test first if one does not already exist for all three tables.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135103
- **Related target files**: `scripts/agent/workflow/models.py`, `scripts/agent/workflow/task_ops.py`, `scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/tool_call_state_ops.py`, `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/db/test_create_schema.py`
