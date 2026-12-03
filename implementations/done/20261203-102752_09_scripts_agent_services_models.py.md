## Goal

Add the typed retention run result beside `DbPurgeResult`, so a completed run reports its outcome as a typed record rather than as a bare count (REQ-011; AC-06).

## Scope
**Release unit**: run path

## Assumptions

- The result is the run's reported facts only; nothing is persisted, because the plan keeps no retention table (REQ-011).
- `verified` means the post-run re-count agreed with the rows the run reported as deleted, the same meaning `DbPurgeResult.verified` has (`scripts/agent/services/models.py:258-270`); an interrupted run is never verified.

## Design decisions

- A frozen dataclass in `scripts/agent/services/models.py`, in the same block as the other `Db*Result` types, so the command layer and the service share one definition (`scripts/agent/services/models.py:240-290`).
- The engine's own result type stays in `db/` and is not imported here, because `db` must not import from `agent` (`.importlinter:32-38`); the service maps from the engine result into this dataclass.

## Alternatives considered

- Reusing `DbPurgeResult`: rejected, its fields describe sessions removed and cannot carry the blocked count, the protection reasons, or the failure reason the retention run reports.

## Implementation
### Target file
`scripts/agent/services/models.py`

### Procedure
- Add `RetentionRunResult` (new) after `DbPurgeResult` (`scripts/agent/services/models.py:258-270`) with the fields the Plan names: result, deleted, blocked, failure reason, verified.
- Keep the one-paragraph docstring style that explains what `verified` means, as `DbPurgeResult` does.

### Method

- Dataclass only; no logic, no default beyond the values the service supplies.
- `blocked` counts rows the protection rules or the fail-closed type rule kept, so the run reports protection decisions rather than only deletions.

### Details

- Field types: `deleted` and `blocked` are `int`, `verified` is `bool`, the result and failure reason are `str`, and the failure reason defaults to `""` so a successful run has no reason to report.
- Line length at most 88 and an English docstring (`rules/coding.md`).

## Compatibility considerations

- `scripts/agent/services/models.py` is imported by the command layer and by the test module in Plan row 22; the addition is additive, so no existing construction changes.

## Security considerations

N/A: data type only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Run result shape through the registry | `uv run pytest tests/agent/services/test_maintenance_jobs.py` | Pass after Plan row 22 asserts the result fields |
| Toolchain gates | ruff, mypy, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |
| Generated reference table | `uv run python tools/generate_reference_table.py --check` | Pass after Plan rows 24 and 25 regenerate the manifests and the block |

## Completion criteria

`RetentionRunResult` (new) exists with the five reported fields, the service returns it, and the registry test asserts the reported values through the job record.

## Out of Scope

- The service method that produces the result (Plan row 10) and the command that renders it (Plan row 15).
- The reference-table regeneration, which is Plan rows 24 and 25.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the typed run result dataclass | Completed | — | 20261203-132044 | Plan Phase 3 Step 1 executed. Changed file: scripts/agent/services/models.py (14129 B -> 14798 B). RetentionRunResult added as a frozen dataclass after DbPurgeResult in the same Db*Result block, with the five Plan-named fields result, deleted, blocked, failure_reason (defaults to empty string) and verified, plus the one-paragraph docstring that explains what verified means. Deviation recorded as Needs confirmation by procedure 15: the field interrupted is also present, because the command layer renders a cancelled run through getattr(outcome, "interrupted", False) at scripts/agent/commands/cmd_session.py:345-355 and cannot report CANCELLED without it. Correction to the size figures in the note above: the file is 13440 B before the change and 14129 B after it. |
| 2 | Assert the result fields in `tests/agent/services/test_maintenance_jobs.py` (Plan row 22) | N/A | — | — | Records the dependency; that file is its own Plan row Dependency recorded, not executed here: the registry assertion is Plan row 22 own target file tests/agent/services/test_maintenance_jobs.py and is added in that cycle. This row does not edit that file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the reference-table check | Completed | — | 20261203-132027 | `generate_reference_table.py --check` after Plan rows 24, 25 Step 3 executed: ruff format and check pass, mypy primary scope Success (682 files), lint-imports 9 kept 0 broken, check_module_size OK. Targeted pytest over tests/agent/services/test_maintenance_jobs.py, tests/agent/commands/test_agent_cmd_session.py, tests/agent/commands/test_command_blocking_offload.py and tests/agent/commands/test_command_registry_consistency.py = 122 passed. generate_reference_table.py --check reported manifest drift for agent_api until the regeneration in procedure 24 and 25 landed, and after that run the committed manifest carries RetentionRunResult and run_validation_gates.py reports Pass. |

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
- **Requirement ID**: `REQ-011` (typed run result for the retention run)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/services/models.py`
