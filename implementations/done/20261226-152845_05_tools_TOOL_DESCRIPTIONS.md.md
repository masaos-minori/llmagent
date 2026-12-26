## Goal
State the Plan-backed exception in the "Stale Detector Rules" section of the tool reference (`REQ-004`: rule text).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `new_target_dir_missing` hint sentence and the parent-directory bullet of "Stale Detector Rules". The detector's row in the tool table is unchanged (it does not mention the directory rule).

## Assumptions
- Three other Frozen Plans (taxyrule001, impcyc001, procmut001) edit other rows of this file; no line is shared (Plan Assumptions).

## Design decisions
- Mirror the hint text of `_FIX_HINTS` in `tools/detect_stale_references.py` in short form.

## Alternatives considered
N/A: a wording change.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. In the "Fix hints" bullet, change "`new_target_dir_missing`: `(new)` needs an existing directory." to "`new_target_dir_missing`: `(new)` needs an existing directory or a `Create` row for that exact path in the source Plan."
2. In the "`(new)` marker on the target file" bullet, change "the parent directory must exist (if absent, `new_target_dir_missing`)" to "the parent directory must exist, unless the procedure's source Plan (`plans/` or `plans/done/`, by the `Source plan` file name) has a `Create` row for that exact path (otherwise `new_target_dir_missing`); the same holds for a companion".

### Method
- Edit the two lines in place.

### Details
N/A: two sentences.

## Compatibility considerations
N/A: documentation.

## Security considerations
N/A: documentation.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` reports no issue; `uv run python tools/generate_reference_table.py --check` reports no drift.

## Completion criteria
- Both sentences name the exception and the two checks pass.

## Out of Scope
- Other rows and sections of the file.

- The detector's other checks (symbols, imports, line citations, `# Before:` blocks), creating directories from any tool, and the binmod001 Plan and its procedures (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the hint sentence and the parent-directory bullet | Completed | 20261226-154109 | 20261226-154109 |  |
| 2 | Run the description sync and reference table checks | Completed | 20261226-154109 | 20261226-154109 |  |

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
- **Requirement ID**: `REQ-004` (rule text)
- **Source issue**: issues/20261226-151338_stalenewdir001_new-package-target-dir.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-151927_stalenewdir001_new-package-target-dir.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-152845
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
