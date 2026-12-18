## Goal
- `REQ-005` (skill-size ceiling): re-record the workflow's row to the accepted size after the seq 05 change.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one row of `skills/plan-to-implementation-procedure/workflow.md` (line 28) and a comment line above it in the style of the existing rows.

## Assumptions
- Run after the seq 05 document; the value is the measured size. The owner decision on raising this ceiling is the Plan's UNK-02.

## Design decisions
- The number equals `wc -c < skills/plan-to-implementation-procedure/workflow.md`. Existing rows carry `# Re-recorded at {size} ({date}, {id}): {cause}` comment lines; add one with the cause (Step 3c reference to the names checklist, REQ-002) and the date from `date +%F`.

## Alternatives considered
- N/A: offsetting by removing other text would edit unrelated text.

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
1. Measure the workflow's size.
2. Replace the number of its row and add the comment line directly above the row.

### Method
- `rg -n "plan-to-implementation-procedure/workflow.md" tools/check_skill_size_baseline.txt` shows the row.

### Details
- Do not touch another row.

## Compatibility considerations
- N/A: a ceiling number.

## Security considerations
- N/A: a ceiling number.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py` reports no violation and `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow.md` shows 0 B of headroom (equal to the measured size).

## Completion criteria
- `AC-6` (skill-size part) of the Plan.

## Out of Scope
- Any other baseline row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-record the row and add the comment | Completed | 20261218-110222 | 20261218-110233 | Files: tools/check_skill_size_baseline.txt (row 33732 -> 33891 with a comment line) |
| 2 | Run the size gate | Completed | 20261218-113720 | 20261218-113720 | N/A: documentation-only change; replaced by run_validation_gates.py (pass), check_module_size/check_skill_size/check_skills_references/check_tool_descriptions_sync as applicable |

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
- **Source issue**: issues/20261217-195114_wfimp003_new-marker-guidance.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-101325_wfimp003_new-marker-guidance.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-102835
- **Related target files**: `tools/check_skill_size_baseline.txt`
