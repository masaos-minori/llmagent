## Goal
- Type the row mapper with `sqlite3.Row` and delete the package's only `type: ignore` (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `import sqlite3`, the parameter annotation of the row mapper and its ignore comment. The body, the field mapping, the `float(...)` coercions and every call site stay.

## Assumptions
- Execution order across this Plan's procedures: 01 then 02; one commit. The flowrev008 and flowrev006 procedures land before this one (other regions of the same module; the call-site count of the row mapper drops when the flowrev008 deletion lands, which does not matter for the annotation); the flowrev019 Plan follows this one.
- Step 3a re-run at HEAD: the mapper still takes `object` with the suppression comment, it is still the only `type: ignore` under `scripts/agent/workflow`, and `fetchall()` still returns `list[Any]`. Overlap judgments (Step 2): flowrev006, 008 and 019 edit other functions of the same module; compatible, locate by content.


## Design decisions
- `sqlite3.Row` is accurate at runtime because the store opens its connection with the row factory on; the sibling mapper in `task_ops.py` already does this without a suppression.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/tool_call_state_ops.py`

### Procedure
1. Add `import sqlite3` in the stdlib group. 2. Change the annotation. 3. Delete the comment. 4. Run mypy.

### Method
- `import sqlite3` between `import logging` and `import time`; `def _row_to_state(r: sqlite3.Row) -> ToolCallState:`; `row = dict(r)` with no comment.

### Details
- A dict passed to the mapper is now rejected by mypy `[arg-type]`; the three (two after flowrev008) call sites pass
  `Any` rows and type-check without a cast.

#### Findings

- Executed: `import sqlite3` added between `import logging` and `import time`; `def _row_to_state(r: sqlite3.Row)`; the
  `# type: ignore[call-overload]` comment deleted. `rg "type: ignore" scripts/agent/workflow` returns nothing.
- The unverified assumption in this procedure was proven empirically before the change was accepted: with the annotation
  changed, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/` reports no issues in 719 source files,
  so `dict(r)` is accepted for `r: sqlite3.Row` in the installed typeshed. The concern that typeshed's `Row` iterates
  keys rather than pairs did not materialize, and the sibling `task_ops.py:127` uses the same shape with no suppression.
- Call sites after flowrev008: line 283 (`map(_row_to_state, rows)` in `reconstruct_replay_directives()`) and line 293
  (`_row_to_state(row[0])` in `get_tool_call_state()`), both fed by `fetchall()`'s `list[Any]`, so no cast is needed.
- Validation: `uv run pytest tests/agent/workflow tests/db/test_sqlite_helper.py -q` 309 passed; ruff clean on
  `scripts/agent/workflow scripts/db`; `tools/check_docstrings.py` OK.
- Batch F full validation sequence (`uv run python tools/run_validation_gates.py --full --base origin/master`): every
  gate passes, including the filtered full pytest run, `diff-cover` at 100% on the 10 changed `scripts/` lines,
  `pre-commit`, `check_workitem_structure.py --archived-status`, `check_docs_structure.py` link reachability, and
  `generate_reference_table.py --check` with no drift.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow tests/db/test_sqlite_helper.py -q`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools/`; `uv run ruff check scripts/agent/workflow scripts/db`; `rg "type: ignore" scripts/agent/workflow`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The mapper is typed, no `type: ignore` remains in the package and mypy is clean (`REQ-001`, `REQ-002`).

## Out of Scope
- `fetchall()`'s signature; the store-implementation mapper in the db layer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and retype the mapper, delete the ignore | Completed | 20261218-170350 | 20261218-170350 | Import added between logging and time; annotation changed to sqlite3.Row; the package's only type: ignore deleted. |
| 2 | Run mypy, the workflow tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-170350 | 20261218-170350 | mypy clean in 719 files, so dict(r) is accepted for sqlite3.Row (assumption proven); rg type: ignore empty; tests/agent/workflow + tests/db/test_sqlite_helper.py 309 passed. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261214-135113_flowrev013_type-tool-state-rows.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-204945_flowrev013_type-tool-state-rows.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192508
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`
