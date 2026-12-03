## Goal

Add the `retention` action to `DbAction`, the declared action set for the DB command group (REQ-012; AC-07).

## Scope
**Release unit**: run path

## Assumptions

- `DbAction` is the declaration of available actions; it is not read by the dispatch path. The reachable behavior comes from the subcommand spec (Plan row 13), the operation profile (Plan row 11), and the dispatch map (Plan row 15). This row only keeps the declared set consistent with what the command group accepts.
- The member value is `retention`, the same string the dispatch map passes to `_run_maintenance_job`.

## Design decisions

- Extending `DbAction` rather than `SessionAction` (`scripts/agent/commands/enums.py:56-62`): `SessionAction` lists the conversation-history actions, while the DB-facing actions under the session command group belong to `DbAction`, which already holds `PURGE` and `RECOVER`.

## Alternatives considered

N/A: single-member addition to an existing enum; no alternative placement keeps the action set in one source.

## Implementation
### Target file
`scripts/agent/commands/enums.py`

### Procedure
- Add `RETENTION = "retention"` to `DbAction` (`scripts/agent/commands/enums.py:37-47`) after `RECOVER`, in the position that keeps the destructive actions grouped.

### Method

- One member; no docstring change, no new enum.

### Details

- `DbAction` is rendered in the generated reference table at `docs/23_agent/agent_14_reference-api-subpackages-generated.md:49`, so the member addition must be regenerated there (Plan row 25) in the same change set.
- The class docstring stays "Actions available under the /db command group."; the plan does not restate the group naming, so no wording change is made here.

## Compatibility considerations

- No code imports `DbAction` today (`grep` over `scripts/` shows only the definition and the generated table), so the addition cannot break an existing comparison; the command-level test in Plan row 23 is what asserts the new action through the dispatch.

## Security considerations

N/A: declaration only; the approval authority is the operation profile (Plan row 11).

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Command dispatch | `uv run pytest tests/agent/commands/test_agent_cmd_session.py` | Pass after Plan row 23 adds the `retention` case |
| Toolchain gates | ruff, mypy, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |
| Generated reference table | `uv run python tools/generate_reference_table.py --check` | Pass after Plan row 25 regenerates the block |

## Completion criteria

`DbAction` contains `RETENTION` (new) with the value `retention`, and the generated reference table shows the class with the same docstring line it renders today.

## Out of Scope

- The subcommand spec and help string (Plan row 13) and the dispatch map (Plan row 15).
- The reference-table regeneration (Plan row 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `RETENTION` (new) to `DbAction` | Completed | — | 20261203-130826 | Plan Phase 3 Step 1 executed. Changed file: scripts/agent/commands/enums.py — RETENTION = "retention" added to DbAction after RECOVER, inside the destructive group before LIST. No docstring change. |
| 2 | Run the command test and the toolchain gates | Completed | — | 20261203-130826 | Depends on Plan rows 13, 15 Step 2 executed: ruff format and check pass; mypy primary scope Success (682 files); lint-imports 9 kept 0 broken; targeted pytest tests/agent/commands/test_agent_cmd_session.py and tests/agent/commands/test_command_registry_consistency.py = 95 passed; run_validation_gates.py Pass including generate_reference_table.py --check (no drift). The retention dispatch case is Plan row 23 own target file and is added in that cycle, so this run shows no regression rather than a new assertion. The generated table is unchanged because the agent_api manifest carries class name, signature, and summary only, not enum members, which is what the Details section predicted. |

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
- **Requirement ID**: `REQ-012` (the `retention` action in the declared DB action set)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/commands/enums.py`
