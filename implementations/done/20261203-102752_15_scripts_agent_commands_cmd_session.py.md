## Goal

Register the retention run as a maintenance job and render its outcome through the existing job reporting path (REQ-011, REQ-012; AC-06, AC-07).

## Scope
**Release unit**: run path

## Assumptions

- The registration path is already generic: `_run_maintenance_job` resolves the profile from the operation name, so this file needs only the dispatch entry (`scripts/agent/commands/cmd_session.py:425-444`) and no change to the register, approve, run, report sequence (`scripts/agent/commands/cmd_session.py:296-356`).
- The outcome rendering reads `interrupted` and `verified` from the result object with `getattr` (`scripts/agent/commands/cmd_session.py:345-355`), so the typed run result must expose `interrupted` for a cancelled run to end as `CANCELLED` rather than `COMPLETED`; procedure 09 records that field as a `Needs confirmation` addition to the Plan's five named fields.

## Design decisions

- The dispatch entry is a lambda in the existing map, `StoreTarget.SESSION`, so a second retention run while one is running is refused naming the running job id, which is the behavior the requirement states (REQ-001).
- No new reporting code: the job line and the terminal state come from `_report_job`, and the run's own counts are rendered from the result fields in the same place the other operations render theirs.

## Alternatives considered

- Running the retention sweep without a job record: rejected, the requirement states that a run is recorded through the registry, and an unregistered destructive run has no approval grant and no terminal outcome.

## Implementation
### Target file
`scripts/agent/commands/cmd_session.py`

### Procedure
- Add a `"retention"` entry to the dispatch map after `recover` (`scripts/agent/commands/cmd_session.py:425-444`), calling `self._run_maintenance_job("retention", StoreTarget.SESSION, lambda stop: self._db_session_ops.retention(stop=stop))`.
- Add `retention` to the subcommand list in the `_cmd_session` docstring usage line (`scripts/agent/commands/cmd_session.py:362-364`), which is the usage text the registry renders for this group.

### Method

- One map entry and one usage token; the register/approve/run/report sequence is unchanged.
- The result rendering stays inside the existing `_report_job` call, so the counts appear in the same report line shape as the other operations.

### Details

- The operation string in the map must be exactly `retention`, the same name the profile declares (Plan row 11), otherwise `profile_for` raises.
- The usage line in this docstring and the help string in `scripts/agent/commands/command_defs_list.py:107` are two separate sources that must list the same action (Plan row 13); `tests/agent/commands/test_command_registry_consistency.py` is the checker that keeps the handler and spec consistent.
- `cmd_session.py` is 22296 B against the 24576 B gate (`rules/tool-gates.md:21`), so the addition stays within the headroom.

## Compatibility considerations

- The dispatch map is keyed by subcommand name; adding a key cannot change the behavior of existing subcommands.

## Security considerations

- The run is only reachable through the confirm-level profile, so an unapproved invocation is refused before the dispatch lambda runs (REQ-003).

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Command dispatch and run record | `uv run pytest tests/agent/commands/test_agent_cmd_session.py` | Pass after Plan row 23 adds the retention case |
| Off-loop execution and refusal | `uv run pytest tests/agent/commands/test_command_blocking_offload.py` | Pass |
| Registry and usage consistency | `uv run pytest tests/agent/commands/test_command_registry_consistency.py` | Pass |
| Module size | `uv run python tools/check_module_size.py` | Stays under the 24576 B gate |
| Toolchain gates | ruff, mypy, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

`/session retention` registers a job with the confirm profile, runs off the event loop, reports the job id and terminal state, and renders the run's deleted and blocked counts from the typed result.

## Out of Scope

- The engine (Plan row 7), the service method (Plan row 10), and the docs command table (Plan rows 31, 32).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `retention` dispatch entry and the usage token | Completed | — | 20261203-132137 | Plan Phase 3 Step 1 executed. Changed file: scripts/agent/commands/cmd_session.py (22296 B -> 22519 B, under the 24576 B gate). The "retention" key added to the dispatch map after recover, calling self._run_maintenance_job("retention", StoreTarget.SESSION, lambda stop: self._db_session_ops.retention(stop=stop)), and the _cmd_session docstring usage line gained the retention token after recover. The operation string matches the profile name so profile_for resolves it. |
| 2 | Add the command-level run-record test in `tests/agent/commands/test_agent_cmd_session.py` (Plan row 23) | N/A | — | — | Records the dependency; that file is its own Plan row Dependency recorded, not executed here: the run-record and rendering cases are Plan row 23 own target file tests/agent/commands/test_agent_cmd_session.py and are added in that cycle. This row does not edit that file. The rendering itself is unchanged, and _report_job prints the typed result fields through asdict, which is where the deleted and blocked counts appear. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261203-132137 | Includes `check_module_size.py` Step 3 executed: ruff format and check pass, mypy primary scope Success (682 files), lint-imports 9 kept 0 broken, check_module_size OK. Targeted pytest over tests/agent/commands/test_command_blocking_offload.py, tests/agent/commands/test_agent_cmd_session.py, tests/agent/commands/test_command_registry_consistency.py and tests/agent/services/test_maintenance_jobs.py = 122 passed. check_docs_consistency.py --domain agent still reports the expected ERROR that /session retention is not documented in a per-command chapter, which is Plan rows 31 and 32 and is resolved in those cycles. |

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
- **Requirement ID**: `REQ-011` (the run is recorded and its outcome rendered), `REQ-012` (the command surface)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/commands/cmd_session.py`
