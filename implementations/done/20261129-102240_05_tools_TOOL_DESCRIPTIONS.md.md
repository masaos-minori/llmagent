## Goal
- Update the `fill_affected_areas.py` and `audit_plan_target_paths.py` rows of `tools/TOOL_DESCRIPTIONS.md` to the leading-keyword rule (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/TOOL_DESCRIPTIONS.md` only.

## Assumptions
- Rows 1 and 3 are implemented first. The two rows are the ones that begin `| `fill_affected_areas.py` | `plans/*.md` |` and `| `audit_plan_target_paths.py` | `plans/*.md` (excluding`.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 9 unchanged, 0 changed); the Plan's line citations were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan edits only the two rows named in row 5, a compatible overlap (the adrr012 Plan is a Draft).

## Design decisions
- Replace only the rule phrases; keep every other sentence of both rows.

## Alternatives considered
N/A: wording-only change.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
Edit the two table rows in place.

### Method
Use Edit with the exact old phrase of each row.

### Details
- `fill_affected_areas.py` row: replace `(`create`/`new`/`generated` is Create, `delete`/`remove` is Delete, otherwise Modify)` with `(a cell that starts with `create`, `new`, `generate`, or `generated`, or names a `new file`, `new module`, or `(new)`, is Create; `delete`/`remove` is Delete; otherwise Modify)`.
- `audit_plan_target_paths.py` row: replace ``cell contains `create`, `new`, `generated`, `manifest;`, or `registry;`;`` with ``cell starts with `create`, `new`, `generate`, or `generated`, names a `new file`, `new module`, or `(new)`, or contains `manifest;` or `registry;`;``.

## Compatibility considerations
N/A: documentation text; no consumer parses these phrases.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.

## Completion criteria
Both rows state the leading-keyword rule and the sync checker exits 0.

## Out of Scope
- Other rows of the file (parallel Plans edit them).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the two rule phrases | Completed | 20261129-103600 | 20261129-103600 | Changed tools/TOOL_DESCRIPTIONS.md (two rows) |
| 2 | Run `tools/check_tool_descriptions_sync.py` | Completed | 20261129-103600 | 20261129-103600 | check_tool_descriptions_sync passes |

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
- **Requirement ID**: `REQ-005` (describe the rule)
- **Source issue**: issues/20261127-120102_flowopt004_change-hint-word-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-101701_flowopt004_change-hint-word-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-102240
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
