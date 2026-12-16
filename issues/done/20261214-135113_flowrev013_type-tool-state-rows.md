# Type `tool_call_state` row mapping like the task rows

## Priority
Low

## Summary
`_row_to_state(r: object)` is the only row mapper in the workflow package that types its input as `object` and needs a `# type: ignore[call-overload]` to convert it, while the sibling `_row_to_task(r: sqlite3.Row)` performs the same `dict(r)` conversion with no suppression. Align the two, and record the root cause: `SQLiteHelper.fetchall()` is declared `-> list[Any]`, so every row mapper re-asserts the row type locally.

## Background
- `scripts/agent/workflow/tool_call_state_ops.py:55-56`: `def _row_to_state(r: object) -> ToolCallState:` followed by `row = dict(r)  # type: ignore[call-overload]  # — r is a sqlite3.Row at runtime; the parameter is typed object`. It is called at `tool_call_state_ops.py:136` (`[_row_to_state(r) for r in rows]`) and `:296` (`_row_to_state(row[0])`).
- `scripts/agent/workflow/task_ops.py:130-131`: `def _row_to_task(r: sqlite3.Row) -> TaskRecord:` with a plain `row = dict(r)` and no suppression, called at `task_ops.py:151`. Both modules read through the same helper object.
- `rg "type: ignore" scripts/agent/workflow` returns exactly one match: `tool_call_state_ops.py:56`. The workflow package otherwise passes mypy without suppressions.
- Root cause: `scripts/db/helper.py:593-597` declares `def fetchall(self, sql: str, params: dict[str, Any] | tuple[Any, ...] = ()) -> list[Any]:`. `scripts/db/store_impl.py:26` shows the same local workaround one layer down (`def _row_to_document(r: Any) -> DocumentRow:`).
- Repository suppression policy: `rules/coding.md:42` ("Every `# noqa`, `# type: ignore`, and `# nosec` requires an inline justification") and `:51` (`rg '# type: ignore' scripts/ | grep -v '\[.*—'` detects ignores without an error code or justification). `rules/coding.md:107` records that `warn_unused_ignores = true` is set and that unused-ignore judgments must use the CI invocation `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`.
- The existing ignore's own comment states the mismatch it papers over: the parameter is typed `object` although the value is always a `sqlite3.Row`. `pyproject.toml`'s `warn_unused_ignores` means the suppression is load-bearing (removing it without fixing the parameter type produces a mypy error), which is exactly the situation the repository's suppression governance is meant to reduce.
(Explicit in code, Confidence: High.)

## Problem
The two mappers in the same package make the same claim about the same data - "the value handed to me is a database row" - and one of them states it in the type system while the other states it in a comment attached to a suppression. That asymmetry has a maintenance cost: the `object`-typed mapper accepts anything at its call sites, so `tool_call_state_ops.py:136,296` could pass a dict, a tuple, or None and mypy would stay silent, while the equivalent mistake at `task_ops.py:151` is reported.

It also leaves the package's only suppression in place for a reason that is fixable. `warn_unused_ignores` is on, so the ignore is verified to be necessary - but it is necessary only because of the chosen parameter type, not because of any real limitation in the typeshed `sqlite3.Row` mapping (proven by `task_ops.py` doing the identical conversion with no ignore).

## Reason for Change
`SQLiteHelper.fetchall()` returning `list[Any]` is a wider change touching the db package and every caller, so it is not proposed here. Fixing the local mapper is a one-line change that removes a suppression and makes the two workflow mappers consistent, and it documents the remaining root cause for whoever decides to fix `fetchall()`.

## Implementation Intent
Change `_row_to_state(r: object)` to `_row_to_state(r: sqlite3.Row)`, delete the `# type: ignore[call-overload]`, and keep the `dict(r)` conversion and every field assignment identical - matching `task_ops._row_to_task` exactly in style. Import `sqlite3` in `tool_call_state_ops.py` (the module currently imports `logging`, `time`, `dataclasses`, `typing`, and `db.helper.SQLiteHelper`).

Then state the root cause once, in the `db/helper.py` docstring or the `SQLiteHelper` reference doc, so the next numeric/row typing change has the traced reason instead of discovering it again.

## Target Files or Areas
- `scripts/agent/workflow/tool_call_state_ops.py` (lines 12-17 imports, 55-68, call sites 136, 296)
- `scripts/agent/workflow/task_ops.py` (reference for the target style; ideally unchanged)
- `scripts/db/helper.py` (docstring note only; signature change out of scope)

## Required Changes
- Retype the parameter to `sqlite3.Row` and add the `sqlite3` import.
- Delete the `# type: ignore[call-overload]` comment.
- Add a short note at `db/helper.py:597` (docstring) that row consumers are responsible for narrowing the `list[Any]` result, so `fetchall()`'s `Any` is a documented boundary rather than an accident.

## Constraints
- No behavior change: same fields, same `float(...)` coercions for `created_at`/`updated_at` (the module docstring records that these columns are REAL epoch seconds, unlike the ISO TEXT columns of the older workflow tables), same returned `ToolCallState`.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/` (the CI invocation per `rules/coding.md:107`) must pass and must not report the removed ignore as needed elsewhere; no new suppression may be introduced in exchange.
- Call sites `tool_call_state_ops.py:136,296` pass values from `db.fetchall()`/`db.fetchone()` (`list[Any]` / `Any`), so they remain assignable to `sqlite3.Row` without a cast; if mypy demands otherwise, record why rather than suppressing.
- `rules/coding.md:42` suppression governance: this issue removes a suppression, so no new justification comment is required; if any other module needs one, follow the Step 4 justification format.
- Do not change `SQLiteHelper.fetchall()`'s or `fetchone()`'s signature in this issue (it ripples into `db/` consumers such as `store_impl.py:26` and the rag layer).

## Acceptance Criteria
- `rg "type: ignore" scripts/agent/workflow` returns no match.
- `_row_to_state` and `_row_to_task` have the same parameter style (`sqlite3.Row`) and neither needs a suppression.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/` passes with the same ignore inventory or fewer.
- `tests/agent/workflow/test_workflow_state_store.py` and `tests/agent/workflow/test_workflow_engine.py` pass unmodified.

## Testing Expectations
- Run `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_workflow_engine.py tests/agent/test_mcp_call_recovery.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- Mutation check: pass a plain `dict` into `_row_to_state()` in a scratch call and confirm mypy now reports it (proving the tightened parameter is enforced).
- `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow`, then the CI mypy invocation quoted in the constraints.

## Documentation Impact
No narrative doc names `_row_to_state()` today (`rg` over `docs/` found only `_classify_running_attempts()` in the workflow chapter), so no prose change is expected. If `docs/41_db/` documents `SQLiteHelper.fetchall()`'s return type, add one sentence recording that callers narrow `list[Any]` themselves and that `fetchall`'s typing is a known boundary. Run the docs gates listed in `rules/tool-gates.md` only if a `docs/` file is actually edited.

## Out of Scope
- Changing `SQLiteHelper.fetchall()`/`fetchone()` return types, or `db/store_impl.py::_row_to_document`'s `Any` parameter.
- The `pending_tool_calls` deletion (`issues/20261214-135108_flowrev008_delete-test-only-query.md`), which edits the same file.
- The no-auto-retry filter dedup (`issues/20261214-135106_flowrev006_no-retry-rule-once.md`).
- Adding row-level runtime validation (the mappers' `row["key"]` indexing stays as is).

## Dependencies
- Sequence with `issues/20261214-135108_flowrev008_delete-test-only-query.md` and `issues/20261214-135106_flowrev006_no-retry-rule-once.md`: all three touch `tool_call_state_ops.py`. Land one at a time.
- Provides the traced root cause for a future `SQLiteHelper` typing issue; file that separately if the owner wants it.

## Unresolved Questions
- Resolved for this issue (2026-12-16): `SQLiteHelper.open(..., row_factory: bool)` sets `conn.row_factory = sqlite3.Row` only when the flag is true (`scripts/db/helper.py:367-383,396,412`), and the workflow store always opens with `self._db.open(write_mode=True, row_factory=True)` (`scripts/agent/workflow/state_store.py:62`). So every row `tool_call_state_ops` maps is a `sqlite3.Row` at runtime and the `sqlite3.Row` parameter type is accurate for this store. Whether `fetchall()` should be narrower stays out of scope.
- Needs confirmation: whether the repository wants `sqlite3` imported into workflow modules (currently only `task_ops.py` imports it) or prefers a shared row type alias in `db/`.

## AI Implementation Instruction
Make the two mappers identical in style, delete the suppression, and verify with the CI mypy invocation rather than a plain mypy run. If mypy rejects the call sites, stop and report the reason instead of adding a new ignore.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135113
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/agent/workflow/task_ops.py`, `scripts/db/helper.py`
