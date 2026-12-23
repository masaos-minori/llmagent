## Goal
- Re-anchor the stale line-number citations in governance_03 and governance_01 to the lines that carry the cited statements.

## Priority
Medium

## Scope
- **In-Scope**: Line numbers of NC-013, NC-014, NC-015, NC-022, MCP-003, SHARED-003, and two examples in governance_01.
- **Out-of-Scope**: Line-number validation in tools, inline marker policy, and the verified citations in governance_04.
- **Dependencies**: `N/A: none`; the line-validation Plan (gov006) builds on these values

## Background
Citations drifted as the cited files changed. No tool reads them.

Correction (procedure phase, adversarial verification): the SHARED-003 entry also cites `scripts/db/models.py:190` for the report's historical `memories` count. Line 190 is a decorator of `RecoveryResult`; the field is at line 216 of `SessionConsistencyReport`. The same entry's `scripts/db/session_consistency.py:10` citation is correct.

## Problem
Readers following a citation land on unrelated text.

## Reason for Change
These citations are the evidence anchors of open entries.

## Implementation Intent
Change only numbers. A `Line Number` is the line of the statement inside the cited `Section`; where an inline marker exists, it is that line.

## Requirements
- `REQ-001`: `Line Number` of NC-013 and NC-014 is the retention bullet, NC-015 the section heading, NC-022 the sentence that names NC-022 (131, 131, 297, 69 at planning time).
- `REQ-002`: MCP-003 cites ADR-004 line 76; SHARED-003 cites ADR-008 lines 140, 141, 144, keeps 421, and cites `scripts/db/models.py` line 216 (the `memories` field of the consistency report).
- `REQ-003`: governance_01's two identifier examples cite lines 226 and 176.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: change the line numbers in the NC-013, NC-014, NC-015, NC-022, MCP-003, and SHARED-003 entries. | The numbers resolve to other content. | REQ-001, REQ-002 / AC-1 | `governance_03` L111, L148, L255, L277, L299, L335; `agent_11_01_memory-overview-and-modes.md` L128-L131; `rules/toolchain.md` L69 (checked in Step 2); `scripts/db/models.py` L216 | N/A: documentation | Verified |
| `docs/00_governance/governance_01_documentation-policy.md` | Modify: change the two cited line numbers in the `INV-NN` identifier sentence. | The numbers resolve to other content. | REQ-003 / AC-1 | `governance_01` L399; `adr_02_02_001_agent-workflow-engine-mandatory.md` L226; `adr_02_06_009_rag-fts5-text-separation.md` L176 (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | NC-013/NC-014 source. | REQ-001 |
| `rules/toolchain.md` | NC-022 source. | REQ-001 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | MCP-003 source. | REQ-002 |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | SHARED-003 source. | REQ-002 |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Example source. | REQ-003 |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Example source. | REQ-003 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-003`): Each corrected number resolves at implementation-time HEAD to the line holding the cited statement.

## Tests
- `REQ-001` to `REQ-003`: print each cited line and compare it with the citing sentence; run the documentation checks. No design branch is added.

## Documentation Impact
governance_03 and governance_01 are the change.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Overlap with the numbering Plan on governance_01 is compatible: it edits a different line.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | None open | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/00_governance/governance_01_documentation-policy.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Decision: `:421` stays. It is the approval bullet the SHARED-003 sentence relies on; the heading line would be less precise.
- Decision: NC-022 moves to line 69, not to the measurement start, because line 69 states the open question and names NC-022.
- No inline marker is restored in the NC-013/NC-014 source file.
- Predictable fallout: not affected.

## Implementation steps
1. **Phase 1: Re-anchor governance_03**
   - [ ] Re-measure each cited file, then change the numbers in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (REQ-001, REQ-002).
2. **Phase 2: Re-anchor governance_01**
   - [ ] Re-measure both ADR files, change the numbers in `docs/00_governance/governance_01_documentation-policy.md`, and run the Validation plan commands (REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/00_governance/governance_01_documentation-policy.md` | Documentation checks | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_needs_confirmation_inventory.py` | No new finding compared with the baseline | quality, content policy, NC inventory: exit 0. Structure: exit 1 before any change (ADR-008 file exceeds its size limit), so expect no new finding |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/00_governance/governance_01_documentation-policy.md` | Gate run | `uv run python tools/run_validation_gates.py` | No new failure compared with the baseline | Not run on host: the shared working tree holds another session's uncommitted changes; hand off to the implementer. Known pre-existing: `check_issue_inventory_conformance.py` fails on AAL-023 |

## Risks
- **Risk**: Cited files change again before implementation. → **Mitigation**: Re-measure each line immediately before editing; the planned numbers are hints.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-anchor governance_03 | Completed | — | 20261223-095903 |  |
| 2 | Re-anchor governance_01 | Completed | — | 20261223-095903 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093509_01_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-093509_02_docs_00_governance_governance_01_documentation-policy.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003417_gov003_stale-line-citations.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-072921
- **Evidence revision**: 8259fc6f7c82d304f13b70606dad3344a11d1390
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/00_governance/governance_01_documentation-policy.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-1 | Line-by-line comparison | Confirmed by repository evidence |
| REQ-002 | Verification Results | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-1 | Line-by-line comparison | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/00_governance/governance_01_documentation-policy.md` | 2 | AC-1 | Line-by-line comparison | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093509 -->
