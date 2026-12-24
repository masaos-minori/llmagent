## Goal
- Reduce ADR-019 to its rule and rationale by removing the HEAD-pinned inventory, dated re-verification paragraphs, stale module names, and the duplicate heading, record the two decision-text rewordings in the pending form, and register ADR-019 in the ADR document guide.

## Priority
Low

## Scope
- **In-Scope**: ADR-019 (Context inventory bullet, Assumptions table-count bullet, Decision 3 and Decision 5 wording, Exceptions counts, Verification count, duplicate `## Implementation Notes`, verification notes, Implementation References inventory tables and dated paragraphs, Completion Checklist guide line); one pending bullet and ledger entry; one guide row.
- **Out-of-Scope**: Decisions 1, 2, 4 and INV-01/INV-02 semantics; withdrawing ADR-019 (decided at the next quarterly review); performing any merge; registering ADR-019 in `config/adr_authority.toml`.
- **Dependencies**: N/A: none.

## Background
- The decision is five short rules; the file is 427 lines (`wc -l`), most of it an inventory with HEAD-pinned counts (Context, Assumptions, Implementation Notes, Implementation References) and three "Re-verified 2026-12-22/23/24" paragraphs, which the Current-Specification-Only Policy forbids in active documents.
- Of the three modules Decision 3 names as dead-code flags, only `agent/error_injection_service.py` is gone; `agent/tool_models.py` still exists with production importers (`tool_round_completion.py`, `tool_runner.py`, `tool_preparation.py`) and `agent/workflow/validate.py` is the `python -m agent.workflow.validate` entry point launched by `deploy/deploy.sh`.
- `## Implementation Notes` appears twice with the same paragraph. The Completion Checklist says the Document Guides are not changed, yet the guide lists ADR-017 and ADR-018 but not ADR-019 (`grep -c "_019_" docs/10_adr/adr_00_document-guide.md` prints 0).
- Decision 3 (names modules) and Decision 5 (inventory with scan revision) are decision text approved on 2026-12-20.

## Problem
A stale inventory, a wrong dead-code row, a duplicated heading, and a missing guide entry make the ADR unreliable and hard to find.

## Reason for Change
Documentation/code mismatch that misleads understanding only; not urgent.

## Implementation Intent
Keep the rule and rationale. Replace Decision 5 with: the inventory is not recorded in the ADR and each merge proposal re-runs `tools/scan_import_graph.py` and records the scan in its own plan. Replace Decision 3's module list with the rule alone. These two rewordings are decision text and use the pending form; the other removals are wording or measurement removal. Withdrawal stays a quarterly-review decision.

## Requirements
- `REQ-001`: ADR-019 contains no HEAD-pinned or dated measurement, no inventory table, no named dead-code module, and a single `## Implementation Notes` heading.
- `REQ-002`: Decisions 3 and 5 are reworded as described, with a pending bullet citing a new ledger entry; Decisions 1, 2, 4 and the invariants keep their meaning.
- `REQ-003`: The ADR document guide lists ADR-019 and the Completion Checklist guide line matches.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify: remove measurements, tables and dated paragraphs, reword Decisions 3 and 5, drop the duplicate heading, add the pending bullet. | Stale inventory, wrong dead-code row, history in an active document. | `REQ-001`, `REQ-002`, `AC-1`, `AC-2` | 427 lines; the Dead-code flags row for `agent/tool_models.py` lists 0 importers while three production importers exist; `## Implementation Notes` at two places (checked in Step 3) | N/A: documentation | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify the ledger by adding one entry (next free `AAL-NNN`). | A pending bullet must cite a ledger entry (Part 5). | `REQ-002`, `AC-2` | Part 5 Rules; `AAL-044` shows the layout (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_00_document-guide.md` | Modify by adding the ADR-019 row beside ADR-018. | The guide omits ADR-019. | `REQ-003`, `AC-3` | Line 46 lists ADR-018; no `_019_` match (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/scan_import_graph.py` | Tool that Decision 5 will name as the source of importer counts. | `REQ-002` |
| `docs/00_governance/governance_01_documentation-policy.md` | Current-Specification-Only Policy and the ADR Acceptance Evidence Standard. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n -i "Re-verified|HEAD `|2026-12-2[0-9]" docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` matches only the Approval Record; `grep -c "^## Implementation Notes" <file>` prints 1; no table of modules remains.
- `AC-2` (`REQ-002`): the pending bullet cites an existing ledger entry; Decisions 1, 2, 4, INV-01, INV-02 are unchanged (`git diff` review); `uv run python tools/check_adr_structure.py`, `check_adr_authority.py` and `run_validation_gates.py` pass.
- `AC-3` (`REQ-003`): the guide lists ADR-019 and `uv run python tools/check_docs_structure.py "docs/**/*.md"` passes.

## Tests
- Documentation checks only (no behavior change): the checkers named in the acceptance criteria.

## Documentation Impact
- ADR-019, the ADR guide, and the ledger. The Approval Record history of the 2026-12-20 approval stays unchanged.

## Assumptions
- The owner accepts the pending form for the two decision rewordings (UNK-01).
- Compatible overlap on the ADR guide with the ADR-008 store-count Plan: that Plan edits the ADR-008 entry label and this Plan adds the ADR-019 row, so the edits touch different rows.
- Compatible overlap on `docs/00_governance/governance_03_issue-and-uncertainty-management.md` with the other documentation Plans: each takes the next free `AAL-NNN` at implementation time and edits different entries.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner prefers withdrawing ADR-019 over shrinking it. | The benefit of the ADR is unmeasured. | Quarterly review; this Plan keeps the ADR. | False |
| UNK-02 | Whether `check_adr_preservation.py` flags the removed Context and Assumptions text. | Not run. | Run during implementation. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | N/A | N/A | none |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_00_document-guide.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: shrink, do not withdraw. Rejected: withdrawing now (no measurement of benefit, owner decision), keeping the inventory (goes stale at every commit).
- Path A: three documentation files, no interface or schema change (checked in Step 3).

## Implementation steps
1. **Phase 1: ADR-019 shrink and amendment**
   - [ ] Remove measurements, tables, dated paragraphs and the duplicate heading, reword Decisions 3 and 5, and add the pending bullet without approval text (`REQ-001`, `REQ-002`; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`).
   - [ ] Add the ledger entry with the next free `AAL-NNN` (`REQ-002`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
2. **Phase 2: Guide**
   - [ ] Add the ADR-019 row and fix the Completion Checklist line (`REQ-003`; `docs/10_adr/adr_00_document-guide.md`).
3. **Phase 3: Verification**
   - [ ] Run the acceptance commands and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| ADR-019 | Search | `grep -c "^## Implementation Notes" docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1 | Run at plan time: prints 2 |
| ADR and docs | Documentation checks | `uv run python tools/check_adr_structure.py` and `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the shrink removes information a reviewer wanted → **Mitigation**: the rule, rationale, exceptions, and review triggers stay; inventory is reproducible with `tools/scan_import_graph.py`.
- **Risk**: the rewordings are applied as approved text → **Mitigation**: pending form; approver and date stay "Not recorded".

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | ADR-019 shrink, rewording, and ledger entry | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Guide registration | Completed | 2026-12-24 | 2026-12-24 |  |
| 3 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-103241_01_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-103241_02_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-103241_03_docs_10_adr_adr_00_document-guide.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095255_adrrev007_adr019-shrink-register.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-100821
- **Evidence revision**: 89741823f58c0e5b20ce0c93aadfa747bdd0e957
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_00_document-guide.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Background (verification result) | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1 | AC-1, AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Constraints, Implementation Intent | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1 | AC-1, AC-2 | N/A: documentation only | Derived from confirmed evidence |
| REQ-002 | Issue Constraints, Implementation Intent | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-2 | N/A: documentation only | Derived from confirmed evidence |
| REQ-003 | Issue Required Changes (guide) | `docs/10_adr/adr_00_document-guide.md` | 2 | AC-3 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-103241 -->
