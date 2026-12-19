## Goal
Replace the `Import references` bullet of the "Stale detector rules" section (line 448) so it states the same trailing-context rule as the detector's docstring, keeping the sentence that mentions inside prose are out of scope (`REQ-003` tool-description wording).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- No test asserts the bullet's text or the section's bullet count; `tools/check_tool_descriptions_sync.py` compares file names against the document, not prose (Plan Design, checked in Step 3).
- `tools/TOOL_DESCRIPTIONS.md` is not covered by the size gate (`check_skill_size.py --headroom` reports "not covered by the size gate"), so the slightly longer bullet needs no size accounting.

## Design decisions
- The bullet states the canonical rule sentence recorded in the Plan's Design, in bullet-length form, and keeps the existing "Mentions inside prose are out of scope." sentence verbatim; the docstring in `tools/detect_stale_references.py` (document `implementations/20261219-113912_01_tools_detect_stale_references.py.md`) carries the same rule, which is what keeps the three places from drifting apart again.

## Alternatives considered
N/A: the Plan records the rejected alternative of restating the full rule in every place; the bullet keeps the short form plus the trailing-context cases.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Replace the bullet at line 448, currently reading "Import references: only import statements that start at the beginning of a line are checked. Mentions inside prose are out of scope.", with the same rule stated with its trailing-context conditions: checked when the text ends after the line-leading statement, a `#` comment follows, or the next line starts a `#` heading; not checked when ordinary text, another list item, or a closing code fence follows.
2. Keep the trailing sentence "Mentions inside prose are out of scope." unchanged.

### Method
One-bullet wording replacement in a hand-maintained inventory document; no other bullet, heading, or section changes.

### Details
Stay inside the single bullet's line(s); if the replacement wraps to a second line, keep it inside the same bullet item under the same indentation as its neighboring bullets in the "Stale detector rules" section (section heading at line 439).

## Compatibility considerations
N/A: no test pins the bullet text and no tool compares its prose.

## Security considerations
N/A: documentation wording only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/check_skills_references.py` exit 0 (AC-4).
- `rg -n "start of a line|beginning of a line" tools/detect_stale_references.py tools/TOOL_DESCRIPTIONS.md`: the bullet no longer claims the line-leading rule without the trailing-context condition (AC-1).
- `git diff --name-only` lists only `tools/detect_stale_references.py` and `tools/TOOL_DESCRIPTIONS.md` (AC-2).

## Completion criteria
The bullet states the same rule as the detector's docstring and `_IMPORT_RE` behavior; the prose-scope sentence is preserved; both gate commands pass.

## Out of Scope
Every other bullet and section of `tools/TOOL_DESCRIPTIONS.md`; the detector module itself (covered by `implementations/20261219-113912_01_tools_detect_stale_references.py.md`); any file under `tests/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-123340 | 20261219-123353 | `REQ-003` Files: tools/TOOL_DESCRIPTIONS.md |
| 2 | Run the validation plan commands (inventory and cross-reference gates, wording sweep) | Completed | 20261219-123423 | 20261219-152740 | Docs-only row: documentation checkers per `rules/tool-gates.md`. Step 3e: check_tool_descriptions_sync and check_skills_references Pass, wording sweep clean (only the detector symbol-rule comment hit remains), run_validation_gates Pass. Step 5-6: N/A changed file is the Reference doc of the tools/ task-scope row, no docs/*.md edit Batch end-of-run validation: filtered full parallel suite 10 consecutive runs each 20160 passed 1 skipped; check_tool_descriptions_sync and check_skills_references No issues found; run_validation_gates Pass |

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
- **Requirement ID**: `REQ-003` (tool-description bullet wording)
- **Source issue**: issues/20261218-102245_stale002_import-coverage-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-081239_stale002_import-coverage-wording.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-113912
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
