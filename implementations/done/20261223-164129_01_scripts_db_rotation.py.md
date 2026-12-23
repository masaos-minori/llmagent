## Goal
- Modify: delete the function `rotate_db`.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/db/rotation.py`.

## Assumptions
- The two ordering dependencies land first, so no re-export of `rotate_db` remains when this Plan is implemented.
- Overlap judgment: the dbref004 Plan targets `scripts/db/rotation.py` and `db_06`, so it is a sequencing dependency; the dbref011 Plan targets another section of `db_06` and is compatible.

## Design decisions
- Path A: one function and one document clause; the function is uncalled and belongs to no `__all__` once the dbref009 Plan lands. Consumer scan (`rg -nw`, checked in Step 2): the definition, the re-export (dbref009 Plan) and `db_06`; older Plans mention it only as history.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/db/rotation.py`
### Procedure
- Delete `rotate_db` from `scripts/db/rotation.py` (REQ-001).
- Run the Validation plan for `scripts/db/rotation.py` (REQ-001).
- Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/rotation.py` after commit and push; deploying is the user's decision.
### Method
- No caller.
### Details
- No caller.
- `REQ-001`: Delete `rotate_db`; the other rotation functions are unchanged.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- AC-1 `rg`
- `uv run pytest tests/db -q`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (REQ-001, REQ-002): `rg -nw rotate_db scripts tests deploy tools docs init.d` returns nothing.
- `AC-2` (REQ-001): `uv run pytest tests/db` passes, and `mypy` and `lint-imports` pass.

## Out of Scope
- `rotate_all_dbs`, `rotate_session_db`, `rotate_workflow_db`, archive naming and retention.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-170341 | 20261223-170341 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-170341 | 20261223-170341 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-170341 | 20261223-170341 | Implemented; validation gates and tests passed |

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
- **Source issue**: issues/20261223-004407_dbref008_unused-rotate-db.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024417_dbref008_unused-rotate-db.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-164129
- **Related target files**: `scripts/db/rotation.py`
