## Goal
- Make the documented command of section 7.1 Step 6 recreate `workflow.sqlite` successfully.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`.

## Assumptions
- `create_workflow_schema(db_config: DbConfig)` requires an argument, so the current documented call raises `TypeError`.
- The surrounding comment (deployment root, `PYTHONPATH` set to the deployed scripts directory) stays valid.
- The Plans dbref004 and dbref008 also edit this document, in section 7 text about rotation functions; the edits are compatible.

## Design decisions
- Pass the configuration explicitly, as the entry block of `scripts/db/create_schema.py` does; keep the step limited to the workflow database.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
### Procedure
- In section 7.1 Step 6, replace the single `python -c` line that calls `create_workflow_schema()`.
### Method
- One-line replacement inside the existing bash fence; no other change.
### Details
- New line: `uv run python -c 'from db.config import build_db_config; from shared.config_loader import ConfigLoader; from db.create_schema import create_workflow_schema; create_workflow_schema(build_db_config(ConfigLoader().load("agent.toml")))'`
- Keep the `rm -f` lines, the comment and the `eventbus.db_tools ensure` line.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- Run the documented line with `LLMAGENT_CONFIG_DIR` pointing at a temporary configuration under a scratch directory and `PYTHONPATH=scripts` (never against `/opt/llm`): exit 0 and only `workflow.sqlite` created.
- `rg -n "create_(workflow|rag|session)_schema\(\)'" docs` returns no match.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- AC-1: the documented command exits 0 against a temporary configuration and creates `workflow.sqlite` only.
- AC-2: no no-argument command form remains in `docs/`.

## Out of Scope
- Changing the signature of `create_workflow_schema()`; running any command against real databases or `/opt/llm`; other statements about schema creation in other `docs/41_db/` files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-004410_dbref011_workflow-recreate-command-argument.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-011410_dbref011_workflow-recreate-command-argument.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-101955
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
