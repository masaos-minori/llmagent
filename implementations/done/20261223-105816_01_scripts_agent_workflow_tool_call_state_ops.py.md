## Goal
- Scope stale classification and directive reconstruction to the current session, add retirement and re-homing.

## Scope
**Release unit**: session-replay
- One file: `scripts/agent/workflow/tool_call_state_ops.py`.

## Assumptions
- Turns of one session run one at a time.
- No DDL change to `workflow.sqlite`.

## Design decisions
- The session is derived in SQL from the current task; public signatures keep `task_id`.
- The terminal statuses are declared once in `scripts/agent/workflow/models.py` as `TERMINAL_TASK_STATUSES` (new) (fallout of the no-duplicate-constants rule); `state_store.py` uses the same constant.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/workflow/tool_call_state_ops.py`
### Procedure
- Add the scope predicate, the terminal-task rule, the retirement update and the task re-homing.
### Method
- Module-level SQL constants; guarded UPDATEs.
### Details
- Scope: the row belongs to the current task, or to a task with the same non-empty `tasks.session_id`.
- Stale: `created_at` older than the cutoff, or the task is not the current one and is terminal.
- `retire_replay_directives(db, call_ids)` moves only rows still `interrupted` to `reconciliation_required`.
- `record_tool_call()` runs `INSERT OR IGNORE` then sets `task_id` for the existing key.
- Add `TERMINAL_TASK_STATUSES` (new) to `models.py` next to `TASK_STATUSES`.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
Revert the commit; no persisted schema changes.

## Validation plan
- `uv run pytest tests/agent/workflow tests/agent/test_mcp_call_recovery.py tests/integration/test_replay_directive_across_restart.py tests/integration/test_call_state_crash_injection_across_processes.py` passes.
- `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` report nothing.

## Completion criteria
- Rows of an earlier task of the same session are classified and listed; other sessions never.

## Out of Scope
- MCP dedup store behavior; tool execution; DDL changes; task resumption.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`
- **Source issue**: issues/20261223-003110_wfref003_replay-control-turn-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012555_wfref003_replay-control-turn-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-105816
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`
