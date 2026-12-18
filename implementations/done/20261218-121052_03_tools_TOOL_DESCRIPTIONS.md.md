## Goal
- `REQ-007` (tool rows): describe the shared block and defaults in the generator's two rows.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `generate_procedures_from_spec.py` index row and detail row. Other rows belong to sibling Plans.

## Assumptions
- Compatible with the Plans for wfimp005, wfimp006, and wfimp007, which add or edit other rows; `tools/check_tool_descriptions_sync.py` guards the two tables. Run after document 01 so the text matches the code.

## Design decisions
- Extend the existing sentences about the spec format; do not restate the code.

## Alternatives considered
- N/A: documentation only.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Index row: add that a spec may open with `<!-- shared: {Section} -->` (text appended once to the end of that section of every block; sections `Assumptions`, `Design decisions`, `Out of Scope`) and `<!-- default: {Section} -->` (text used when a block lacks the section; sections `Alternatives considered`, `Compatibility considerations`, `Security considerations`, `Rollback considerations`), and that a spec without them is unchanged.
2. Detail row: add the grammar (leading blocks only, one per section and kind, non-empty), the insertion and default positions (template order), that a block with its own heading overrides a default, the refusals (delimiter after a block, section outside the allowed set, duplicate, empty text, a shared text for a block without the section; exit 2, nothing written), and that a missing required section is still reported by the structure checker after the write.

### Method
- Locate with `rg -n "generate_procedures_from_spec.py" tools/TOOL_DESCRIPTIONS.md`; edit only the two rows; run `uv run python tools/check_tool_descriptions_sync.py`.

### Details
- Do not edit other rows.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py`; `git diff --stat -- skills/` shows nothing.

## Completion criteria
- `AC-7` of the Plan: both rows describe the grammar and the sync checker passes.

## Out of Scope
- Rows of other tools; the tool itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the index row and the detail row | Completed | 20261218-124426 | 20261218-124426 | Files: tools/TOOL_DESCRIPTIONS.md |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-124426 | 20261218-124426 |  |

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
- **Requirement ID**: `REQ-007`
- **Source issue**: issues/20261217-195119_wfimp008_spec-shared-defaults.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-115248_wfimp008_spec-shared-defaults.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-121052
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
