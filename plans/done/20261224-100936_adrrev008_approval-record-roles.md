## Goal
- Replace the personal name in two ADR approval bullets with the role "repository owner", changing nothing else in the records.

## Priority
Low

## Scope
- **In-Scope**: the one amendment bullet of ADR-003 (dated 2026-11-21) and the one of ADR-016 (dated 2026-11-20) that name a person.
- **Out-of-Scope**: approval dates and any other wording; other documents and git history; adding an automated personal-name check (a separate decision, see UNK-01).
- **Dependencies**: N/A: none. The approvals Plan edits other bullets of the same ADR-003 Approval Record; see Assumptions.

## Background
- `rg -n "Masao Sugimoto" docs` finds exactly two lines: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` (near line 478, amendment 2026-11-21) and `docs/10_adr/adr_02_07_016_adr-authority-model.md` (near line 170, amendment 2026-11-20), each written "Masao Sugimoto (repository owner) approved".
- `docs/00_governance/governance_01_documentation-policy.md` states that approval records identify people by role, never by personal name; the rule exists since commit 15f4e5624 (2026-10-07), so these two bullets are not grandfathered.
- `tools/check_adr_preservation.py` reports any `## Approval` difference as an ERROR with no exemption, and no tool detects personal names, so neither gates this edit.

## Problem
Two permanent approval records break the role-only rule.

## Reason for Change
Policy consistency; the change is a two-token edit and prevents the pattern from being copied.

## Implementation Intent
Replace the name with the role in the two bullets and verify with `git diff` that only the name token changed. Approval records are permanent evidence, so the edit is made only with the owner's go-ahead, which the issue-to-plan hand-off records as the first implementation step.

## Requirements
- `REQ-001`: The ADR-003 approval bullet names the role "the repository owner" instead of the person; nothing else in the bullet changes.
- `REQ-002`: The ADR-016 approval bullet names the role "the repository owner" instead of the person; nothing else in the bullet changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify the 2026-11-21 amendment bullet: replace the name token with the role. | Personal name in an approval record. | `REQ-001`, `AC-1` | Line 478 reads "Masao Sugimoto (repository owner) approved" (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_07_016_adr-authority-model.md` | Modify the 2026-11-20 amendment bullet: replace the name token with the role. | Personal name in an approval record. | `REQ-002`, `AC-2` | Line 170 reads "Masao Sugimoto (repository owner) approved" (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | Source of the role-only rule. | `REQ-001`, `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the ADR-003 bullet starts "The repository owner approved" and `git diff` shows no other change to it.
- `AC-2` (`REQ-002`): the ADR-016 bullet starts "The repository owner approved" and `git diff` shows no other change to it; `rg -n "Masao Sugimoto" docs` returns no match; `uv run python tools/check_adr_structure.py`, `tools/generate_adr_authority.py --check`, and `tools/run_validation_gates.py` pass.

## Tests
- Documentation checks only; verification by `git diff` and `rg` as stated.

## Documentation Impact
- Two ADR Approval Records; no other document.

## Assumptions
- The owner agrees to the wording change (the name is the owner's own).
- Compatible overlap on the ADR-003 Approval Record with the Plan that resolves the pending approvals: that Plan edits the pending bullets near the end of the record and this Plan edits one dated amendment bullet, so the edits touch different lines.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether to add an automated check that flags personal names in approval bullets. | No owner statement. | Owner decides; a separate issue if yes. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_07_016_adr-authority-model.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: replace only the name token. Rejected: rewriting the bullets in the minimal approval form (changes more than the rule requires) and running `check_adr_preservation.py` as a gate (it cannot pass for an Approval edit).
- Path A: two documentation files, no interface or schema change (checked in Step 3).

## Implementation steps
1. **Phase 1: Approval record edits**
   - [ ] Confirm the owner's go-ahead for editing approval records.
   - [ ] Replace the name token with the role (`REQ-001`; `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`).
   - [ ] Replace the name token with the role (`REQ-002`; `docs/10_adr/adr_02_07_016_adr-authority-model.md`).
2. **Phase 2: Verification**
   - [ ] Run `git diff`, `rg -n "Masao Sugimoto" docs`, and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Both ADRs | Search | `rg -n "Masao Sugimoto" docs` | no match | Run at plan time: 2 matches (ADR-003 line 478, ADR-016 line 170) |
| ADR structure and authority | Documentation checks | `uv run python tools/check_adr_structure.py` and `uv run python tools/generate_adr_authority.py --check` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the edit changes more than the token → **Mitigation**: `git diff` review and a single-token replacement.
- **Risk**: the owner prefers to keep historical records untouched → **Mitigation**: Phase 1 starts with the owner's go-ahead; the Plan is revertable.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the name token in the two approval bullets | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-103324_01_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-103324_02_docs_10_adr_adr_02_07_016_adr-authority-model.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095256_adrrev008_approval-record-roles.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-100936
- **Evidence revision**: 89741823f58c0e5b20ce0c93aadfa747bdd0e957
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/10_adr/adr_02_07_016_adr-authority-model.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Background | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 1 | AC-1 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Background | `docs/10_adr/adr_02_07_016_adr-authority-model.md` | 1 | AC-2 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-103324 -->
