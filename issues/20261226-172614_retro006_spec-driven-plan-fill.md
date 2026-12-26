# Fill a Plan body from one spec file

## Priority
Low

## Summary
Add a tool path that fills a Plan body from one spec file, so that sessions stop writing a throwaway script for it.

## Background
`Operationally observed`, from a scan of this host's session transcripts from 2026-12-23 to 2026-12-26: throwaway Python scripts filled Issue specs, Plan bodies, and procedure bodies. Issues and procedures have spec-driven tools (`tools/generate_issue_batch.py`, `tools/generate_procedures_from_spec.py`). No tool in `tools/TOOL_DESCRIPTIONS.md` fills a Plan body; the Plan tools fill single tables.

## Problem
Each session writes its own Plan filling script, which is not reviewed or tested.

## Reason for Change
Not time-sensitive.

## Implementation Intent
Follow the existing spec-driven tools: validate the whole spec before any write, and keep the scaffold as the source of the section order.

## Target Files or Areas
- `tools/generate_workitem.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Decide between an option of the Plan scaffold and a new tool.
- Fill named sections of a Draft Plan from one spec file.

## Constraints
- Never edit a Frozen Plan.

## Acceptance Criteria
- A Draft Plan is filled from one spec file, and an invalid spec writes nothing.

## Testing Expectations
Unit tests for the fill and the refusal cases.

## Documentation Impact
The tool inventory row.

## Out of Scope
- Changing the Plan template.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Check `tools/TOOL_DESCRIPTIONS.md` again before adding a tool.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-172614
- **Related target files**: `tools/generate_workitem.py`, `tools/TOOL_DESCRIPTIONS.md`
