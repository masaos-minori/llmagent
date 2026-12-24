## Goal
- Remove the duplicate and the non-normative Decision Details of ADR-009 and explain the INV numbering gap, as a pending amendment that changes no rule.

## Priority
Low

## Scope
- **In-Scope**: Decision Details 4 and 10 and the INV-09 note of ADR-009, one pending bullet, and one ledger entry.
- **Out-of-Scope**: Normalization behavior, schema, invariant IDs, titles, and existing Approval Record bullets.
- **Dependencies**: N/A: none.


## Background
- Decision Detail 10 (Markdown heading chunks and non-Japanese text have `normalized_content = NULL`) repeats Decision Detail 5 and INV-04, which already includes Markdown heading chunks.
- Decision Detail 4 reads "Japanese text can use values normalized by Sudachi or similar tools", which sets no rule.
- The invariants skip INV-09 ("INV-09 is not used"); Decision Detail 9 maps to INV-08 and Decision Detail 11 to INV-10, so the two numberings are offset.
- The behavior itself matches the code: `COALESCE(normalized_content, content)` in `scripts/db/schema_sql.py` (trigger) and `scripts/agent/services/rag_maintenance_service.py` (rebuild); `scripts/rag/stages/augment.py` does not reference `normalized_content` (Explicit in code: `rg -n "COALESCE\(normalized_content" scripts`).
- Adversarial verification (2026-12-24, issue-to-plan): no document outside the ADR cites an `ADR-009 Decision` number (`rg -n "ADR-009 Decision" docs`, excluding ADR-009 itself, has no hit), so renumbering Decision Details would not break external citations; citations inside ADR-009 and the index still need a check.

## Problem
Redundant and non-normative text in an approved ADR dilutes the rules that matter.

## Reason for Change
Documentation hygiene only; the rules are correct and verified. Low urgency.

## Implementation Intent
Keep every Decision Detail number and every invariant ID stable (no external citation exists, but the preservation checker guards INV IDs). Decision Detail 10 is replaced by a pointer to Decision Detail 5, whose text gains the Markdown heading chunk case. Decision Detail 4 is restated as a statement of what Japanese normalization may use, outside the decision's scope. The note next to `INV-09 is not used` explains that decision and invariant numbers are not aligned. Record as pending.

## Requirements
- `REQ-001`: ADR-009 states the Markdown-heading rule once (Decision Detail 5), Decision Detail 10 points to it, Decision Detail 4 is non-normative wording, and the INV numbering offset is explained.
- `REQ-002`: The amendment is recorded as a `Current Decision Approval (pending)` bullet tied to a new ledger entry, with no approval text.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Modify Decision Details 4, 5, and 10, the INV-09 note, and the Approval Record (pending bullet only). | Duplicate and non-normative wording. | `REQ-001`, `REQ-002`, `AC-1`, `AC-2` | Decision Details 4, 5, 10 and the `INV-09 is not used` line (checked in Step 3); no external citation of `ADR-009 Decision` (`rg -n "ADR-009 Decision" docs` outside the file has no hit) | N/A: documentation | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify Part 5 by adding one ledger entry (next free `AAL-NNN`). | A pending bullet must cite a ledger entry. | `REQ-002`, `AC-2` | Part 5 Rules (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/schema_sql.py` | FTS trigger uses `COALESCE(normalized_content, content)`. | `REQ-001` |
| `scripts/agent/services/rag_maintenance_service.py` | Rebuild uses the same rule. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the Markdown-heading rule is stated once as a rule; Decision Detail 10 is a pointer; no invariant ID, title, or Approval bullet changes (`git diff` review; `check_adr_preservation.py` errors on Approval changes are reviewed by hand).
- `AC-2` (`REQ-002`): the pending bullet cites an existing ledger entry; `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`, `REQ-002`: documentation checks only.

## Documentation Impact
- ADR-009 and the governance ledger (`REQ-001`, `REQ-002`).

## Assumptions
- Highest ledger ID used so far is AAL-051 (AAL-052 may be added by the ADR-017 Plan); the implementer reads the file and uses the next unused number.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the Decision Details left as approved. | No owner statement. | Owner reviews the pending bullet; reject reverts the wording. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Modify | Low | N/A | N/A | none |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: keep numbers, merge by pointer. Rejected: renumbering Decision Details (no benefit while the INV gap remains).
- Path A: two documentation files (checked in Step 3).
- Consumer scan: no external citation of ADR-009 Decision numbers.

## Implementation steps
1. **Phase 1: ADR amendment**
   - [ ] Update Decision Details 4, 5, 10, the INV-09 note, and the pending bullet of ADR-009 without approval text (`REQ-001`, `REQ-002`; `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`).
   - [ ] Update Part 5 by adding the ledger entry with the next unused `AAL-NNN` (`REQ-002`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
2. **Phase 2: Verification**
   - [ ] Run the ADR checkers and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-002`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| ADR-009 and the ledger | Documentation checks | `uv run python tools/check_adr_structure.py` and `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the edit alters a rule → **Mitigation**: INV statements are untouched and Decision Detail 5 gains only the case already stated in INV-04.
- **Risk**: approval text is written by the implementer → **Mitigation**: the bullet states pending only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the ADR-009 Decision Details and add the pending bullet | Completed | — | 20261224-125658 |  |
| 2 | Add the ledger entry | Completed | — | 20261224-125658 |  |
| 3 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-125546_01_docs_10_adr_adr_02_06_009_rag-fts5-text-separation.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-125546_02_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-122336_adrimp004_adr009-decision-cleanup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-122820
- **Evidence revision**: af41dd46631491d4377fb29676a384aab2b6549c
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Implementation Intent | `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | 1 | AC-1, AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Constraints | `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | 1 | AC-1, AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Constraints | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1, 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-125546 -->
