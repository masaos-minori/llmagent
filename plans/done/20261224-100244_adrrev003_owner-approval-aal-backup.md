## Goal
- Close the four blocked pending approvals (AAL-021, AAL-022, AAL-023, AAL-044) once the owner states them, and correct the ADR-008 backup-method statements for rag, session, and workflow in the pending-amendment form.

## Priority
Medium

## Scope
- **In-Scope**: recording the owner's stated approval in ADR-003 and ADR-008 and removing the matching pending bullets and ledger entries; the ADR-003 index row marker; a pending amendment of the ADR-008 backup-method statements with one new ledger entry.
- **Out-of-Scope**: changing the content of ADR-003 Decision Details 15 to 17; backup or startup code; the EventBus backup row (`db_tools.py`); adding temporary pending notes to dependent documents.
- **Dependencies**: N/A: none. The ADR-008 store-count Plan and the matrix-consistency Plan edit the same ADR-008 file and must run after this one (they record `Depends on` for it).

## Background
- ADR-003 Decision Details 15, 16, 17 are pending via AAL-021/022/023; `governance_03` Part 5 states they are blocked because the owner decision requested on 2026-12-19 is not given. They restate approved decisions (ADR-004 INV-02 and the FAILED posture; ADR-003 Decisions 11/12) and are covered by `tests/agent/test_startup_severity_classification.py` and `tests/agent/test_mcp_health_posture.py` (85 tests passed during the review).
- ADR-008 AAL-044 covers the four `audit.sqlite` matrix cells; they match `scripts/audit_store/maintenance_backup.py`, `maintenance_restore.py`, and their tests.
- `scripts/db/rotation.py` `archive_db_file` uses the SQLite online backup API and `_verify_archive`, while ADR-008 says "periodic file copies" (Background list) and "regular file copy via `rotate_all_dbs()`" (Backup method row, rag and session cells; the workflow cell says "archived via `rotate_all_dbs()`").
- A ledger entry is removed once its approval is recorded in the ADR's `### Approval Record` in the minimal form of the ADR Acceptance Evidence Standard, or the change is reverted; an implementer must not write approval text.

## Problem
Four pending items keep two Accepted ADRs partly unapproved, and two ADR-008 statements misdescribe the backup method used for rag, session, and workflow.

## Reason for Change
Approvals matching the implementation should be closed; a backup-method misstatement can mislead a restore procedure. Neither is urgent but both are small and mechanical once the owner decides.

## Implementation Intent
The owner decision is an input, not an implementer output. After the owner states approver (role), date, and reference for each entry, apply only the mechanical edits. The backup-method correction changes decision text, so it is written as a new pending bullet with a new ledger entry and is not approved by this Plan.

## Requirements
- `REQ-001`: For each of AAL-021, AAL-022, AAL-023 and AAL-044 the owner's stated decision is recorded in the ADR's Approval Record (approve) or the pending change is reverted (reject); the pending bullet and ledger entry are removed either way.
- `REQ-002`: The ADR-003 index row no longer carries the "approval pending, AAL-021" marker once AAL-021 is resolved.
- `REQ-003`: The ADR-008 backup-method statements for rag, session, and workflow describe the online backup API with archive verification, as a pending amendment with a new ledger entry.
- `REQ-004`: The ledger sentence that lists AAL-021/022/023 as blocked is removed or updated to match the remaining entries.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify the Approval Record: remove three pending bullets and add the owner-stated approval entry. | Resolve AAL-021/022/023. | `REQ-001`, `AC-1` | Three `Current Decision Approval (pending)` bullets cite AAL-021, AAL-022, AAL-023 (lines about 491-493) (checked in Step 3) | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_mcp_health_posture.py` | Verified |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify: resolve the AAL-044 bullet and add the backup-method pending amendment (statement edits plus pending bullet). | Close AAL-044 and correct the backup statements. | `REQ-001`, `REQ-003`, `AC-1`, `AC-3` | AAL-044 bullet near line 414; Backup method row near line 98 and Background list near line 69 say file copy; `rotation.py` `archive_db_file` uses `src.backup(dst)` (checked in Step 3) | `tests/audit_store/test_maintenance_backup.py`, `tests/audit_store/test_maintenance_restore.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify the ledger: remove the resolved entries and the blocked sentence, add one entry for the backup amendment. | Part 5 rules: entries leave when approval is recorded; new pending bullet needs an ID. | `REQ-001`, `REQ-003`, `REQ-004`, `AC-1`, `AC-3` | Part 5 lists AAL-021, AAL-022, AAL-023, AAL-044 and the blocked sentence (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_01_index.md` | Modify the ADR-003 INV-04 row to drop "approval pending, AAL-021". | The marker is stale after approval. | `REQ-002`, `AC-2` | Index row 203 names "Decision Detail #15, approval pending, AAL-021" (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/rotation.py` | Source of truth for the backup method. | `REQ-003` |
| `scripts/audit_store/maintenance_backup.py` | Evidence for the AAL-044 cells. | `REQ-001` |
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Acceptance Evidence Standard (minimal approval form). | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): no pending bullet citing AAL-021, AAL-022, AAL-023 or AAL-044 remains in the ADRs and no matching ledger entry remains, or a rejection is recorded with its follow-up; `uv run python tools/check_adr_structure.py` passes.
- `AC-2` (`REQ-002`): `rg -n "AAL-021" docs` returns no match.
- `AC-3` (`REQ-003`): the backup statements name the online backup API and archive verification, carry a pending bullet citing the new entry, and `uv run python tools/check_adr_authority.py` and `uv run python tools/generate_adr_authority.py --check` pass.
- `AC-4` (`REQ-004`): the ledger intro matches its remaining entries.

## Tests
- Documentation checks only: `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py` (reports approval-text changes; use its expected-change option only as the owner approves), `tools/check_docs_structure.py "docs/**/*.md"`, `tools/run_validation_gates.py`.

## Documentation Impact
- ADR-003 and ADR-008 Approval Records, the ADR index row, and the governance ledger. No dependent document gets a temporary pending note.

## Assumptions
- Approvals are recorded by role (repository owner), not by personal name.
- Compatible overlap: the ADR-008 store-count Plan and the matrix-consistency Plan follow this Plan on the same file.
- Compatible overlap on `docs/00_governance/governance_03_issue-and-uncertainty-management.md`: the Plan adrrev002 (git dirty guard) also adds one ledger entry; each Plan takes the next free `AAL-NNN` at implementation time and edits different entries, so the designs do not contradict each other.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The owner decision for each of the four entries (approve or reject). | The ledger records the 2026-12-19 request as not answered. | Owner states approver, date, and reference; Phase 1 does not start before. | False |
| UNK-02 | Whether the EventBus backup cell also needs correction. | Not examined (`db_tools.py`). | Out of scope; file a follow-up if the owner wants it. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify | Low | 8 | High | none |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify | Medium | 1 (renamed; earlier names 32) | High | none |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_01_index.md` | Modify | Medium | 34 | High | none |

## Design
- Decision: owner-gated, mechanical edits; the backup amendment uses the existing pending form (bullet plus ledger entry) and the cells are changed to the implementation's wording (online backup API with verified archive). Rejected alternatives: pending notes in dependents (churn), changing the code to copy files (no reason).
- Consumer scan (`scan_change_consumers.py --seed AAL-044`): only the ledger and the ADR-008 bullet reference it; AAL-021 to AAL-023 are cited by the ledger, ADR-003 and the index. Not affected: ADR-004 Decision 23, ADR-014, `mcp_03_02_tool-registry.md` (they cite the Decision Details, not the AAL IDs).
- Predictable fallout: generated blocks (`generate_adr_authority.py --check`) are rerun; no tool or size gate involved.
- Persisted schema: not affected.

## Implementation steps
1. **Phase 1: Owner decision input**
   - [ ] Ask the owner for approver (role), date, and reference of each of the four entries (UNK-01).
2. **Phase 2: ADR edits**
   - [ ] Record each stated approval, or revert on rejection, and remove the three pending bullets (`REQ-001`; `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`).
   - [ ] Record the AAL-044 approval, correct the backup statements, and add the pending bullet for the amendment (`REQ-001`, `REQ-003`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).
3. **Phase 3: Ledger and index**
   - [ ] Remove the resolved entries and the blocked sentence and add the new entry (`REQ-001`, `REQ-003`, `REQ-004`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
   - [ ] Drop the pending marker from the ADR-003 INV-04 row (`REQ-002`; `docs/10_adr/adr_01_index.md`).
4. **Phase 4: Verification**
   - [ ] Run the ADR checkers and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| ADR files and ledger | Documentation checks | `uv run python tools/check_adr_structure.py` and `uv run python tools/check_adr_authority.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |
| Generated authority blocks | Drift check | `uv run python tools/generate_adr_authority.py --check` | no drift | Not run on host: no change exists at plan time; hand off to code-implementation |
| Approval text preservation | Preservation check | `uv run python tools/check_adr_preservation.py` | only the owner-approved changes reported | Not run on host: no change exists at plan time; hand off to code-implementation |
| All docs | Gates | `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: an implementer writes approval wording the owner did not state → **Mitigation**: Phase 1 gates Phase 2 and the procedure must quote the owner's statement verbatim.
- **Risk**: the owner rejects one entry → **Mitigation**: the Plan allows a revert for that entry; the others proceed independently.
- **Risk**: `check_adr_preservation.py` flags the approval-record edits → **Mitigation**: use its expected-change option only for the owner-approved rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Owner decision input for the four entries | Completed | — | — |  |
| 2 | ADR-003 and ADR-008 approval and backup edits | Completed | — | 20261224-120809 |  |
| 3 | Ledger and index updates | Completed | — | 20261224-120809 |  |
| 4 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-102849_01_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-102849_02_docs_10_adr_adr_02_05_008_db-sqlite-store-separation.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-102849_03_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-102849_04_docs_10_adr_adr_01_index.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095251_adrrev003_owner-approval-aal-backup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-100244
- **Evidence revision**: 89741823f58c0e5b20ce0c93aadfa747bdd0e957
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_01_index.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (owner decision) | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 2 | AC-1 | `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_mcp_health_posture.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (owner decision) | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 2 | AC-1, AC-3 | `tests/audit_store/test_maintenance_backup.py`, `tests/audit_store/test_maintenance_restore.py` | Confirmed by repository evidence |
| REQ-003 | Issue Background (backup-method defect) | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 2 | AC-1, AC-3 | `tests/audit_store/test_maintenance_backup.py`, `tests/audit_store/test_maintenance_restore.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (owner decision) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 3 | AC-1, AC-3 | N/A: documentation only | Confirmed by repository evidence |
| REQ-003 | Issue Background (backup-method defect) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 3 | AC-1, AC-3 | N/A: documentation only | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact; ledger rules | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 3 | AC-1, AC-3 | N/A: documentation only | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes (index note) | `docs/10_adr/adr_01_index.md` | 3 | AC-2 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-102849 -->
