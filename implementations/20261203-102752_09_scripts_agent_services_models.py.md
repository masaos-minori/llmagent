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
| 1 | Add the typed run result dataclass | Pending | — | — | Plan Phase 3 |
| 2 | Assert the result fields in `tests/agent/services/test_maintenance_jobs.py` (Plan row 22) | Pending | — | — | Records the dependency; that file is its own Plan row |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the reference-table check | Pending | — | — | `generate_reference_table.py --check` after Plan rows 24, 25 |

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
