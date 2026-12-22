## Goal
Document the `--columns` keys of `tools/generate_requirement_traceability.py` (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `## Notes` section of the template.

## Assumptions
- No other active Plan targets this file.

## Design decisions
- Document the keys in the template because `skills/issue-to-plan/workflow.md` has no size headroom.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`templates/requirement-traceability.md`

### Procedure
Add one bullet at the end of `## Notes`.

### Method
Edit Markdown text only.

### Details
- `--columns FILE` reads a JSON object keyed by Requirement ID. Each value is an object with string keys `source`, `status`, `test` (`_COLUMN_KEYS`).
- `source` fills Source Issue section or evidence, `status` fills Status, `test` fills Test or validation item.
- Only an empty cell, or a cell equal to `N/A`, is filled (`apply_columns`). An unknown key is refused.
- Confirm the key-to-cell mapping against `_AUTHOR_CELLS` before writing.

## Compatibility considerations
N/A: added note only.

## Security considerations
N/A: instruction text only; no runtime input.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py`.

## Completion criteria
The template names the three keys (AC-4).

## Out of Scope
Changing the tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-234214 | 20261222-234214 | Files: templates/requirement-traceability.md |
| 3 | Run `uv run python tools/run_validation_gates.py` | Completed | 20261222-234214 | 20261222-234214 | Full suite 20369 passed, 3 failed (pre-existing host failures: mdq allowed_dirs /opt/llm/docs absent, wfflow002); gates pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261222-234214 | 20261222-234214 | N/A: no docs/00_index.md task-scope mapping |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261222-225615_wfflow005_align-workitem-tools-templates.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231132_wfflow005_align-workitem-tools-templates.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-233141
- **Related target files**: `templates/requirement-traceability.md`
