## Goal
Classify the MDQ-to-RAG hint downgrade in the ADR-004 Group 10 manual audit as not a Destination substitution, as a pending amendment (`REQ-006`: audit classification).

## Scope
**Release unit**: pending-amendment ledger
Phase 3 of the Plan; extends a decision-level classification, so it is written in the pending form and tracked by AAL-057.

## Assumptions
- `## Status` stays `Accepted`; the implementer writes no approval text, approver, or date, and the pending bullet is the only Approval Record edit (governance_01 "ADR Pending Amendment Form").
- The ledger entry (document 01 of this Plan, Phase 1) exists before this document is applied; they are committed together (release unit).
- The behavior is at `scripts/agent/mode_classification.py:105-110`: when `search_docs` is absent from the registry the hint changes to RAG; no tool call is replaced (checked in Step 3). `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md` states the same since commit `c0fee9eb4`.

## Design decisions
- Add one sibling bullet under `Classification of known paths`, in the style of the existing entries, instead of rewording Decision 26.

## Alternatives considered
Rejected: leave the behavior undocumented (a later reviewer reports a false violation), or change the code to match the ADR (see the Plan's Design "Rejected" list).

## Implementation
### Target file
`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`

### Procedure
1. Re-read the `Classification of known paths` list (line 292 on) and the Approval Record (line 335 to 352).
2. Add the classification bullet and the pending bullet.

### Method
Insert a bullet at the same indent as `**Orchestrator workflow loading**`; the pending bullet follows the ADR-009 form.

### Details
- After the `**MQE, Rerank, and Refiner degradation**` bullet (last of the list), add: `    - **MDQ-to-RAG hint downgrade** (`mode_classification.py`): not a Destination substitution. It chooses which routing hint is injected into the prompt when `search_docs` is absent from `RuntimeToolRegistry`; no failed execution path is replaced, and a RAG tool failure still surfaces as an error.`
- Approval Record: after the last `Current Decision Approval` bullet of the ADR-004 Approval Record, add: `- **Current Decision Approval (pending)**: ADR-004 Group 10 manual audit classifies the MDQ-to-RAG hint downgrade in `mode_classification.py` as not a Destination substitution, as the code already behaves; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-057.`

## Compatibility considerations
N/A: documentation only; Decision 26 and INV-15 are unchanged

## Security considerations
N/A: documentation only; the pending text describes existing behavior and changes no control

## Rollback considerations
N/A: revert the commit; withdrawal of pending text follows governance_01 "Reading an Accepted ADR with Pending Amendments"

## Validation plan
- `uv run python tools/check_adr_structure.py` (the pending bullet resolves its ledger entry), `tools/check_adr_reference.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_adr_authority.py`, `tools/check_known_deviation_sync.py`.
- `uv run pytest tests/agent/test_mode_classification.py -q`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The classification list names the downgrade; one pending bullet cites `AAL-057`; `## Status` is `Accepted`; the checkers pass.

## Out of Scope
- Rewording Decision 26 or INV-15; changing `mode_classification.py`; approving the bullet.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the classification bullet and the pending bullet | Completed | 20261225-103612 | 20261225-103612 | Files: docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md. |
| 2 | Run the ADR checkers, the mode-classification tests and the documentation gates | Completed | 20261225-103612 | 20261225-103612 | documentation-only: ADR checkers, run_validation_gates and 353 cited tests passed |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261225-101332_adramd001_reconcile-adr-wording-with.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-101436_adramd001_reconcile-adr-wording-with.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-101926
- **Related target files**: `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`
