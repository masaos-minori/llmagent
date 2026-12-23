## Goal
- Every command of section 7.1 acts on the configured `workflow.sqlite` and `eventbus.sqlite` files, whatever directory the operator runs it from, and a wrong value fails visibly.

## Priority
High

## Scope
- **In-Scope**: Section 7.1 of the recovery procedure: the definition of the two database paths, and every command block that uses a bare database file name.
- **Out-of-Scope**: Other sections of the document, `scripts/db/`, `scripts/eventbus/`, `deploy/`, the recovery policy, and the order or explanations of the steps.
- **Dependencies**: Compatible overlap with the dbref004 and dbref008 Plans, which edit section 7 above 7.1 of the same document; no order is required, and the edits are applied one after another.

## Background
Section 7.1 of the database maintenance document is the operator procedure for a corrupted `workflow.sqlite` or `eventbus.sqlite`. An earlier Issue (dbref011) fixed the arguments of the Python command in Step 6 only. The configured databases are `/opt/llm/db/workflow.sqlite` (`workflow_db_path` in `config/agent.toml`) and `/opt/llm/db/eventbus.sqlite` (`db_path` in `config/eventbus.toml`), a database directory that is not the deployment root.

## Problem
Steps 2, 4b, 5 and 6 use bare relative names such as `workflow.sqlite`, and no step names the directory to run them in. Step 6 puts the two `rm -f` lines in the block whose comment says to run from the deployment root. Run there, `rm -f` removes nothing and exits 0, `cp` fails or copies into the wrong directory, and `sqlite3 workflow.sqlite "PRAGMA integrity_check;"` creates an empty database and prints `ok`, so the procedure appears to succeed while the corrupted file the services open is unchanged (probe at plan time, checked in Step 2).

## Reason for Change
The procedure is used during an incident; a step that appears to succeed while changing nothing can lead the operator to restart the services on a corrupted database.

## Implementation Intent
Keep the procedure and its order. Define the two configured database paths once as absolute shell variables that fail when unset, and use them in every command that touches a database file, so no command depends on the current directory. Keep the Python commands as a separate block that states the deployment root and `PYTHONPATH`.

## Requirements
- `REQ-001`: Section 7.1 defines `WORKFLOW_DB` and `EVENTBUS_DB` once, before Step 2, with the `${NAME:?message}` form, and states that the configured `workflow_db_path` and eventbus `db_path` are authoritative.
- `REQ-002`: The commands of Steps 2, 4b, 5 and 6 that name a database file or its `-wal`, `-shm` or `.corrupted` companions use those variables instead of a bare name.
- `REQ-003`: The Step 4b quarantine directory is created next to the configured databases by absolute path, and the Step 2 `.corrupted` copies are written next to each database.
- `REQ-004`: Step 6 separates the file removal (variables) from the schema commands, which keep the statement that they run from the deployment root with `PYTHONPATH` set; the Python command still recreates `workflow.sqlite` at the configured path.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify: add the path definition before Step 2 and rewrite the command blocks of Steps 2, 4b, 5 and 6 of section 7.1 to use it, splitting the Step 6 block. | The blocks use bare relative names and one block mixes the removal with deployment-root commands. | REQ-001, REQ-002, REQ-003, REQ-004 / AC-1, AC-2, AC-3, AC-4 | `cp workflow.sqlite workflow.sqlite.corrupted`, `QUARANTINE_DIR="./recovery_quarantine_..."`, `rm -f workflow.sqlite ...` and the comment `# From the deployment root` in one block (checked in Step 2); `workflow_db_path = "/opt/llm/db/workflow.sqlite"` and `db_path = "/opt/llm/db/eventbus.sqlite"` (checked in Step 2) | N/A: documentation; the gates and the manual run of Phase 2 are the test | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `config/agent.toml` | It defines `workflow_db_path`, the authoritative workflow path. | REQ-001 |
| `config/eventbus.toml` | It defines `db_path` for the EventBus store. | REQ-001 |
| `scripts/eventbus/db_tools.py` | `ensure` and `path` read the EventBus path from its config file, independent of the current directory. | REQ-004 |
| `scripts/shared/runtime_paths.py` | `resolve_config_dir` shows that `ConfigLoader` does not depend on the current directory. | REQ-004 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): No command block in section 7.1 names a database file by a bare relative name; every such command uses `"$WORKFLOW_DB"` or `"$EVENTBUS_DB"` (checked with `rg` over the section).
- `AC-2` (`REQ-003`): The quarantine directory and the `.corrupted` copies are created by absolute path beside the configured databases.
- `AC-3` (`REQ-001`, `REQ-002`, `REQ-004`): Following Steps 2, 4b, 5 and 6 as written in a shell started in a temporary deployment root, against a temporary database directory, changes only the files in that directory, and an unset variable stops the first command.
- `AC-4` (`REQ-004`): The Step 6 Python command still recreates `workflow.sqlite` at the configured path of a temporary configuration, and `uv run python tools/run_validation_gates.py` passes.

## Tests
- `REQ-001`..`REQ-004`: manual run of the documented blocks in a temporary layout (`root/`, `db/`, a temporary `LLMAGENT_CONFIG_DIR`), never against `/opt/llm` (Phase 2).
- The documentation validation gates run the structural checks.

## Documentation Impact
The change is itself the documentation change: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` section 7.1 (selected through `docs/00_index.md` DB references). No other document names these commands (`rg -n "recovery_quarantine|workflow.sqlite.corrupted" docs`, checked in Step 3).

## Assumptions
- The deployment root and the database directory are the ones of the shipped configuration files; the document states the configured paths as authoritative instead of fixing one location.
- Judgment call (owner decision, adopted under the owner's standing instruction to examine such items and proceed with the recommended option): the Issue offers either `cd` into the database directory or path-independent commands. Absolute variables are chosen because the two databases may sit in different directories (two separate configuration keys), a `cd` changes state that later steps inherit, and `${NAME:?}` makes a missing value fail before any file is touched.
- Overlap judgment: the dbref004 and dbref008 Plans change other paragraphs of section 7; compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | What the Step 6 schema commands report when they open a corrupted database that was not removed. | No run against a deliberately corrupted file. | Not decision-bearing: with absolute paths the removal always acts on the configured file; observe it in Phase 2 if convenient. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: one documentation file, no interface or schema change.
- Plan-time probe (temporary layout `root/`, `db/`, checked in Step 2): from `root/`, `rm -f workflow.sqlite ...` exits 0 and leaves `db/workflow.sqlite`, `cp workflow.sqlite ...` fails, and `sqlite3 workflow.sqlite "PRAGMA integrity_check;"` creates an empty file and prints `ok`.
- Definition block, placed at the start of Step 2 (one shell for Steps 2 to 6): `WORKFLOW_DB="${WORKFLOW_DB:?set to the configured workflow_db_path}"` and `EVENTBUS_DB="${EVENTBUS_DB:?set to the db_path of the EventBus configuration (python -m eventbus.db_tools path prints it)}"`, with one sentence that these configured paths are authoritative.
- Command forms: `cp "$WORKFLOW_DB" "$WORKFLOW_DB.corrupted"`; sidecars `"$WORKFLOW_DB-wal"`; `QUARANTINE_DIR="$(dirname "$WORKFLOW_DB")/recovery_quarantine_$(date -u +%Y%m%d_%H%M%S)"` and the Step 4b loop over the two variables; Step 5 `cp ... "$WORKFLOW_DB"` and `sqlite3 "$WORKFLOW_DB"`; Step 6 first block `rm -f "$WORKFLOW_DB" "$WORKFLOW_DB-wal" "$WORKFLOW_DB-shm"` (and the same for EventBus), second block with the deployment-root comment and the two unchanged `uv run` commands.
- Rejected: `cd "$DB_DIR"` once, because the two stores may be in different directories and the directory change would silently apply to the Python block.
- Step order, step text, and the Python commands are unchanged; the quarantine directory keeps its name pattern.
- Fallout check (checked in Step 3): not affected: documentation file, no module size, skill size, pinned count, tool inventory, or generated block applies; `rg` finds no other document that names these commands.

## Implementation steps
1. **Phase 1: Rewrite the command blocks**
   - [ ] Add the path definition at the start of Step 2 and rewrite the blocks of Steps 2, 4b and 5 of section 7.1 of `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` (`REQ-001`, `REQ-002`, `REQ-003`).
   - [ ] Split the Step 6 block of `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` into the removal block and the deployment-root block (`REQ-002`, `REQ-004`).
2. **Phase 2: Verification**
   - [ ] Run the documented blocks in a temporary layout and run the `rg` check of `AC-1` for `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` (`REQ-001`, `REQ-002`, `REQ-003`).
   - [ ] Run `uv run python tools/run_validation_gates.py` for `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` (`REQ-004`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Integration (manual commands) | Run the documented blocks with `WORKFLOW_DB`, `EVENTBUS_DB` in a temporary `db/` directory from a different `root/` directory | Only files in `db/` change; an unset variable stops the first command | Current blocks from `root/`: `rm -f` removes nothing, `sqlite3` prints `ok` on a new empty file |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Integration (manual command) | `LLMAGENT_CONFIG_DIR={tmp}/cfg PYTHONPATH=scripts uv run python -c '{Step 6 line}'` | Exit 0; `workflow.sqlite` created at the temporary configured path | Not run (command unchanged since dbref011) |
| `docs/` | Search | `rg -n "^(cp\|sqlite3\|rm -f\|mv) .*[^$\"]\b(workflow\|eventbus)\.sqlite" docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | No match in section 7.1 | Matches in Steps 2, 4b, 5 and 6 |
| `docs/` | Checkers | `uv run python tools/run_validation_gates.py` | All applicable gates pass | Pass |

`diff-cover`: N/A: no scripts/ Python target.

## Risks
- **Risk**: An operator opens a new shell between steps and the variables are lost. → **Mitigation**: the definition sentence says one shell for Steps 2 to 6, and the `${NAME:?}` form stops the first command that needs them.
- **Risk**: The variables point at a wrong but existing path. → **Mitigation**: the text says the configured paths are authoritative and names the two keys and `python -m eventbus.db_tools path`.
- **Risk**: A concurrent edit of section 7 by the dbref004 or dbref008 Plan conflicts textually. → **Mitigation**: those edit other paragraphs; apply the changes one after another and re-read the section before editing.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the command blocks | Completed | — | 20261223-171148 |  |
| 2 | Verification | Completed | — | 20261223-171148 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-170508_1_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-102153_dbref014_recovery-procedure-working-directory.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-165331
- **Evidence revision**: ba01197eb7af3a94dec77265d4a88ef8fc1bbc52
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; Constraints (configured paths authoritative) | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 1 | AC-1 | Manual run in a temporary layout; rg check of AC-1 | Derived from confirmed evidence |
| REQ-002 | Problem; Required Changes (state the directory of every command) | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 1, 2 | AC-1, AC-3 | Manual run in a temporary layout; rg check of AC-1 | Confirmed by repository evidence |
| REQ-003 | Required Changes (quarantine directory and `.corrupted` copies) | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 1, 2 | AC-2 | Manual run in a temporary layout | Confirmed by repository evidence |
| REQ-004 | Required Changes (separate the Step 6 removal); Acceptance Criteria (Python command) | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 1, 2 | AC-3, AC-4 | Step 6 command against a temporary configuration; validation gates | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-170508 -->
