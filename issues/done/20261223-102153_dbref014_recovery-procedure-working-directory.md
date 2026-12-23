# State the working directory of each manual database recovery command

## Priority
High

## Summary
The manual recovery procedure for `workflow.sqlite` and `eventbus.sqlite` mixes commands that only work in the database directory with a command that the document says to run from the deployment root. Make the working directory of every command explicit, so that following the procedure removes, copies, and checks the real database files.

## Background
Section 7.1 of `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` is the operator procedure for a corrupted `workflow.sqlite` or `eventbus.sqlite`. `issues/done/20261223-004410_dbref011_workflow-recreate-command-argument.md` fixed the arguments of the Python command in Step 6 and did not change any other statement; this problem was found while implementing it.

## Problem
All points below are `Explicit in code` (the document text and the configuration files).

- Steps 2, 4b, 5, and 6 use bare relative file names such as `workflow.sqlite`, and no step says which directory to run them in.
- Step 6 puts `rm -f workflow.sqlite ...` and `rm -f eventbus.sqlite ...` in the same block as a comment that says to run from the deployment root, followed by the schema creation commands.
- The configured databases are in a separate database directory (`workflow_db_path` in `config/agent.toml`, `db_path` in `config/eventbus.toml`), not in the deployment root.
- An operator who runs the block from the deployment root gets no error from `rm -f`, because it ignores missing files. The corrupted databases stay in place and the next commands run against them.

`Strongly implied by code`: an operator who also runs Step 5 from the deployment root copies the backup to a new file there, the integrity check prints `ok` for that copy, and the corrupted database the services open is unchanged.

`Needs confirmation`: what the Step 6 schema creation and `eventbus.db_tools ensure` commands report when they open a corrupted database that was not removed.

## Reason for Change
The procedure is used during an incident. A step that appears to succeed while changing nothing can lead the operator to restart the services on a corrupted database. Severity is the same class as the command failure fixed in the previous issue.

## Implementation Intent
Keep the procedure and its order. Make the directory part of each command block, either by changing into the database directory at the start of the blocks that act on files or by using paths that do not depend on the current directory. Keep the Python commands runnable from the deployment root with the deployed scripts on the import path. Prefer the form in which a wrong directory fails visibly instead of doing nothing.

## Target Files or Areas
- `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, section 7.1

## Required Changes
- State the working directory for every command block in section 7.1 that uses a relative path.
- Separate, in Step 6, the file removal from the commands that run from the deployment root, or give each an explicit directory.
- Make sure the quarantine directory of Step 4b and the `.corrupted` copies of Step 2 are created where the later steps expect them.

## Constraints
- The database paths are configurable; the document must tell the operator that the configured paths are authoritative rather than assume one fixed location.
- The document must stay within `skills/DESIGN.md` "Docs content policy — remove".
- Verification must never run the commands against real databases or the production install root.

## Acceptance Criteria
- Every command block in section 7.1 either states its working directory or uses paths that do not depend on it.
- Following Steps 2, 4b, 5, and 6 exactly as written, against a temporary directory layout that separates the deployment root from the database directory, acts only on the files in the database directory.
- The Step 6 Python command still recreates `workflow.sqlite` at the configured path.
- The documentation validation gates pass.

## Testing Expectations
- Manual verification with a temporary configuration and a temporary directory layout.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
This issue is a documentation change: operational notes of the recovery procedure.

## Out of Scope
- Changing `scripts/db/`, `scripts/eventbus/`, or `deploy/`.
- Changing the recovery policy, such as which databases may be restored automatically.
- Other sections of the same document.

## Dependencies
- `plans/20261223-022631_dbref004_private-helper-cross-imports.md` and `plans/20261223-024417_dbref008_unused-rotate-db.md` edit the same document in the part of section 7 above 7.1. Neither blocks this issue; apply the changes one after another to avoid an edit conflict.

## Unresolved Questions
- What the Step 6 commands report on a corrupted database that was not removed (`Needs confirmation`).
- Assumption: the deployment root and the database directory are the ones used by the shipped configuration files.

## AI Implementation Instruction
Change only section 7.1. Do not reorder the steps or rewrite their explanations beyond what the directory statement needs. Verify with temporary files only.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-102153
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
