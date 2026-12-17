## Goal
- Remove the false cycle claim by moving the loader import to module level, or replace the comment with the measured reason if the move breaks something (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the function-local import block and its comment at the top of `check_workflow_definition()`. The deferred `db.schema_sql` import, the exception tuple, both `RuntimeError` messages, `check_workflow_schema()` and `SchemaCheckResult` stay unchanged.

## Assumptions
- Overlap judgments (Step 2): no other Frozen Plan targets this file. Step 3a re-run at HEAD: the comment `lazy to avoid circular import` and the function-local import are unchanged, `rg` finds no `agent.services` or `agent.orchestrator` import in `scripts/agent/workflow`, and the import closure of `agent.workflow.workflow_loader` holds no `agent.services` module (re-measured).
- Owner decision recorded as recommendation taken: outcome 1 (module-level import, comment deleted) when the measurement is green, outcome 2 (verified-reason comment) otherwise; outcome 3 (silence) is not taken.
- Module-level import evaluates `WORKFLOWS_DIR` at first import of this module instead of first call; the sole production importer already loads the orchestrator (hence the loader) first, and the tests pass `workflows_dir=tmp_path`.

- Memo3 adversarial revalidation at HEAD `2e05acd4e` (2026-12-17): the function-local import with
  the `lazy to avoid circular import` comment is `:23-26` inside `check_workflow_definition()`
  (`:21`); `rg 'from agent\\.(services|orchestrator)|import agent\\.services' scripts/agent/workflow`
  still finds no match; the sole production importer is `scripts/agent/startup_component_init.py:16`,
  which imports `agent.orchestrator` at `:15` first (the `scripts/db` grep hits are the unrelated
  `build_workflow_schema_sql` symbol). Scratch measurement still runs before the edit as planned.
## Design decisions
- The measurement decides: green means outcome 1, otherwise outcome 2.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/services/workflow_schema.py`

### Procedure
1. Measure (scratch). 2. Apply the outcome. 3. Run lint-imports and the test orders of the Plan.

### Method
- Scratch measurement before the edit (not committed): import `agent.workflow.workflow_loader` and list `agent.services` modules in `sys.modules` (expect none); then import a scratch copy of the module-level variant.
- Outcome 1: add `from agent.workflow.workflow_loader import WORKFLOWS_DIR, WorkflowLoader, WorkflowLoadError` to the top-level imports (sorted by ruff) and delete the function-local block and its comment.
- Outcome 2 (fallback): keep the local import and replace the comment with `deferred so importing this module does not load the workflow package`.

### Details
- `rg "lazy to avoid circular import" scripts/agent/services/workflow_schema.py` returns nothing; `git diff` shows no change to the exception tuple or the message strings.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`PYTHONPATH=scripts uv run lint-imports` (10 kept, 0 broken); `uv run pytest tests/agent -k "startup or workflow_schema or workflow_loader" -q`; `uv run pytest tests/agent/workflow -q`; `uv run pytest tests/agent -q`; `uv run ruff check scripts/agent/services`; `uv run mypy scripts/agent/services`; `uv run python tools/check_docstrings.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The false comment is gone and any remaining deferral carries a verified reason; behavior, messages and contracts are unchanged (`REQ-001` to `REQ-004`).

## Out of Scope
- The `db.schema_sql` import; the sibling comments in other modules; docs (none states the cycle claim).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the scratch measurement and record the result | Completed | 20261217-221052 | 20261217-221052 | implemented 2026-12-17: scratch import-closure measurement green (workflow_loader loads no agent.services), outcome 1 applied; lint-imports 10 kept; 553+244 tests green; canonical mypy clean |
| 2 | Move the import (or replace the comment) per the measurement | Completed | 20261217-221052 | 20261217-221052 | implemented 2026-12-17: scratch import-closure measurement green (workflow_loader loads no agent.services), outcome 1 applied; lint-imports 10 kept; 553+244 tests green; canonical mypy clean |
| 3 | Run lint-imports, the three pytest orders and the validation sequence (`rules/toolchain.md`) | Completed | 20261217-221052 | 20261217-221052 | implemented 2026-12-17: scratch import-closure measurement green (workflow_loader loads no agent.services), outcome 1 applied; lint-imports 10 kept; 553+244 tests green; canonical mypy clean |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261214-135116_flowrev016_drop-stale-import-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-200835_flowrev016_drop-stale-import-claim.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191350
- **Related target files**: `scripts/agent/services/workflow_schema.py`
