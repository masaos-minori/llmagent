## Goal
- `REQ-006` (documentation of the hint lines): the detector's row and its "Stale detector rules" section describe them.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the detector's row of the tool index (about line 225) and the "Stale detector rules" section (about lines 436-452). Other rows belong to the sibling Plans.

## Assumptions
- Compatible with the sibling Plans, which edit other rows of this file.

## Design decisions
- One clause in the row and one bullet in the section; the section bullet lists the eight kinds with the fix each names, by short paraphrase.

## Alternatives considered
- N/A: wording only.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. In the detector's row, after "The CLI reports the result by exit code (1 if stale)", add that a stale result's output ends with one `hint (kind): text` line per distinct finding kind and that exit codes and records are unchanged.
2. In the "Stale detector rules" section add a bullet "Fix hints" that states the line format, the once-per-kind and first-seen-order rules, that a kind outside the table prints none, and the fix each of the eight kinds names.

### Method
- Locate with `rg -n "detect_stale_references.py" tools/TOOL_DESCRIPTIONS.md` and the section heading `## Stale Detector Rules`.

### Details
- Do not edit the "Import references" bullet (its wording is `issues/20261218-102245_stale002_import-coverage-wording.md`).

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py` after `git add -N` of any new file.

## Completion criteria
- `AC-7` of the Plan.

## Out of Scope
- Other rows and sections.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the row and the section | Completed | 20261218-110241 | 20261218-113720 | Files: tools/TOOL_DESCRIPTIONS.md (detector row, Fix hints bullet) |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261218-113720 | 20261218-113720 | N/A: documentation-only change; replaced by run_validation_gates.py (pass), check_module_size/check_skill_size/check_skills_references/check_tool_descriptions_sync as applicable |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261217-195114_wfimp003_new-marker-guidance.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-101325_wfimp003_new-marker-guidance.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-102835
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
