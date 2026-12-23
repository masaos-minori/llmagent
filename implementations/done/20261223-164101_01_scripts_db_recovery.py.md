## Goal
- Modify: delete the function `backup_is_usable`.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/db/recovery.py`.

## Assumptions
- No caller outside the repository: the module is internal to the deployed `scripts/` tree.

## Design decisions
- Path A: one file; removal of an uncalled function. Consumer scan (`rg -nw`, checked in Step 2): none.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/db/recovery.py`
### Procedure
- Delete `backup_is_usable` from `scripts/db/recovery.py` (REQ-001).
- Run the Validation plan for `scripts/db/recovery.py` (REQ-001).
- Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/recovery.py` after commit and push; deploying is the user's decision.
### Method
- No caller.
### Details
- No caller.
- `REQ-001`: Delete `backup_is_usable`; `_backup_is_usable`, `run_integrity_check` and `verify_domain_identity` stay.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `rg -nw backup_is_usable scripts tests deploy tools docs`
- `uv run pytest tests/db -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (REQ-001): `rg -nw backup_is_usable scripts tests deploy tools docs` returns nothing.
- `AC-2` (REQ-001): `uv run pytest tests/db` passes unchanged.

## Out of Scope
- `_backup_is_usable`, `run_integrity_check`, `verify_domain_identity` and recovery policy.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-165630 | 20261223-165630 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-165630 | 20261223-165630 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-165630 | 20261223-165630 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261223-004404_dbref005_recovery-passthrough-wrappers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-023010_dbref005_recovery-passthrough-wrappers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-164101
- **Related target files**: `scripts/db/recovery.py`
