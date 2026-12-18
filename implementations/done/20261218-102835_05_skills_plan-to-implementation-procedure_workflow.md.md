## Goal
- `REQ-002` (Step 3c names the checklist and the marker tool): one short sentence in Step 3c.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one sentence in the Step 3c bullet list. Other edits of this file belong to the sibling Issue wfimp013; coordinate on implementation (Plan UNK-03).

## Assumptions
- Run after the seq 04 document, so that the sentence names an existing subsection. The file is 33715 B against a 33732 B ceiling; the sentence needs about 120 B, hence the seq 06 baseline row.

## Design decisions
- Place the sentence as its own bullet before the bullet that starts "After writing it, run": the author reads the rules before writing, the detector after.

## Alternatives considered
- N/A: one sentence.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
1. In Step 3c, before the bullet "After writing it, run ...", add a bullet: before writing a document, follow the checklist "Names a procedure creates or cites" in `templates/implementation-procedure.md`; `tools/mark_procedure_new_symbols.py` marks the backticked symbols a document creates.

### Method
- Keep it under about 130 B; no restatement of the rules.

### Details
- Do not change any other line of the file.

## Compatibility considerations
- N/A: skill text.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py`; `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow.md` (after the seq 06 row).

## Completion criteria
- `AC-2` of the Plan.

## Out of Scope
- Any other text of the workflow; the restatement audit of wfimp013.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the sentence | Completed | 20261218-110205 | 20261218-110222 | Files: skills/plan-to-implementation-procedure/workflow.md (one bullet in Step 3c, 33715 B -> 33891 B) |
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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261217-195114_wfimp003_new-marker-guidance.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-101325_wfimp003_new-marker-guidance.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-102835
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
