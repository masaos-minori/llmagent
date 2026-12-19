## Goal

Accept an optional tracker on `StateStore` and forward it to `task_ops.create_task` (`REQ-007`, the workflow-store write gate).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `StateStore` constructor and `create_task` (line 90) in `scripts/agent/workflow/state_store.py`.
- Out of scope: `scripts/agent/workflow/task_ops.py` (gate owner, unchanged); the adapter construction (row 16).

## Assumptions
- `task_ops.create_task` already accepts the optional `capacity` keyword (`scripts/agent/workflow/task_ops.py`); no gate code changes.

## Design decisions

- Store the tracker on the store instance (optional `capacity` keyword, default `None`) and forward it inside `create_task`; the workflow store is guarded by its own thresholds, so the monitor records `workflow` levels (`REQ-006`).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`scripts/agent/workflow/state_store.py`

### Procedure
1. Add an optional `capacity` parameter to the `StateStore` constructor and keep it on the instance.
2. In `create_task` (`scripts/agent/workflow/state_store.py:90`), pass `capacity=self.<stored tracker attribute>` to `task_ops.create_task` (keyword at line 51).

### Method
Keyword pass-through; task row semantics (`task_nonce` generation) unchanged.

### Details
- The refusal gate is `task_ops`' `_refuse_if_critical` (`scripts/agent/workflow/task_ops.py:23`), already written for this wiring.

## Compatibility considerations

`tests/agent/workflow/test_workflow_engine.py` builds `StateStore` without capacity today; the default keeps them passing (Plan `Assumptions`).

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Row 18's wiring test (workflow gate): critical refuses, ok admits.
- Phase gate: `uv run pytest tests/agent/workflow/test_workflow_engine.py -q`.

## Completion criteria

- A `create_task` through the store reaches the `task_ops` refusal gate with the recorded workflow level (`AC-2` for `workflow.sqlite`).

## Out of Scope

- Other `StateStore` operations: task creation is the guard point the Plan names.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Accept and forward the tracker (`REQ-007`) | Completed | 2026-12-19 | 2026-12-19 | keyword-only `capacity` on `StateStore.__init__` (docstring note), forwarded in `create_task` to `task_ops.create_task` |
| 2 | Add or update tests per Validation plan | N/A | — | — | wiring tests are row 18's document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff/mypy clean; `tests/agent/workflow/test_workflow_engine.py` 45 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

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
- **Requirement ID**: `REQ-007` (tracker reaches the workflow create gate)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/agent/workflow/state_store.py`
