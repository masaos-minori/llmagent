## Goal
- `REQ-005` (module-size ceiling): re-record the detector's row to the accepted size after the seq 01 change.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one row of `tools/detect_stale_references.py` (line 6, tab-separated name and size).

## Assumptions
- Run after the seq 01 document is implemented; the value is the measured size, not an estimate. The owner decision on raising this ceiling is the Plan's UNK-02 and is visible at Plan review.

## Design decisions
- The number becomes `wc -c < tools/detect_stale_references.py` exactly, so the ceiling equals the accepted size. The file has no comment lines, so only the number changes.

## Alternatives considered
- N/A: a new module for the table would add a file outside the Plan.

## Implementation
### Target file
`tools/check_module_size_tools_baseline.txt`

### Procedure
1. Measure `wc -c < tools/detect_stale_references.py`.
2. Replace the number of the detector's row with it; keep the name, the tab, and every other row.

### Method
- `rg -n "detect_stale_references" tools/check_module_size_tools_baseline.txt` shows the row (line 6).

### Details
- Do not touch another row.

## Compatibility considerations
- N/A: a ceiling number.

## Security considerations
- N/A: a ceiling number.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no violation, and the row equals the measured size.

## Completion criteria
- `AC-6` (module-size part) of the Plan.

## Out of Scope
- Any other baseline row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-record the row | Completed | 20261218-110233 | 20261218-110241 | Files: tools/check_module_size_tools_baseline.txt (detect_stale_references.py 40812 -> 43077) |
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
- **Related target files**: `tools/check_module_size_tools_baseline.txt`
