## Goal
Record the new shared rule module and the two behavior changes in the tool inventory (REQ-007 keeps the inventory aligned with what the tools now do).

## Scope
**Release unit**: N/A: not part of a release unit

`tools/TOOL_DESCRIPTIONS.md` only; three table rows.

## Assumptions
- `tools/check_tool_descriptions_sync.py` requires every `tools/*.py` file to have a row, and private `_`-prefixed tools are excluded from the `<verb>_<target>` naming rule but not from the inventory (Plan Assumptions).
- The `_workitem_*` rows form one contiguous Shared base cluster (rows 87-101), and `_workitem_markdown.py` (line 100) is the row that also serves the generator.
- The `check_workitem_structure.py` row (line 174) enumerates its finding categories, and the `generate_workitem.py` row (line 302) states its naming convention.

## Design decisions
- Place the new row inside the `_workitem_*` cluster rather than at the end of the Index, so the Shared base group stays one contiguous block as the sibling rows are.
- Extend the two existing rows in place instead of adding prose sections: the file's behavior descriptions live in table cells only.

## Alternatives considered
N/A: the Plan fixed the approach (REQ-007).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Insert one row after the `_workitem_markdown.py` row (line 100), category `Shared base`: `tools/_workitem_slug_rules.py` owns the Issue filename slug rule (the canonical slug regex, the four-word cap, `normalize_issue_slug`, the three-part Issue filename parser, and the `filename-slug` finding builder) shared by `generate_workitem.py` and `check_workitem_structure.py`.
2. Extend the `generate_workitem.py` row (line 302): `slugify_title` now normalizes the title through that shared rule (separator mapping plus truncation at four words) and refuses a title that yields an empty slug.
3. Extend the `check_workitem_structure.py` row (line 174): add `filename-slug` to the listed categories, stating it reports a non-archived `issues/` filename whose slug is outside the rule and excludes `issues/done/`, the companion names, and names with no id segment.

### Method
- Row-level edits only: no new heading, no change to the `## Index` column format, no reordering of other rows.

### Details
- The category list in the row 174 cell currently names `template-leftover`, `status-value`, `plain-path-citation`, `first-line-not-heading`, and `generated-at-invalid`; `filename-slug` joins that list.
- Do not state that `tools/generate_issue_batch.py` changed: it keeps its own refusal, and its row already describes it.

## Compatibility considerations
N/A: documentation-only; the sync checker's expectations are satisfied by adding the row procedure 02 creates.

## Security considerations
N/A: inventory text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/check_workitem_structure.py --file implementations/20261211-173605_06_tools_TOOL_DESCRIPTIONS.md.md`.

## Completion criteria
- The new module has a row and `tools/check_tool_descriptions_sync.py` exits 0 (`AC-7`).
- The two behavior rows state the normalization and the new category (`AC-7`).

## Out of Scope
- No file under `docs/`: the Plan's Documentation Impact records that no `docs/00_index.md` task-scope row applies.
- `skills/issue-creator/SKILL.md`, which stays the authoritative authoring rule.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `_workitem_slug_rules.py` row to the Shared base cluster | Completed | 20261211-185744 | 20261211-185744 | Files: tools/TOOL_DESCRIPTIONS.md |
| 2 | Extend the `generate_workitem.py` and `check_workitem_structure.py` rows | Completed | 20261211-185744 | 20261211-185744 | Files: tools/TOOL_DESCRIPTIONS.md |
| 3 | Run `tools/check_tool_descriptions_sync.py` and the validation gates | Completed | 20261211-185744 | 20261211-185745 | Files: tools/TOOL_DESCRIPTIONS.md check_tool_descriptions_sync: No issues found (exit 0); expected transient red (procedure 02 file undocumented) resolved; structure --file clean; full suite (cycle): 19281 passed 1 skipped after one timeout retry, recorded in Failure Log |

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
- **Requirement ID**: `REQ-007` (inventory the new module and the two behavior changes)
- **Source issue**: issues/20261211-104220_toolslug001_validate-issue-filename-slugs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-171702_toolslug001_validate-issue-filename-slugs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-173605
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
