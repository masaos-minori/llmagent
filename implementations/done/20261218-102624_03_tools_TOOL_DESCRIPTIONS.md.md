## Goal
- `REQ-005` (documentation of the added check): the finalize rows of `tools/TOOL_DESCRIPTIONS.md` name the hook-scoped traceability run.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two finalize rows (the `finalize_procedures.py` row of the tool index and the `finalize_procedures.py` row of the detailed table). Other rows belong to the sibling Plans of wfimp003 and wfimp004.

## Assumptions
- Compatible with the sibling Plans that edit other rows of the same file: no ordering needed. The check described here is the one added by the `tools/finalize_procedures.py` procedure of this Plan.

## Design decisions
- Add one clause to each row; do not restate the tool's docstring.

## Alternatives considered
- N/A: wording only.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. In the index row, extend "Run the stale, structure, Plan coverage, and release-unit checks" with the traceability check of the active procedures.
2. In the detailed row, after the `--plan-coverage` run and before the release-unit sentence, add: `check_workitem_traceability.py --active-only --format json` once, keeping the findings of the Plan's active procedures in the categories the `workitem-traceability` hook gates on (`missing-source-file`, `target-file-mismatch`); unreadable output is one failing row; not run with `--include-done`.

### Method
- Locate both rows with `rg -n "finalize_procedures.py" tools/TOOL_DESCRIPTIONS.md` (about lines 158 and 382) and edit only them.

### Details
- Keep the row structure and the `OK:` line text as they are.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py` after `git add -N` of any new file; `git diff --stat -- skills/` shows no change.

## Completion criteria
- `AC-6` of the Plan: both rows name the added check, the sync checker passes, and `skills/` has no diff.

## Out of Scope
- Rows of other tools; `skills/plan-to-implementation-procedure/workflow.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the two finalize rows | Completed | 20261218-103941 | 20261218-104004 | Files: tools/TOOL_DESCRIPTIONS.md (rows of finalize_procedures.py in the index and the detail table) |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261218-104004 | 20261218-104004 | N/A: documentation-only change; replaced by run_validation_gates.py and check_tool_descriptions_sync.py (both pass); no docs/00_index.md task-scope row |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261217-195113_wfimp002_finalize-hook-parity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-100617_wfimp002_finalize-hook-parity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-102624
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
