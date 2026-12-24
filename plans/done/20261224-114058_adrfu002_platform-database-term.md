## Goal
- Remove the mixed use of "platform domain" (five, ADR-008) and "platform database" (four, db_08) in three documents, and fix one broken ADR-008 heading citation, without changing either defined term.

## Priority
Medium

## Scope
- **In-Scope**: Three one-phrase rewordings: the heading citation in the deployment chapter, the "four domains" phrase in db_07, and the "these four domains" phrase in agent_04_03.
- **Out-of-Scope**: Changing `platform database` or `platform domain` definitions; ADR-008 text; `DbConfig` or configuration keys; store counts (separate Plan); the five-versus-six per-store attribute count.
- **Dependencies**: The store-count Plan is applied first; it edits different sentences of the DB documents.
  - **Depends on**: plans/20261224-113921_adrfu001_db-remove-store-counts.md | phase all | count-free sentences first, then the term wording (no shared sentence).

## Background
- `docs/41_db/db_08_active_databases.md` line 33: "`platform database` names four databases: rag, session, workflow, eventbus ... narrower than the inventory of the stores in this document" (Documentation only).
- `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` Summary and the matrix header: `audit.sqlite` is "the fifth platform domain"; `DbConfig` has paths only for rag, session, and workflow.
- The four-database wording is repeated in `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` line 34, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` line 52, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 85, `docs/01_overview/overview_02_files.md` line 120, and `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 38 (`rg -n -i "four platform databases|platform database names"`).
- The earlier plan left this as UNK-01 (`plans/done/20261224-100631_adrrev006_adr008-remove-store-count.md`): no owner statement.
- Adversarial verification (2026-12-24, issue-to-plan): the conflict is partly refuted. `docs/41_db/db_08_active_databases.md` line 97 already states that `audit.sqlite` has no `DbConfig` path key, so the `platform database` scope covers only the four path-key stores, and ADR-008 uses the different term "platform domain" (five). The two terms are intentionally different (Explicit in code of the documents).
- Confirmed residual defects: `docs/90_deployment/deployment_01_deployment.md` line 327 cites the heading "Stores Outside the Four Platform Domains", which does not exist (the ADR-008 heading is "Stores Outside the Platform Domains", `rg -n "^### Stores Outside" docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`); `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 170 and `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` line 38 say "the four domains" / "these four domains" although ADR-008 counts five platform domains.

## Problem
The terms "platform domain" (five, ADR-008) and "platform database" (four, db_08) are distinct by design, but three documents use "four domains" or cite a heading with "Four Platform Domains", which mixes them and leaves one broken heading citation.

## Reason for Change
The ambiguity affects which stores the recovery policy comparison and the path-key statements cover. It is a non-critical documentation inconsistency, so no urgency beyond keeping the DB documents unambiguous.

## Implementation Intent
Adopt option (a) of the issue: the two terms are distinct by design (db_08 line 97 already says audit has no path key, so it is outside the `platform database` scope; ADR-008 counts five platform domains). Fix only the places that mix them: cite the real ADR-008 heading, and say "platform domains" where the stores outside the platform domains are meant.

## Requirements
- `REQ-001`: `deployment_01` cites the existing ADR-008 heading "Stores Outside the Platform Domains".
- `REQ-002`: `db_07` and `agent_04_03` no longer use "four domains" for the set of stores outside the platform domains.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/90_deployment/deployment_01_deployment.md` | Modify the citation "Stores Outside the Four Platform Domains". | The cited heading does not exist (ADR-008 line 147 is "Stores Outside the Platform Domains"). | `REQ-001`, `AC-1` | Line 327; `rg -n "^### Stores Outside" docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` (checked in Step 3) | N/A: documentation | Verified |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify the phrase "the stores outside the four domains" at line 170. | Mixes the four-database term with the platform-domain term. | `REQ-002`, `AC-2` | Line 170 (checked in Step 3) | N/A: documentation | Verified |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify the phrase "the stores outside these four domains" at line 38. | The four are the Agent runtime's persistence domains; ADR-008 defines the stores outside the platform domains. | `REQ-002`, `AC-2` | Line 38 (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Source of the heading and of the platform-domain wording. | `REQ-001`, `REQ-002` |
| `docs/41_db/db_08_active_databases.md` | Defines the scoped term and states the audit exception (line 97). | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n "Four Platform Domains" docs` has no hit and the cited heading text exists in ADR-008.
- `AC-2` (`REQ-002`): `rg -n -i "outside (the|these) four domains" docs` has no hit; `uv run python tools/check_adr_reference.py` and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`, `REQ-002`: documentation only; the `rg` searches and the documentation gates.

## Documentation Impact
- Three documents change in wording only (`REQ-001`, `REQ-002`); the ADR is not edited.

## Assumptions
- Option (a) of the issue is the working choice; it matches `DbConfig` and `config/eventbus.toml` and needs no ADR text change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner prefers option (b) (redefine `platform database` to include audit). | No owner statement. | If chosen, file a new issue; option (b) edits ADR-008 and needs the pending form. | False |
| UNK-02 | Whether the per-store attribute count differs: deployment_01 says five, db_07 line 85 says six. | Not inspected beyond the two sentences. | Raise as a separate issue if confirmed. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low | N/A | N/A | none |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify | Low | N/A | N/A | none |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: keep both terms and fix the mixing. Rejected: redefining `platform database` (touches ADR-008 and five documents for no stated need).
- Path A: three documentation files; no interface change (checked in Step 3).
- Consumer scan: not applicable.

## Implementation steps
1. **Phase 1: Rewording**
   - [ ] Update the citation to the existing ADR-008 heading (`REQ-001`; `docs/90_deployment/deployment_01_deployment.md`).
   - [ ] Update the "four domains" phrase to "platform domains" (`REQ-002`; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`).
   - [ ] Update the "these four domains" phrase so the stores outside the Agent runtime's four persistence domains are named by ADR-008's term (`REQ-002`; `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`).
2. **Phase 2: Verification**
   - [ ] Run the searches of AC-1 and AC-2 and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/90_deployment/deployment_01_deployment.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the three documents | Documentation checks | `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: a rewording changes the scope claim → **Mitigation**: use the ADR-008 term verbatim.
- **Risk**: the owner later chooses option (b) → **Mitigation**: UNK-01 routes it to a new issue.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the three phrases | Completed | — | 20261224-115435 |  |
| 2 | Recheck and run the gates | Completed | — | 20261224-115435 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-115151_01_docs_90_deployment_deployment_01_deployment.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-115151_02_docs_41_db_db_07_api_and_operations-recovery-and-reference.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-115151_03_docs_23_agent_agent_04_03_state-and-persistence-platform-databases.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-113003_adrfu002_platform-database-term.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-114058
- **Evidence revision**: c5de57c46ca23cb3a6bf13f01b1abb5879c2a22e
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Background | `docs/90_deployment/deployment_01_deployment.md` | 1, 2 | AC-1 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Background | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 1 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Background | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 1 | AC-2 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-115151 -->
