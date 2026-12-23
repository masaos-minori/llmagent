## Goal
- Describe the changed behavior of the two tools.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/TOOL_DESCRIPTIONS.md`.
- Out of scope: Other rows; no catalog row for the private `_workitem_route.py` (the sync checker reports no issue).

## Assumptions
- Docs-only row; byte ceilings checked with `tools/check_skill_size.py`.
- Record: the user decided on 2026-12-23 to skip the trial (former REQ-005) and to hold the per-file items in an optional `### Direct route details` section; the Plan was amended accordingly. This document was written after the change was applied, so it records what was done and why.

## Design decisions
- One small addition, outside the fenced skeleton where the file has one.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
Edit the `check_workitem_structure.py` rows (`direct-route` finding) and the `close-plan` bullet of the `manage_workitem_stage.py` subcommands.

### Method
`Edit`/`Write` of instruction text.

### Details
Names the entry condition, the details bullet format, and the `close-plan` refusal with its `--force --reason` override.

## Compatibility considerations
N/A: instruction text only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`: no issues; gates: no Fail.

## Completion criteria
- `AC-1`, `AC-3`: the catalog describes both behaviors.

## Out of Scope
- Other rows; no catalog row for the private `_workitem_route.py` (the sync checker reports no issue).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation gates (`tools/run_validation_gates.py`) | Completed | — | — | Docs-only row: no test step |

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
- **Requirement ID**: REQ-001, REQ-003
- **Source issue**: issues/20261222-225611_wfflow001_skip-procedure-small-tasks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231318_wfflow001_skip-procedure-small-tasks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094607
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
