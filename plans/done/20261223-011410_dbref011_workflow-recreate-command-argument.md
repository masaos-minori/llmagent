## Goal
- Make the documented command that recreates `workflow.sqlite` in the manual recovery procedure run successfully.

## Priority
High

## Scope
- **In-Scope**: Replace the failing command in Step 6 of section 7.1 of `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`; confirm that no other document uses the same call form.
- **Out-of-Scope**: Changing the signature of `create_workflow_schema()`; running any command against real databases or `/opt/llm`; other statements about schema creation in other `docs/41_db/` files.
- **Dependencies**: N/A: none

## Background
Section 7.1 Step 6 is the last-resort recovery for a corrupted `workflow.sqlite` / `eventbus.sqlite` with no valid backup. The command before the failing one removes the database files.

## Problem
`scripts/db/create_schema.py` defines `create_workflow_schema(db_config: DbConfig)`. The document runs `create_workflow_schema()` with no argument, which raises `TypeError` after the operator has already removed the files.

## Reason for Change
The command runs during an incident, right after the corrupted files are removed.

## Implementation Intent
Keep the step limited to the workflow database and pass the configuration explicitly, as `create_schema.py`'s own entry block does. Do not use `python -m db.create_schema`: it also creates or validates the rag and session databases, which is wider than this step.

## Requirements
- `REQ-001`: Step 6 recreates the workflow database with a command that passes a `DbConfig` built from `agent.toml`.
- `REQ-002`: No document under `docs/` contains another call of a `create_*_schema` function in the failing no-argument command form.
- `REQ-003`: The documented command requires no code edit and creates no database outside the configured paths.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify the `python -c` line of section 7.1 Step 6 to pass `build_db_config(ConfigLoader().load("agent.toml"))`. | The documented command raises `TypeError`. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2` | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` line 116 `create_workflow_schema()`; `scripts/db/create_schema.py` `def create_workflow_schema(db_config: DbConfig)` (checked in Step 2) | `N/A: documentation only` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/create_schema.py` | Signature and the entry block that shows the configuration load. | `REQ-001` |
| `scripts/db/config.py` | `build_db_config()` requires `sqlite_vec_so`; `DbConfig` rejects empty database paths. | `REQ-001`, `REQ-003` |
| `scripts/shared/config_loader.py` | `ConfigLoader().load()` resolves the config directory. | `REQ-003` |
| `scripts/shared/runtime_paths.py` | `LLMAGENT_CONFIG_DIR` points the command at a temporary configuration. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-003`): The exact command written in the document exits 0 with `LLMAGENT_CONFIG_DIR` set to a temporary configuration, and creates `workflow.sqlite` only.
- `AC-2` (`REQ-002`): `rg -n "create_(workflow|rag|session)_schema\(\)'" docs` returns no match, and every other hit of `python -c .*create_` in `docs/` passes an argument.

## Tests
- `REQ-001`, `REQ-003`: Manual run of the documented command against a temporary configuration under a scratch directory. The temporary `agent.toml` holds `rag_db_path`, `session_db_path`, `workflow_db_path` (all under the scratch directory) and `sqlite_vec_so`.
- `REQ-002`: The `rg` command of `AC-2`.
- No pytest file changes.

## Documentation Impact
This Plan is the documentation change: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` (`REQ-001`).

## Assumptions
- The surrounding comment (run from the deployment root with `PYTHONPATH` set to the deployed scripts directory) stays valid for the new command.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: one documentation file, no interface or schema change.
- Replacement line: `uv run python -c 'from db.config import build_db_config; from shared.config_loader import ConfigLoader; from db.create_schema import create_workflow_schema; create_workflow_schema(build_db_config(ConfigLoader().load("agent.toml")))'`
- Verified at plan time against a temporary configuration: the line above exits 0 and creates only `workflow.sqlite`. The current line fails with `TypeError`.
- Other documents: `rg` over `docs/`, `scripts/`, `rules/`, `skills/`, `tools/` found no other no-argument command form. Hits in `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` and `docs/90_deployment/deployment_01_deployment.md` name the functions in prose only.
- Path references: skill size and module size gates do not apply.

## Implementation steps
1. **Phase 1: Correct the recovery command**
   - [ ] Replace the `python -c` line of section 7.1 Step 6 with the line in Design (`REQ-001`; `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`).
2. **Phase 2: Verification**
   - [ ] Run the documented line against a temporary configuration, never against `/opt/llm` (`REQ-003`; `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`).
   - [ ] Run the `rg` check of `AC-2` and `uv run python tools/run_validation_gates.py` (`REQ-002`; `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Integration (manual command) | `LLMAGENT_CONFIG_DIR={tmp}/cfg PYTHONPATH=scripts uv run python -c '{documented line}'` | Exit 0; only `workflow.sqlite` created | Recommended line: exit 0. Current line: `TypeError` |
| `docs/` | Search | `rg -n "create_(workflow\|rag\|session)_schema\(\)'" docs` | No match | 1 match (db_06 line 116) |
| `docs/` | Checkers | `uv run python tools/run_validation_gates.py` | All applicable gates pass | Pass |

`diff-cover`: N/A: no scripts/ Python target.

## Risks
- **Risk**: An operator runs the command from a directory without the deployed configuration and recreates the database at an unexpected path. → **Mitigation**: The command loads `agent.toml` through `ConfigLoader`, the same resolution the agent uses; the existing comment states the working directory and `PYTHONPATH`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct the recovery command | Completed | — | 20261223-102038 |  |
| 2 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-101955_01_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004410_dbref011_workflow-recreate-command-argument.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-011410
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem; Required Changes | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 1, 2 | AC-1, AC-2 | Documented command against temporary config | Confirmed by repository evidence |
| REQ-002 | Required Changes (check other documents) | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 1, 2 | AC-1, AC-2 | rg check of AC-2 | Confirmed by repository evidence |
| REQ-003 | Constraints | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 1, 2 | AC-1, AC-2 | Documented command against temporary config | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-101955 -->
