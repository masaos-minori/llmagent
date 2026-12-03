## Goal

Add the `/session retention` dispatch and run-record case, so the command path is asserted end to end: job registered with the declared profile, run through the handler, outcome rendered from the typed result (REQ-011, REQ-012; AC-06, AC-07).

## Scope
**Release unit**: evidence and governance

## Assumptions

- The module is a baseline entry in `tools/test_taxonomy_baseline.txt` (line 11), so no `pytestmark` is added (rule 4).
- The existing style is the group per command with `patch("agent.commands.db_session_ops.DbMaintenanceService")`, `_make_cmd()`, and `_reported_job(out, job_registry)` (`tests/agent/commands/test_agent_cmd_session.py:803-836`); the new case follows it.
- The usage test asserts only that the word "usage" appears (`tests/agent/commands/test_agent_cmd_session.py:446-450`), so it does not name the subcommands and stays passing without change.
- Adversarial verification finding (2026-12-03): the fixture's `cfg` SimpleNamespace (`tests/agent/commands/test_agent_cmd_session.py:62-72`) had no `memory` attribute, so the retention case raised `AttributeError` at `scripts/agent/commands/db_session_ops.py:93`. The fixture now supplies `memory=SimpleNamespace(**MEMORY_RETENTION_DEFAULTS)` (line 75), reading the shared defaults table, which is the shape the other command test modules use for the Memory section (`tests/agent/commands/test_agent_cmd_memory.py:48`).
- Adversarial verification finding (2026-12-03): the mocked service method is `run_retention`, not `retention` (`scripts/agent/commands/db_session_ops.py:91-101` builds the policy from `cfg.memory` and calls `run_retention(policy, stop=stop)`), so the case asserts the policy argument and the stop event through `run_retention.call_args`. `ApprovalLevel` was added to the module's import block for the profile assertion.

## Design decisions

- A new concern group placed after the `/session purge` group, since the module organizes command cases by subcommand with a section comment, and retention is a run rather than a data operation. Folded 2026-12-03: the purge section is `tests/agent/commands/test_agent_cmd_session.py:803-1095` including `TestCmdSessionPurgeKeepsActive`, so the group is placed at the end of that section (section comment at 1105, `TestCmdSessionRetention` at 1107), before the `/session recover` section.
- The service method is mocked, not the engine: this module asserts the command and job path, while the engine's behavior is asserted by `tests/db/test_episodic_retention.py` (Plan row 21).

## Alternatives considered

- Extending the purge case with a retention call: rejected, the assertion would mix two operations in one test and lose the run-record shape the requirement names.

## Implementation
### Target file
`tests/agent/commands/test_agent_cmd_session.py`

### Procedure
- Add a `TestCmdSessionRetention` (new) group after `TestCmdSessionPurge` (`tests/agent/commands/test_agent_cmd_session.py:803-836`) with one case that runs `/session retention` and asserts the reported job's `operation`, `state`, and the deleted and blocked counts from the typed result.
- Add one case asserting that a second run while one is running is refused naming the running job id, using the module's existing refusal shape.

### Method

- Mocked service returns the typed result (Plan row 9); the assertion reads the job record from the registry and the printed output, as the purge cases do.
- The cancellation event is asserted through `job.stop_event`, which is the shape the purge case already uses.

### Details

- The job record must show `operation == "retention"`, which is the profile name (Plan row 11), so the case depends on that profile entry.
- If the typed result lacks an `interrupted` field, the cancelled-run case would report `COMPLETED`; procedure 09 records that field as a `Needs confirmation` addition, and this module's case asserts it once the field exists.

## Compatibility considerations

- Existing command cases are unchanged; the new group is additive.

## Security considerations

N/A: test assertions only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Command dispatch and run record | `uv run pytest tests/agent/commands/test_agent_cmd_session.py` | Pass after Plan rows 13, 14, 15 land |
| Registry and usage consistency | `uv run pytest tests/agent/commands/test_command_registry_consistency.py` | Pass |
| Taxonomy classification | `uv run python tools/check_test_taxonomy.py` | Pass with the module still a baseline entry, no new marker |
| Toolchain gates | ruff, mypy, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

A `/session retention` run is recorded with the `retention` operation and the declared profile, renders the run's counts, and a concurrent run against the session store is refused naming the running job id.

## Out of Scope

- The engine's eligibility behavior (Plan row 21) and the profile declaration (Plan row 11).
- The docs command table (Plan rows 31, 32).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `TestCmdSessionRetention` (new) group with the dispatch and run-record cases | Completed | 20261203-140742 | 20261203-140742 | Group TestCmdSessionRetention added after the /session purge section (section comment at tests/agent/commands/test_agent_cmd_session.py:1105, group at 1107) with the two cases at 1115 and 1166, placed before the /session recover section. Findings folded: the fixture cfg had no memory attribute, so it now supplies memory=SimpleNamespace(**MEMORY_RETENTION_DEFAULTS) at line 75; the mocked service method is run_retention (scripts/agent/commands/db_session_ops.py:91-101), and ApprovalLevel was added to the import block. |
| 2 | Run the module test, the registry consistency test, and the taxonomy checker | Completed | 20261203-140742 | 20261203-140742 | Gate run: ruff format and check pass (I001 resolved by ruff check --fix), check_test_taxonomy no findings, module 49 tests pass, test_command_registry_consistency passes, baseline entry confirmed at test_taxonomy_baseline.txt:11. The command-layer single-writer assertion is present; the registry-layer profile assertion is procedure 22's case. |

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
- **Requirement ID**: `REQ-011`, `REQ-012` (the command dispatch and run record)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
