# Fix the workflow database recreation command in db_06

## Priority
High

## Summary
The recovery step documented for recreating `workflow.sqlite` calls a function without its required argument.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed. The signature requires `db_config`, so the documented line raises `TypeError`, after the preceding lines have removed `workflow.sqlite` and `eventbus.sqlite`. No other document shows the same call form. Priority raised to High: a wrong command in a recovery procedure is a critical mismatch under the issue priority rules.

## Problem
`Explicit in code`: `create_schema.create_workflow_schema(db_config: DbConfig)` requires an argument. `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` Step 6 runs `create_workflow_schema()` with none, which raises `TypeError`.

## Reason for Change
The command runs right after the operator has removed the corrupted files, during an incident.

## Implementation Intent
Recommended option: keep the step limited to the workflow database and pass the configuration explicitly:

```bash
uv run python -c 'from db.config import build_db_config; from shared.config_loader import ConfigLoader; from db.create_schema import create_workflow_schema; create_workflow_schema(build_db_config(ConfigLoader().load("agent.toml")))'
```

The module entry point (`python -m db.create_schema`) also works, but it opens rag and session too and stops at the first drifted one, which is wider than this step.

## Target Files or Areas
- `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

## Required Changes
- Replace the failing command.
- Check the other recovery documents for the same call form.

## Constraints
- The command must not require editing code and must not create databases outside the configured paths.
- `Explicit in code`: the `create_schema.py` entry point creates rag, session and workflow schemas and refuses a drifted existing database.

## Acceptance Criteria
- The documented command succeeds against a temporary configuration.

## Testing Expectations
- Run the documented command with a temporary config directory, and the docs checkers named in `routing.md`.

## Documentation Impact
This issue is the documentation change.

## Out of Scope
- Changing the function signature.
- Real databases.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not run the command against `/opt/llm`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004410
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
