## Goal
- `REQ-005` (documentation): the generator's two rows state that the `Release unit` line is set from the Plan.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `generate_procedures_from_spec.py` row of the tool index and the detailed row. Other rows belong to the sibling Plans.

## Assumptions
- Compatible with the sibling Plans, which edit other rows. The two rows say the tool sets only four Traceability bullets; the sentence changes to include the release unit.

## Design decisions
- Extend the existing sentences; do not restate the code.

## Alternatives considered
- N/A: wording only.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. In the index row, add after the Traceability-bullet clause that the `Release unit` line of `## Scope` is set from the Plan's `### Release units` and a contradicting name is refused.
2. In the detailed row, replace "the four Traceability bullets are the only fields the tool sets" by the four bullets plus the `Release unit` line, and add the rule: the units whose phases cite the block's target are the allowed ones; one allowed unit fills an `N/A` value, several require the block to name one (refused with the candidates otherwise), a name outside the allowed set is refused before any write with exit 2, and a Plan without units is unchanged.

### Method
- Locate with `rg -n "generate_procedures_from_spec.py" tools/TOOL_DESCRIPTIONS.md`.

### Details
- Do not edit other rows.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/run_validation_gates.py` after `git add -N` of any new file.

## Completion criteria
- `AC-6` of the Plan.

## Out of Scope
- Other rows and files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the two rows | Completed | 20261218-110633 | 20261218-113720 | Files: tools/TOOL_DESCRIPTIONS.md (two generator rows) |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261218-113720 | 20261218-113720 | N/A: documentation-only change; replaced by run_validation_gates.py and check_tool_descriptions_sync.py (pass) |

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
- **Source issue**: issues/20261217-195115_wfimp004_release-unit-autofill.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-101647_wfimp004_release-unit-autofill.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-103008
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
