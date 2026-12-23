## Goal
Every command of section 7.1 acts on the configured databases whatever the working directory (REQ-001 to REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`.
- Out of scope: Other sections of the document and the recovery policy.

## Assumptions
- The deployment root and the database directory are the ones of the shipped configuration files; the document states the configured paths as authoritative.
- Absolute variables with the `${NAME:?}` form are used instead of `cd` (owner-level choice adopted under the owner's standing instruction; see the Plan Assumptions).

## Design decisions
- Two absolute path variables, defined once before Step 2, replace every bare database file name.

## Alternatives considered
Rejected: `cd "$DB_DIR"`, because the two stores may be in different directories and the change would silently apply to the Python block.

## Implementation
### Target file
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

### Procedure
Add the path definition at the start of Step 2, rewrite the blocks of Steps 2, 4b, 5 and 6, and split the Step 6 block.

### Method
Edit the file.

### Details
- Start of Step 2, before its `cp` block, add a short paragraph and block: the configured paths are authoritative (`workflow_db_path` in `agent.toml`, `db_path` in the EventBus configuration; `python -m eventbus.db_tools path` prints the latter), define them once in the shell used for Steps 2 to 6:
`WORKFLOW_DB="${WORKFLOW_DB:?set to the configured workflow_db_path}"` and `EVENTBUS_DB="${EVENTBUS_DB:?set to the configured EventBus db_path}"`.
- Step 2: `cp "$WORKFLOW_DB" "$WORKFLOW_DB.corrupted"` and the same for EventBus.
- Step 4b: `QUARANTINE_DIR="$(dirname "$WORKFLOW_DB")/recovery_quarantine_$(date -u +%Y%m%d_%H%M%S)"`, `mkdir -p`, and the loop over `"$WORKFLOW_DB" "$EVENTBUS_DB"` with `for ext in -wal -shm`, moving `"$db$ext"` when it is a file.
- Step 5: `cp "$ARCHIVE_DIR/workflow_<...>.sqlite" "$WORKFLOW_DB"`, the EventBus line likewise, and `sqlite3 "$WORKFLOW_DB" "PRAGMA integrity_check;"` and `sqlite3 "$EVENTBUS_DB" ...`.
- Step 6: first block `rm -f "$WORKFLOW_DB" "$WORKFLOW_DB-wal" "$WORKFLOW_DB-shm"` and the same for EventBus; second block keeps the comment `# From the deployment root, with PYTHONPATH set to the deployed scripts directory` and the two unchanged `uv run` commands.
- Step order, step text, and the unchanged prose stay as they are.

## Compatibility considerations
Documentation only; the Python commands are unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n '^(cp|sqlite3|rm -f|mv) .*[^$"/]\b(workflow|eventbus)\.sqlite' docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` (the loop line `[ -f ... ] && mv` is checked by reading): no bare name remains in section 7.1.
- Manual run in a temporary layout: a `root/` directory and a `db/` directory with real SQLite files; define the two variables, run the Step 2, 4b, 5 and 6 (removal) blocks from `root/`; only files in `db/` change and `root/` stays empty; unset one variable and confirm the first command stops with the message. Never run against `/opt/llm`.
- `LLMAGENT_CONFIG_DIR={tmp}/cfg PYTHONPATH=scripts uv run python -c '<Step 6 line>'` with a temporary configuration: exit 0 and `workflow.sqlite` created at the configured temporary path.
- `uv run python tools/run_validation_gates.py`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1` to `AC-4`: no bare database name in a command; an unset variable stops the first command; the Python command still recreates `workflow.sqlite`.

## Out of Scope
- Other sections of the document and the recovery policy.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-171148 | 20261223-171148 | Implemented; verified |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-171148 | 20261223-171148 | Implemented; verified |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004
- **Source issue**: issues/20261223-102153_dbref014_recovery-procedure-working-directory.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-165331_dbref014_recovery-procedure-working-directory.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-170508
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
