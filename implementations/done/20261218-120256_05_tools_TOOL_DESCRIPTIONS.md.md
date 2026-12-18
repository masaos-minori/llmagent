## Goal
- `REQ-007` (tool rows): add the index row and the detail row for `propose_step_mapping.py`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one row in the tool index table (near `close_procedures_batch.py`) and one row in the detail table (near `check_plan_target_rows.py`). Other rows belong to sibling Plans.

## Assumptions
- Compatible with the Plans for wfimp006, wfimp007, and wfimp008, which edit or add other rows. `tools/check_tool_descriptions_sync.py` requires a row for each `tools/*.py` and drift between the two tables.

## Design decisions
- Mirror the neighboring read-only work-item rows: purpose, arguments, output, exit codes, and the workflow step that uses it.

## Alternatives considered
- N/A: documentation only.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Add to the index table, in the same alphabetical or grouped position as its neighbors, `| \`propose_step_mapping.py\` | Work item | ...|`: read-only; for one Plan prints per `Implementation steps` item the cited target paths, the verdict `mapped`, `unmapped`, or `uncertain`, the reason, and the `manage_workitem_stage.py set-step-status` command, and lists target rows no mapped step modifies as `Plan Gap candidate`; an `uncertain` step gets no command; `--format json` gives a stable shape; exit 0 when nothing is uncertain or uncovered, 1 otherwise, 2 usage error; writes nothing.
2. Add the detail row: input (one Plan under `plans/`, `implementations/` read for the status choice), the classification rules (first verb of each checklist item, mixed items uncertain, companion maps to the owner row, status from document location), the JSON keys (`step`, `verdict`, `cited`, `owners`, `reason`, `status`, `command`, and the `gaps` list), the use (`plan-to-implementation-procedure` Step 4), and the command line `uv run python tools/propose_step_mapping.py plans/{plan}.md [--format json] [--root DIR]`.

### Method
- Locate the neighbors with `rg -n "check_plan_target_rows.py|close_procedures_batch.py" tools/TOOL_DESCRIPTIONS.md`; copy the column layout of the closest read-only row; run `uv run python tools/check_tool_descriptions_sync.py` after the edit.

### Details
- Do not edit other rows. Match the tool names the sync checker reads (the file name in backticks in the first cell).

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py` after `git add -N` of the new tool and test files.

## Completion criteria
- `AC-8` of the Plan: both rows exist and the sync checker passes.

## Out of Scope
- Rows of other tools; the tool itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the index row and the detail row | Completed | 20261218-124426 | 20261218-124426 | Files: tools/TOOL_DESCRIPTIONS.md, tools/check_tool_descriptions_sync.py (verb propose added: out-of-plan fallout, owner approved) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-124426 | 20261218-124426 |  |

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
- **Requirement ID**: `REQ-007`
- **Source issue**: issues/20261217-195116_wfimp005_step-mapping-proposal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-114701_wfimp005_step-mapping-proposal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120256
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
