## Goal
- Type `_row_to_state` in `scripts/agent/workflow/tool_call_state_ops.py` with the same `sqlite3.Row` parameter as `_row_to_task`, delete the package's only `# type: ignore`, and record in the `SQLiteHelper.fetchall()` docstring that the `list[Any]` result is a documented boundary row consumers narrow themselves.

## Priority
Low

## Scope
- **In-Scope**: Change the `_row_to_state` parameter from `object` to `sqlite3.Row`; add `import sqlite3`; delete the `# type: ignore[call-overload]` comment; add one docstring sentence to `SQLiteHelper.fetchall()` stating the boundary.
- **Out-of-Scope**: Changing the signature or return type of `SQLiteHelper.fetchall()` or `fetchone()`; `db/store_impl.py::_row_to_document` and its `Any` parameter; the `pending_tool_calls` deletion; the no-auto-retry filter dedup; row-level runtime validation (the `row["key"]` indexing stays); a shared row type alias in `db/`; any `docs/` edit.
- **Dependencies**: Sibling issues that also edit `tool_call_state_ops.py` (flowrev008 delete-test-only-query, flowrev006 no-retry-rule-once) have Plans that touch different regions of the file: they are a compatible overlap, not an ordering dependency, and land one at a time (see Assumptions). The sibling issue flowrev019 (avoid-stale-scan-requery, no Plan yet) also edits `tool_call_state_ops.py` and must land after this one; it is named by id only.

## Background
- `tool_call_state_ops.py:55-56`: `def _row_to_state(r: object) -> ToolCallState:` followed by `row = dict(r)  # type: ignore[call-overload]  # — r is a sqlite3.Row at runtime; the parameter is typed object`. It is the only `# type: ignore` in `scripts/agent/workflow` (`rg "type: ignore" scripts/agent/workflow` returns exactly that line).
- `scripts/agent/workflow/task_ops.py:130-131`: `def _row_to_task(r: sqlite3.Row) -> TaskRecord:` with a plain `row = dict(r)` and no suppression; `task_ops.py` imports `sqlite3` at line 5.
- Root cause: `scripts/db/helper.py:593-598` declares `SQLiteHelper.fetchall(...) -> list[Any]`, so each row mapper re-asserts the row type locally; `scripts/db/store_impl.py:26` has the same workaround one layer down (`_row_to_document(r: Any)`).
- `_row_to_state` has three call sites, not two as the Issue says (corrected by Step 3): `tool_call_state_ops.py:136` (`[_row_to_state(r) for r in rows]` in `pending_tool_calls`), `:286` (`map(_row_to_state, rows)` in `reconstruct_replay_directives`) and `:296` (`_row_to_state(row[0])` in `get_tool_call_state`). All pass values from `db.fetchall()`, typed `Any`.
- Resolved in the Issue (verified 2026-12-16 and re-checked here): `StateStore` opens with `self._db.open(write_mode=True, row_factory=True)` (`scripts/agent/workflow/state_store.py:62`), so every row is a `sqlite3.Row` at runtime and the `sqlite3.Row` type is accurate.
- Suppression policy: `rules/coding.md` "Suppression governance" requires a justification on every `# type: ignore`; `pyproject.toml` sets `warn_unused_ignores = true` and mypy `files = ["scripts/", "tests/eventbus", "tools"]`. After this change `scripts/` holds one `# type: ignore` (`scripts/rag/repository.py:56`) instead of two.

## Problem
Two row mappers in one package state the same claim ("the value is a database row") differently: `_row_to_task` in the type system, `_row_to_state` in a comment attached to a suppression. The `object`-typed mapper accepts anything at its three call sites, so a wrong argument (a dict, a tuple, None) would not be reported by mypy. The suppression exists only because of the chosen parameter type, not because of a typeshed limitation, as `task_ops.py` shows.

## Reason for Change
Changing `fetchall()`'s return type ripples into every `db/` consumer and the rag layer, so it is not proposed. Fixing the local mapper is a small change that removes the suppression and makes the two mappers consistent; the one-sentence docstring records the remaining root cause for whoever decides to fix `fetchall()` later.

## Implementation Intent
Retype the parameter to `sqlite3.Row`, delete the ignore comment, keep `dict(r)` and every field assignment identical (including the `float(...)` coercions of `created_at`/`updated_at`), and add `import sqlite3` in the stdlib import group. Then add one sentence to the `fetchall()` docstring saying that the result is `list[Any]` by design and the caller narrows each row (for example to `sqlite3.Row` when the connection was opened with `row_factory=True`).

## Requirements
- `REQ-001`: In `scripts/agent/workflow/tool_call_state_ops.py`, `_row_to_state` takes `r: sqlite3.Row` (with `import sqlite3` added) and its `# type: ignore[call-overload]` comment is deleted; the body, field mapping and `float(...)` coercions are unchanged.
- `REQ-002`: No behavior change and no new suppression: the CI mypy invocation `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/` passes, the three call sites (`:136`, `:286`, `:296`) type-check without a cast, and the existing workflow tests pass unmodified.
- `REQ-003`: The `SQLiteHelper.fetchall()` docstring in `scripts/db/helper.py` states that the `list[Any]` result is a documented boundary that row consumers narrow themselves; the signature is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | Add `import sqlite3` between `import logging` and `import time`; change `_row_to_state(r: object)` to `_row_to_state(r: sqlite3.Row)`; delete the `# type: ignore[call-overload]  # — ...` comment on the `row = dict(r)` line; leave the call sites at lines 136, 286 and 296 untouched | The only suppression in the workflow package exists solely because the parameter is typed `object`; the sibling mapper needs none | REQ-001, REQ-002, AC-1, AC-2, AC-3, AC-4 | `_row_to_state` def at line 55 and the ignore at line 56; call sites at lines 136, 286, 296; imports at lines 12-19 (`logging`, `time`, `dataclasses`, `typing`, `db.helper`, `shared.write_outcome`, `agent.workflow.models`); `rg "type: ignore" scripts/agent/workflow` returns only line 56; scratch copy outside the repo with the three edits passes `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/` ("Success: no issues found in 730 source files") and a scratch call `_row_to_state({"a": 1})` is rejected with `[arg-type]`; `warn_unused_ignores = true` at `pyproject.toml:132`; file is 12540 B against the 32768 B gate; radon `_row_to_state` A (1); vulture and bandit report nothing for the file (checked in Step 3) | `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/test_mcp_call_recovery.py` | Verified |
| `scripts/db/helper.py` | Add one sentence to the `fetchall()` docstring (def at line 593, one-line docstring at line 598) stating that the `list[Any]` result is a documented boundary and the caller narrows each row (for example to `sqlite3.Row` when opened with `row_factory=True`); do not change the signature or `fetchone`-style behavior | Records the traced root cause once, where the `Any` originates | REQ-003, AC-5 | `fetchall` at lines 593-599 returns `conn.execute(sql, params).fetchall()` typed `list[Any]`; `SQLiteHelper.open(..., row_factory: bool)` sets `sqlite3.Row` only when true (`state_store.py:62` passes `True`); `rg "return all result rows"` finds the sentence only in this file, and no `docs/` or `registry/manifests` file mentions `fetchall`, so no generated block changes; `fetchone` is not a method of `SQLiteHelper` (the Issue's `fetchone()` references are about the sqlite3 cursor); file is 24803 B against the 32768 B gate (checked in Step 3) | `tests/db/test_sqlite_helper.py` (unmodified; the docstring change is non-executable) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/task_ops.py` | Style reference: `_row_to_task(r: sqlite3.Row)` at lines 130-131 with a plain `dict(r)` and `import sqlite3` at line 5 | `REQ-001` |
| `scripts/agent/workflow/state_store.py` | Proves every row is a `sqlite3.Row`: `open(write_mode=True, row_factory=True)` at line 62 | `REQ-001`, `REQ-003` |
| `scripts/db/store_impl.py` | Shows the same local workaround one layer down (`_row_to_document(r: Any)` at line 26); stays unchanged | `REQ-003` |
| `rules/coding.md` | Suppression governance and the CI mypy invocation | `REQ-002` |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg "type: ignore" scripts/agent/workflow` returns no match.
- `AC-2` (REQ-001): `_row_to_state` and `_row_to_task` both take `sqlite3.Row`; neither needs a suppression.
- `AC-3` (REQ-002): `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/` passes with one fewer `# type: ignore` in `scripts/` and no new suppression anywhere.
- `AC-4` (REQ-002): `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_workflow_engine.py` and `tests/agent/test_mcp_call_recovery.py` pass unmodified.
- `AC-5` (REQ-003): the `fetchall()` docstring in `scripts/db/helper.py` contains the boundary sentence and its signature `-> list[Any]` is unchanged.

## Tests
- No test file is added or edited. REQ-002: run `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_workflow_engine.py tests/agent/test_mcp_call_recovery.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent`.
- REQ-001 mutation check (scratch, not committed): a scratch module calling `_row_to_state({"a": 1})` must be rejected by mypy with `[arg-type]`; delete the scratch file afterwards.
- REQ-003: `uv run ruff check scripts/db/helper.py` and the mypy run above (docstring-only change).

## Documentation Impact
N/A: no narrative doc names `_row_to_state()` or `SQLiteHelper.fetchall()` (`rg` over `docs/` and `registry/manifests` finds neither), and the docstring sentence is not rendered into a generated block, so no `docs/` file changes for REQ-001 to REQ-003. The documentation gates are not required.

## Assumptions
- The Issue's open question about importing `sqlite3` into workflow modules defaults to: import it directly, as `task_ops.py` already does; a shared row alias in `db/` is out of scope. Falsifiable: if the owner wants a shared alias, REQ-001's import line changes.
- Row type: every row reaching `_row_to_state` is a `sqlite3.Row` because the only store opens with `row_factory=True` (`state_store.py:62`). Falsifiable: a caller that opens the workflow DB with `row_factory=False` would pass tuples and `dict(r)` would fail at runtime, as it already does today.
- Overlap judgment: the Plans for flowrev008 (delete `pending_tool_calls`, which removes the call site at line 136) and flowrev006 (rewrite `reconstruct_replay_directives`, which keeps `map(_row_to_state, rows)`) edit different regions of `tool_call_state_ops.py` from the lines this Plan edits (the import block and lines 55-56), so there is no textual or semantic conflict and no `Depends on` is needed. Line numbers in this Plan shift after either lands; the procedure phase must re-read the file. This Plan's change type-checks whichever call sites remain.
- flowrev019 (no Plan yet) edits `tool_call_state_ops.py` too and must land after this Plan; it is recorded in prose by id and not as a structured dependency because it has no Plan path yet.
- Post-freeze overlap finding (`cross-plan-target-overlap` on `tool_call_state_ops.py`, four Frozen Plans): judged compatible. The Plan for flowrev003 (single status write guard) edits `finalize_tool_call()` and the `agent.workflow.models` import line, a different region from this Plan's `import sqlite3` insertion and lines 55-56; it does not change `_row_to_state` or its call sites. Compatible with flowrev003, flowrev006 and flowrev008, so no `Depends on` is added; land them one at a time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None: the Issue's open questions are resolved (row factory) or defaulted (direct `sqlite3` import, see Assumptions) | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | Modify | Low: private helper with three in-module call sites; type annotation only | N/A | N/A | not applicable (rsynced) |
| `scripts/db/helper.py` | Modify | Low: docstring only; no signature or behavior change | N/A | N/A | not applicable (rsynced) |

## Design
- Path A (2 target files, no public or runtime interface change, no schema change). Classification confirmed after the consumer scan: `_row_to_state` is private to its module, so no external consumer is affected.
- Predictable fallout check: module size gate not reached (12540 B and 24803 B against 32768 B); no tool, inventory, pinned count or generated block references either change; the one remaining `scripts/` ignore (`scripts/rag/repository.py:56`) is unrelated and stays.
- The `sqlite3.Row` annotation is enforced only at the mapper boundary; `fetchall()` remains `list[Any]`, so call sites stay assignable without a cast (verified by the scratch mypy run).
- If mypy ever rejects a call site, stop and report instead of adding a suppression (Issue's instruction).

## Implementation steps
1. **Phase 1: Retype the row mapper**
   - [ ] Add `import sqlite3`, change `_row_to_state` to `r: sqlite3.Row` and delete the ignore comment (REQ-001, REQ-002; `scripts/agent/workflow/tool_call_state_ops.py`)
   - [ ] Run the targeted tests, then `uv run mypy scripts/agent/workflow`, `uv run ruff check scripts/agent/workflow` and the CI mypy invocation (REQ-002; `scripts/agent/workflow/tool_call_state_ops.py`)
2. **Phase 2: Record the root cause**
   - [ ] Add the boundary sentence to the `fetchall()` docstring without touching its signature (REQ-003; `scripts/db/helper.py`)
   - [ ] Run `uv run ruff check scripts/db/helper.py`, the CI mypy invocation, and `uv run pytest tests/agent` (REQ-003; `scripts/db/helper.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Confirm `rg "type: ignore" scripts/agent/workflow` is empty and run the diff-cover baseline sequence of `rules/toolchain.md` section 7 with `--fail-under=90` (the changed lines are an import and a signature, executed by the existing tests); hand off to `skills/deploy/SKILL.md` for the `scripts/` change, whose prerequisite is that the change is committed and pushed first, and whose execution is the user's decision (REQ-001, REQ-002, REQ-003; `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/db/helper.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | Unit: existing state-store, engine and recovery tests | `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/workflow/test_workflow_engine.py tests/agent/test_mcp_call_recovery.py`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent` | All pass unmodified |
| `scripts/agent/workflow/tool_call_state_ops.py` | Static: type check with the CI invocation | `uv run mypy scripts/agent/workflow` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/` | No issues; no new suppression |
| `scripts/agent/workflow/tool_call_state_ops.py` | Static: suppression and lint | `rg "type: ignore" scripts/agent/workflow`; `uv run ruff check scripts/agent/workflow` | No match; clean |
| `scripts/agent/workflow/tool_call_state_ops.py` | Mutation: scratch call with a dict | scratch module calling `_row_to_state({"a": 1})`, then `uv run mypy` on it | `[arg-type]` reported; scratch file removed |
| `scripts/db/helper.py` | Static: docstring-only change | `uv run ruff check scripts/db/helper.py`; CI mypy invocation | Clean |
| Both files | Coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | At or above 90 percent |

## Risks
- **Risk**: A call site passes a value mypy no longer accepts as `sqlite3.Row` → **Mitigation**: the scratch mypy run on the three current call sites passed because `fetchall()` returns `list[Any]`; if a later change alters that, stop and report rather than add a suppression.
- **Risk**: A future caller opens the workflow DB without `row_factory=True` and passes tuples → **Mitigation**: unchanged from today (`dict(r)` would already fail); the only store opens with `row_factory=True` (`state_store.py:62`).
- **Risk**: Concurrent edits from the other Plans touching `tool_call_state_ops.py` collide textually → **Mitigation**: the regions are disjoint; land the Plans one at a time and re-read line numbers before editing.
- **Risk**: The docstring sentence drifts from the `fetchall()` behavior → **Mitigation**: it states only the existing `list[Any]` contract; a future `fetchall()` typing issue updates it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retype `_row_to_state`, delete the ignore, run tests and type checks | Completed | — | 20261218-170351 |  |
| 2 | Add the boundary sentence to the `fetchall()` docstring and verify | Completed | — | 20261218-170351 |  |
| 3 | Final verification, diff-cover and deploy hand-off | In Progress | 20261218-170350 | — | Implementation and verification complete; deploy hand-off awaits owner confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-192508_01_scripts_agent_workflow_tool_call_state_ops.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261217-192508_02_scripts_db_helper.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135113_flowrev013_type-tool-state-rows.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-204945
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/db/helper.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (retype, delete ignore); `tool_call_state_ops.py:55-56` | `scripts/agent/workflow/tool_call_state_ops.py` | Phase 1 | AC-1, AC-2 | Targeted tests, mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Constraints (no behavior change, CI mypy, no new suppression) | `scripts/agent/workflow/tool_call_state_ops.py` | Phase 1, Phase 3 | AC-3, AC-4 | CI mypy invocation, workflow and agent pytest runs | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (docstring note); `db/helper.py:593-599` | `scripts/db/helper.py` | Phase 2 | AC-5 | ruff and CI mypy run | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-192508 -->
