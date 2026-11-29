## Goal
- Update the Delete wording in the `fill_affected_areas.py` description row (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/TOOL_DESCRIPTIONS.md` only.

## Assumptions
- Row 1 is implemented first. The row is the one that begins `| fill_affected_areas.py | plans/*.md |` in the Work Items description table.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 5 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- Replace one phrase and keep the rest of the row.

## Alternatives considered
N/A: wording-only change.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
One Edit on the row.

### Method
Use Edit with the exact old phrase.

### Details
In the `fill_affected_areas.py` description row replace `; `delete`/`remove` is Delete; otherwise Modify)` with `; a cell that starts with `delete` or `remove` and names a file (`file`, `module`, `script`, `tool`, `shim`, `document`) within five words, or the label `Delete`, is Delete; otherwise Modify)`.

## Compatibility considerations
N/A: documentation text.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.

## Completion criteria
The row states the Delete rule and the sync checker exits 0.

## Out of Scope
- Other rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the phrase | Completed | 20261129-143500 | 20261129-143500 | Updated the Delete wording of the fill_affected_areas.py description row |
| 2 | Run `tools/check_tool_descriptions_sync.py` | Completed | 20261129-143500 | 20261129-143500 | check_tool_descriptions_sync passes |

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
- **Requirement ID**: `REQ-004` (the Delete wording)
- **Source issue**: issues/20261129-101701_flowopt015_apply-the-leading-keyword-rule-to-the-delete-hint.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-131627_flowopt015_apply-the-leading-keyword-rule-to-the-delete-hint.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-140144
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
