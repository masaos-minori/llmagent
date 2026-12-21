## Goal
- Move the two stats tests to patch `agent.commands.db_session_ops.DbMaintenanceService` and add a construct-once assertion (REQ-004, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `TestCmdSessionStats` in `tests/agent/commands/test_agent_cmd_session.py`.
- Plan: `plans/20261221-095631_cmdrev006_stats-service-instance-bypass.md`, row 3.

## Assumptions
- Order: implement after the two code documents of this Plan; without them the old patch target no longer exists after the change and the new patch target is not yet used.
- Verified in the Plan: only the two stats tests patch `agent.commands.cmd_session.DbMaintenanceService`; the other tests patch the `db_session_ops` path.
- Compatible overlap: the cmdrev001 procedure edits the invalid-argument purge tests of the same file; this document edits only the stats tests.

## Design decisions
- Keep `MockSvc` and the `DbStats` return values; only the patch target changes, plus one new test.

## Alternatives considered
N/A: the Plan rejected adding a new owner object; the existing `DbSessionOps` seam is the owner.

## Implementation
### Target file
`tests/agent/commands/test_agent_cmd_session.py`

### Procedure
1. In `test_stats_prints_counts` and `test_stats_ignores_extra_args`, change `patch("agent.commands.cmd_session.DbMaintenanceService")` to `patch("agent.commands.db_session_ops.DbMaintenanceService")`.
2. Add `test_stats_reuses_the_cached_service` (new): with the same patch, call `await cmd._cmd_session("stats")` twice and assert `MockSvc.assert_called_once()` and `mock_svc.stats.call_count == 2`.

### Method
- Follow the existing structure of the class (`_make_cmd()`, `capsys`).

### Details
- Do not touch the other test classes.

## Compatibility considerations
N/A: internal to the commands package; the `/session stats` output format is unchanged.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -k stats -q`
- `uv run ruff check tests/agent/commands/test_agent_cmd_session.py`

## Completion criteria
- The stats tests pass at the new patch target and the construct-once test fails if `/session stats` builds its own service.

## Out of Scope
- `RagMaintenanceService` construction sites, service constructor internals under `scripts/agent/services/`, and the `/session stats` output format.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the patch target and add the construct-once test | Completed | 20261221-193800 | 20261221-194131 | Changed: tests/agent/commands/test_agent_cmd_session.py; two patch targets moved, test_stats_reuses_the_cached_service added; red-first verified against the pre-change code (construct-once case failed), green after landing (4 passed) |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-193800 | 20261221-194131 | Gates Pass; batch-end full suite 20304 passed, diff coverage 100% |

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
- **Requirement ID**: `REQ-004` (patch the construction site every other maintenance test uses), `REQ-003` (output unchanged)
- **Source issue**: issues/20261221-031940_cmdrev006_stats-service-instance-bypass.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095631_cmdrev006_stats-service-instance-bypass.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-103709
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
