## Goal
- A procedure states an import-shape claim (exists, extend an existing line, create a new line) only after checking it against the target file, or writes it as a conditional branch.

## Priority
Medium

## Scope
- **In-Scope**: One bullet in the "Names a procedure creates or cites" checklist of `templates/implementation-procedure.md`, which Step 3c of `plan-to-implementation-procedure` makes mandatory before writing.
- **Out-of-Scope**: Any change to `tools/detect_stale_references.py`; rewriting archived procedures; changing the import layer contract or any boundary rule; `skills/plan-to-implementation-procedure/workflow.md` (its Step 3c already points to the checklist).
- **Dependencies**: N/A: none

## Background
In batch `20261222-200149` the procedure `implementations/done/20261222-200149_02_scripts_rag_ingestion_crawler.py.md` claimed an existing direct `rag.utils` import line could be extended; `rg -n "^from rag|^import rag|crawler_utils" scripts/rag/ingestion/crawler.py` shows `validate_url` arrives through the `crawler_utils` import block and `rag.utils` is imported on its own line only after the change, so the edit is a new line. The claim was corrected by a later adversarial pass. `_check_import_refs` in `tools/detect_stale_references.py` checks line-leading `from X import Y` statements only, and `rg -n "import" skills/plan-to-implementation-procedure/workflow.md` finds no rule for a prose import claim.

## Problem
An unverified import-shape claim sends the implementer to a line that does not exist; the claim shape decides which edit is executed, and no tool checks it at generation.

## Reason for Change
The class of claim has no generation-time check, so the same failure can recur in every batch.

## Implementation Intent
Rule-only outcome, decided on 2026-12-23: add the rule to the checklist the generator already follows. The detector stays unchanged.

## Requirements
- `REQ-001`: The checklist states that an import-shape claim is verified against the target file before it is written as fact, or is written as a conditional branch naming both edits, and cites the `crawler.py` / `rag.utils` case as the regression example.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `templates/implementation-procedure.md` | Modify the `### Names a procedure creates or cites` checklist by adding one bullet | The checklist is where Step 3c sends the writer before writing a procedure, and it has no import-claim rule | `REQ-001`, `AC-1` | `### Names a procedure creates or cites` lists new names, sibling-created names, line citations, and placeholders; `workflow.md` Step 3c says to follow it (checked in Step 3) | N/A: template | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Step 3c points to the checklist; read to confirm no second place needs the rule. | `REQ-001` |
| `tools/detect_stale_references.py` | Confirms that prose import claims are unchecked and that the detector is not changed. | `REQ-001` |
| `implementations/done/20261222-200149_02_scripts_rag_ingestion_crawler.py.md` | The archived regression case. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The checklist bullet states the rule, the conditional-branch alternative, and the batch `20261222-200149` example.

## Tests
- `REQ-001`: `run_validation_gates.py` passes; the rule is read against the archived case.

## Documentation Impact
N/A: no `docs/*.md` change; the change is confined to the file in Implementation Target Files.

## Assumptions
- The writer of a procedure reads the checklist before writing, as Step 3c requires.
- `rg -n "^from|^import" <target>` is the verification command for the claim.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `templates/implementation-procedure.md` | Modify | Low | 7 | High | not applicable |

## Design
- One bullet, outside any fenced block of the template, so the generator skeleton is unchanged.
- Alternative rejected: tool-side enforcement in the detector (the issue leaves it optional; a prose claim has no parseable shape).
- Path A: direct verification only (`rg "^from|^import"` is not applicable to a Markdown target; references found with `rg -n "Names a procedure creates or cites" .`).

## Implementation steps
1. **Phase 1: Checklist rule**
   - [ ] Add the import-shape bullet to `### Names a procedure creates or cites` in `templates/implementation-procedure.md` (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| templates/implementation-procedure.md | Gate | `uv run python tools/run_validation_gates.py` | no Fail | N/A: no baseline needed |

## Risks
- **Risk**: The added bullet makes the template exceed a size or structure check → **Mitigation**: the gate run in the validation plan covers both.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Checklist rule | Completed | — | 20261223-101541 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-101503_1_templates_implementation-procedure.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-092937_wf003_generation-import-claim-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-100148
- **Evidence revision**: 4b6b9f6f6ad32e06c86e8b582e1c0e5c25490128
- **Related target files**: `templates/implementation-procedure.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: one rule in the generator workflow | `templates/implementation-procedure.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-101503 -->
