## Goal

Declare the `retention` operation in `OPERATION_PROFILES` as a confirm-level, cooperatively cancelable write operation on the session store (REQ-012; AC-07).

## Scope
**Release unit**: run path

## Assumptions

- The profile is the only place the level and cancelability are declared; the command line does not choose them (`scripts/agent/services/maintenance_jobs.py:122-124`, REQ-003).
- The run targets `StoreTarget.SESSION` (`scripts/agent/services/maintenance_jobs.py:60-63`), because the canonical Episodic table lives in `session.sqlite`, so a second retention run against the same store is refused rather than queued.

## Design decisions

- `ApprovalLevel.CONFIRM` and `Cancelability.COOPERATIVE` match the existing destructive write operations (`purge`, `recover`, `reindex`, `rebuild`, `prune`, `delete`) in `OPERATION_PROFILES` (`scripts/agent/services/maintenance_jobs.py:128-174`); `not_cancelable` is only for single long statements with no progress point to interrupt at, which a bounded batch loop has.
- `is_write=True`, so the single running writer per store rule applies to the run.

## Alternatives considered

- `GUARD` with the free-space precondition: rejected, the guard is reserved for operations that can grow the file (VACUUM); a bounded delete does not need a space precondition, and adding one would change the command's grant requirements without a requirement behind it.

## Implementation
### Target file
`scripts/agent/services/maintenance_jobs.py`

### Procedure
- Add one `OperationProfile("retention", ApprovalLevel.CONFIRM, Cancelability.COOPERATIVE, True)` entry to `OPERATION_PROFILES` (`scripts/agent/services/maintenance_jobs.py:128-174`), in the position that keeps the destructive write operations grouped together.

### Method

- One entry; no change to the dataclass, the registry, or `profile_for()`.

### Details

- The operation name is the same string the dispatch map in `scripts/agent/commands/cmd_session.py:425-432` passes to `_run_maintenance_job`, so `profile_for("retention")` resolves the profile from the registry (Plan row 15).
- The entry is asserted by Plan row 22 through the registry, not through the command layer.

## Compatibility considerations

- `OPERATION_PROFILES` is read by the command layer and by `tests/agent/services/test_maintenance_jobs.py`; adding an entry is additive, and the confirm-level grant requirement applies only to the new operation.

## Security considerations

- The profile is what makes the run require a recorded grant before it executes (REQ-003); it is the approval authority for the destructive path, so an entry with the wrong level would be a security change, not a style change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Profile and cancelability through the registry | `uv run pytest tests/agent/services/test_maintenance_jobs.py` | Pass after Plan row 22 asserts the `retention` profile |
| Command path | `uv run pytest tests/agent/commands/test_agent_cmd_session.py` | Pass after Plan row 23 adds the case |
| Toolchain gates | ruff, mypy, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

`profile_for("retention")` returns the confirm-level, cooperatively cancelable write profile, and the registry test asserts that level and cancelability through a registered run.

## Out of Scope

- The command surface (Plan rows 12, 13, 14, 15) and the engine (Plan row 7).
- `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, which is Plan row 32.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `retention` entry to `OPERATION_PROFILES` | Completed | — | 20261203-132115 | Plan Phase 3 Step 1 executed. Changed file: scripts/agent/services/maintenance_jobs.py (14575 B -> 14693 B). OperationProfile("retention", ApprovalLevel.CONFIRM, Cancelability.COOPERATIVE, True) added after the recover entry, which keeps the confirm-level cooperative write group contiguous. No change to the dataclass, the registry, or profile_for(). |
| 2 | Assert the profile in `tests/agent/services/test_maintenance_jobs.py` (Plan row 22) | N/A | — | — | Records the dependency; that file is its own Plan row Dependency recorded, not executed here: the profile assertion through the registry is Plan row 22 own target file tests/agent/services/test_maintenance_jobs.py and is added in that cycle. This row does not edit that file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261203-132115 | Step 3 executed: ruff format and check pass, mypy primary scope Success (682 files), lint-imports 9 kept 0 broken. Targeted pytest over tests/agent/services/test_maintenance_jobs.py and tests/agent/commands/test_command_blocking_offload.py plus the command modules = 122 passed, which shows no regression rather than a new assertion for the new profile. |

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
- **Requirement ID**: `REQ-012` (the retention operation profile: confirm level, cooperative cancelability, write)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/services/maintenance_jobs.py`
