## Goal

Add the retention run method that calls the `db/` engine and returns the typed run result (REQ-011, REQ-012; AC-06, AC-07).

## Scope
**Release unit**: run path

## Assumptions

- The service receives the policy values through the typed configuration it already holds; this module reads no configuration file (`scripts/agent/services/db_maintenance_service.py:122-127`), so the retention policy is supplied by the process that owns `config/agent.toml` and mapped into the engine's input type here.
- The service is the only caller of the engine; the command layer registers the job and calls this method.

## Design decisions

- The method follows `purge` (`scripts/agent/services/db_maintenance_service.py:125-165`): open `session.sqlite` with `write_mode=True`, run the engine, then re-count the canonical rows inside the same helper scope so `verified` is a postcondition, not a claim from the engine.
- `stop` is the job's cancellation event forwarded to the engine, matching the `purge` signature (REQ-002), so an interrupted run returns `interrupted=True` and is never verified.

## Alternatives considered

- Running the engine inside `scripts/db/maintenance.py`: rejected, `maintenance.py` has 918 B of headroom against the module-size gate, and the engine is its own module in Plan row 7.

## Implementation
### Target file
`scripts/agent/services/db_maintenance_service.py`

### Procedure
- Add `run_retention(self, policy, *, stop)` after `purge` (`scripts/agent/services/db_maintenance_service.py:125-165`), returning `RetentionRunResult` (Plan row 9).
- Map the typed policy values to the engine's input type, call the engine, and build the result from the engine's counts plus the post-run re-count.

### Method

- One method, no new module-level helper; the engine owns the decision logic, this method owns the connection and the verification.
- The re-count uses the existing `count_table` helper against `episodic_events`, the same shape as the `purge` postcondition.

### Details

- An interrupted run returns without the re-count, so `verified` stays `False` (REQ-004).
- A failure inside the engine is reported as `failure_reason` on the result rather than raising to the command layer, so the job record keeps a terminal outcome; the exception is logged before it is converted.
- English docstring, line length at most 88 (`rules/coding.md`).

## Compatibility considerations

- The service is constructed by the command layer; the added method is additive, so existing callers are unaffected.
- `tests/agent/commands/test_command_blocking_offload.py` exercises the off-loop call path, so the method must stay synchronous on the worker thread rather than await anything.

## Security considerations

- The destructive path stays behind the `CONFIRM` approval level declared by the operation profile (Plan row 11); this method adds no approval of its own.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Command and run-record path | `uv run pytest tests/agent/commands/test_agent_cmd_session.py` | Pass after Plan row 23 adds the retention case |
| Off-loop dispatch | `uv run pytest tests/agent/commands/test_command_blocking_offload.py` | Pass |
| Toolchain gates | ruff, mypy, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |
| Module size | `uv run python tools/check_module_size.py` | Stays under the 24576 B gate |

## Completion criteria

A retention run through this method returns the typed result with `deleted`, `blocked`, `failure_reason`, and `verified`, and `verified` is true only when the post-run re-count agrees with the reported deletions.

## Out of Scope

- The engine itself (Plan row 7) and the job registration and rendering (Plan row 15).
- The operation profile declaration (Plan row 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `run_retention` (new) with the post-run re-count | Completed | — | 20261203-132058 | Plan Phase 3; depends on Plan rows 7 and 9 Step 1 executed. Changed file: scripts/agent/services/db_maintenance_service.py (9180 B -> 11404 B, under the 24576 B gate). run_retention added after purge, taking the engine policy type and the job stop event, opening session.sqlite with write_mode=True, re-counting episodic_events inside the same helper scope for the postcondition, and returning RetentionRunResult. The engine module is imported as engine_run_retention so the service method name does not collide with the imported function. An interrupted run returns before the re-count, so verified stays False. Module logger added for the failure path, which is the convention the other service modules use. |
| 2 | Add the command-level case in `tests/agent/commands/test_agent_cmd_session.py` (Plan row 23) | N/A | — | — | Records the dependency; that file is its own Plan row Dependency recorded, not executed here: the command-level case is Plan row 23 own target file tests/agent/commands/test_agent_cmd_session.py and is added in that cycle. This row does not edit that file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261203-132058 | Includes `check_module_size.py` Step 3 executed: ruff format and check pass, mypy primary scope Success (682 files), lint-imports 9 kept 0 broken, check_module_size OK, bandit -ll on the changed files reports no findings. Targeted pytest over tests/agent/services/test_maintenance_jobs.py, tests/agent/commands/test_agent_cmd_session.py, tests/agent/commands/test_command_blocking_offload.py and tests/agent/commands/test_command_registry_consistency.py = 122 passed. One suppression is recorded: noqa BLE001 with the justification that the run must report a terminal outcome on the result rather than raise to the command layer (REQ-004). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-011` (the run method returns the typed result), `REQ-012` (the operation is reachable as a maintenance run)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/services/db_maintenance_service.py`
