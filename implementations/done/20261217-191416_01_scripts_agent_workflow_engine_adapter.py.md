## Goal
- Delete the only production write of the dead `current_workflow_version` field so activation and deactivation touch the same four fields (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one line in `_activate_workflow()`. `deactivate_workflow()` and the other four writes (order and values) stay.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 (the adapter write), 02 (the five test assignments), then 03 (the two declarations); one commit. Removing the declarations last keeps every intermediate state importable and green.
- Overlap judgments (Step 2): the flowrev011 Plan also edits `workflow_engine_adapter.py` (engine and tracer injection typing, other region) and the flowrev018 Plan also edits `tests/agent/test_orchestrator.py` (connection escape hatch, other helpers): compatible; locate sites by content. Step 3a re-run: the eight sites are unchanged in content, line numbers shifted (declarations 353-354, test assignments 504, 597, 696, 1076, 1166).
- Owner decision recorded as recommendation taken: delete rather than repair (no replacement feature).


- Memo3 adversarial revalidation at HEAD `2e05acd4e` (2026-12-17): all eight sites match the Step 3a
  re-run — adapter write `workflow_engine_adapter.py:309`, test assignments `:504`, `:597`, `:696`,
  `:1076`, `:1166`, declarations `context.py:353-354`; `rg 'current_workflow_version|last_session_id'
  docs registry` finds no match, so the post-delete grep AC has no docs or registry follow-up.
- Correction from memo3 adversarial revalidation: the frozen Validation plan line
  `uv run mypy scripts tests/agent` is not the repository's canonical type check —
  `tests/agent` is not in the CI-checked set and carries a 1115-error baseline of its own.
  Use the canonical invocation from `rules/toolchain.md`:
  `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (measured clean at
  721 source files with this Plan's edits applied).

## Design decisions
- Delete outright; `WorkflowEngine.version` stays as the way to read the version.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow_engine_adapter.py`

### Procedure
1. Delete the line. 2. Run the alias-surface test.

### Method
- Remove `ctx.workflow.current_workflow_version = self._workflow_engine.version` from `_activate_workflow()`.

### Details
- After the edit `_activate_workflow()` writes `current_task_id`, `tool_call_recorder`, `workflow_id`, `active` and `deactivate_workflow()` clears the same four.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow/test_adapter_alias_surface.py -q`; `uv run ruff check`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The write is gone and the two methods are balanced (`REQ-001`).

## Out of Scope
- The recorder wiring; the engine injection (flowrev011).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the write | Completed | 20261217-221117 | 20261217-221117 | implemented 2026-12-17: all 8 sites deleted (adapter write, 5 test assignments, 2 declarations); rg sweep clean; mutation check reproduced the type error; reference table no drift; 391 tests green; canonical mypy clean |
| 2 | Run the alias-surface and orchestrator tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261217-221117 | 20261217-221117 | implemented 2026-12-17: all 8 sites deleted (adapter write, 5 test assignments, 2 declarations); rg sweep clean; mutation check reproduced the type error; reference table no drift; 391 tests green; canonical mypy clean |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261214-135109_flowrev009_drop-dead-workflow-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-201104_flowrev009_drop-dead-workflow-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191416
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`
