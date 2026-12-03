## Goal

Assert the `retention` operation profile and its cancelability through the job registry (REQ-012; AC-07).

## Scope
**Release unit**: evidence and governance

## Assumptions

- The module is a baseline entry in `tools/test_taxonomy_baseline.txt` (line 57), so no `pytestmark` is added (rule 4); the existing module docstring already states the contracts under test.
- The registry reads the profile from `OPERATION_PROFILES` (Plan row 11), so the assertion goes through `profile_for("retention")` and a registered job rather than a literal copy of the profile values.

## Design decisions

- The new case uses the existing `_register()` helper (`tests/agent/services/test_maintenance_jobs.py:34-54`) with `operation="retention"`, so the assertion exercises the registry's own lookup path, which is the contract the requirement states. Folded 2026-12-03: `_register()` passes its own defaults (`ApprovalLevel.NONE`, `Cancelability.COOPERATIVE`, `is_write=True`), which override the profile, so the profile-derived record is built through `registry.register(operation="retention", store=StoreTarget.SESSION)`; the helper is kept for the refusal job. `profile_for` is not imported by the module, so it was added to the existing import block.
- Two assertions in one case: the profile values, and that a second retention run against `StoreTarget.SESSION` is refused naming the running job id, because that is the single-writer rule the same module already asserts for other write operations.

## Alternatives considered

- Asserting the profile dictionary entry directly: rejected, that would test a data literal instead of the registry behavior the requirement names.

## Implementation
### Target file
`tests/agent/services/test_maintenance_jobs.py`

### Procedure
- Add one case in the module's existing concern group that registers a `retention` run and asserts `ApprovalLevel.CONFIRM`, `Cancelability.COOPERATIVE`, `is_write=True`, and `StoreTarget.SESSION`.
- Add the refusal assertion in the same case, using the module's existing single-writer shape.

### Method

- No new helper and no fixture change; the module's existing registry fixture and `_register()` carry it.
- The confirm grant requirement is asserted through `authorize()`, as the module already does for `confirm` and `guard`.

### Details

- The module docstring lists the contracts under test (`tests/agent/services/test_maintenance_jobs.py:1-12`); the new case belongs to the approval-and-registry group, so no docstring change is needed unless the case adds a contract the list does not already name.
- A `not_cancelable` assertion is not added: the plan declares `retention` as cooperatively cancelable, so the case asserts cancellation through the event.
- The case was added to `TestApprovalLevels` at `tests/agent/services/test_maintenance_jobs.py:253-274` (2026-12-03), the group the procedure names, and follows the module's style of no return annotation on test methods.

## Compatibility considerations

- Existing cases are unchanged; the new case is additive.

## Security considerations

N/A: test assertions only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Profile and cancelability through the registry | `uv run pytest tests/agent/services/test_maintenance_jobs.py` | Pass after Plan row 11 declares the profile |
| Taxonomy classification | `uv run python tools/check_test_taxonomy.py` | Pass with the module still a baseline entry, no new marker |
| Toolchain gates | ruff, mypy, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

The registry reports the confirm level, cooperative cancelability, write flag, and session store for a `retention` run, and a second run against the same store is refused naming the running job id.

## Out of Scope

- The profile declaration itself (Plan row 11) and the command path (Plan rows 13, 14, 15).
- The typed run result (Plan row 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `retention` profile case through the registry | Completed | 20261203-140742 | 20261203-140742 | Case test_retention_profile_is_read_through_the_registry added to TestApprovalLevels at tests/agent/services/test_maintenance_jobs.py:253-274. Findings folded: _register() passes its own defaults (ApprovalLevel.NONE), so the profile-derived record is built through registry.register with operation retention and StoreTarget.SESSION at 260-262; the helper is kept for the refusal job, and profile_for was added to the import block. |
| 2 | Run the module test and the taxonomy checker | Completed | 20261203-140742 | 20261203-140742 | Gate run: ruff format and check pass, check_test_taxonomy no findings, module 25 tests pass, baseline entry confirmed at test_taxonomy_baseline.txt:57 (no new marker, rule 4). |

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
- **Requirement ID**: `REQ-012` (the retention operation profile asserted through the registry)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `tests/agent/services/test_maintenance_jobs.py`
