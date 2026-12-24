## Goal
- Replace the restatement of the token supply rule in ADR-007 Decision Detail 10 by a pointer to ADR-017, which owns it.

## Priority
Low

## Scope
- **In-Scope**: ADR-007 Decision Detail 10 only.
- **Out-of-Scope**: Decision Detail 9, INV-09, ADR-017 text, Approval Record bullets, and any ledger entry.
- **Dependencies**: N/A: none.


## Background
- ADR-007 Decision Detail 9 states loopback binding, a required non-empty token, Bearer rejection on every endpoint including mdq-mcp, and the `allowed_dirs` boundary; Decision Detail 10 states that the Agent and each server read their own token from their own file, each file holds only a `${ENV:MCP_<SERVER_KEY>_AUTH_TOKEN}` reference, and both sides resolve the same variable (Explicit in code of the ADR: `rg -n "AUTH_TOKEN" docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md`).
- ADR-017 Decision Details 1 to 3 and INV-05 state the same variable and resolution rule; ADR-017 says it is the single authoritative record (Summary) and the index lists `ADR-007 <-> ADR-017` as an intentional pair where ADR-007 defers details to ADR-017.
- The ADR-017 amendment of 2026-12-04 had to correct the same text in ADR-017 (control credential), showing the cost of two statements (Approval Record of ADR-017).
- This review compared Decision Details with Invariants and found the ADR-007 list nearly identical to its INV list (8 of 12 near-duplicates; ad hoc script, Derived).
- Adversarial verification (2026-12-24, issue-to-plan): the claim is only partly true. Decision Detail 9 already ends with a pointer to ADR-017 for the authentication rules and carries what ADR-017 does not (loopback binding, Bearer rejection on every endpoint including mdq-mcp, the `allowed_dirs` boundary, no exposure beyond localhost); it is the essential safety guarantee that `governance_01` ADR Responsibilities says stays in the ADR, so it stays. Decision Detail 10 states two things: neither process reads the other's file (ADR-002; not stated in ADR-017) and the `${ENV:...}` reference plus same-variable resolution (restated from ADR-017 Decision Detail 2 and INV-05). Only the second is a restatement.
- The ADR Change Protocol (`governance_01`, ADR Change Protocol) says an edit that does not change the decision (wording, evidence, references) does not reopen approval; the owner of the rule is ADR-017, so a pointer edit changes no decision and needs no pending bullet or ledger entry (corrects this issue's first version).
- The earlier retry question is resolved: ADR-003 Decision Detail 18 concerns the retry class used for dispatch deduplication, while ADR-007 Decision Detail 7 concerns transport-level retry (`scripts/shared/http_transport.py` retry and `_AMBIGUOUS_RETRY_STATUSES`); they address different things and do not conflict.

## Problem
One rule (token supply and same-variable resolution) has two texts, in ADR-007 Decision Detail 10 and ADR-017 Decision Detail 2 and INV-05; the 2026-12-06 amendment of ADR-007 Decision Detail 10 shows that the copy needs its own approved edit when the rule is touched.

## Reason for Change
Low: no behavior is wrong, the duplicate is one sentence, and it already cites ADR-017; do it when ADR-007 is next edited.

## Implementation Intent
Keep the first sentence of Decision Detail 10 (each process reads its own configuration file; neither reads the other's file, ADR-002) and replace the rest by a pointer: token supply, the `${ENV:MCP_<SERVER_KEY>_AUTH_TOKEN}` reference, and same-variable resolution are recorded in ADR-017 Decision Detail 2 and INV-05. The adversarial check kept Decision Detail 9 (essential safety statements that ADR-017 does not carry) and showed that the edit changes no decision, so no pending bullet or ledger entry is written (`governance_01` ADR Change Protocol).

## Requirements
- `REQ-001`: ADR-007 Decision Detail 10 states only that each process reads its own file and points to ADR-017 Decision Detail 2 and INV-05 for the token reference and same-variable resolution.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md` | Modify Decision Detail 10. | The `${ENV:...}` reference and same-variable rule are also owned by ADR-017 Decision Detail 2 and INV-05. | `REQ-001`, `AC-1` | Decision Detail 10 at line 79; ADR-017 Decision Detail 2 (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_03_017_mcp-authentication.md` | Owner of the token supply and resolution rule. | `REQ-001` |
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Change Protocol: a wording edit does not reopen approval. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Decision Detail 10 contains no `${ENV:` reference text and cites ADR-017 Decision Detail 2 and INV-05; Decision Detail 9, every INV, and the Approval Record are unchanged; `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, `check_adr_authority.py`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: documentation checks only.

## Documentation Impact
- ADR-007 Decision Detail 10 (`REQ-001`).

## Assumptions
- The edit does not change the decision, so no approval text is needed (`governance_01` ADR Change Protocol); the 2026-12-06 amendment bullet stays as history.
- The retry question of the issue is resolved: ADR-003 Decision Detail 18 and ADR-007 Decision Detail 7 address different things.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the restatement kept. | No owner statement. | The recommended pointer stands unless the owner objects; a different preference needs a new issue. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: shorten one Decision Detail. Rejected: trimming Decision Detail 9 (it carries safety statements that ADR-017 lacks) and a ledger entry (no decision change).
- Path A: one documentation file (checked in Step 3).
- Consumer scan: not applicable.

## Implementation steps
1. **Phase 1: ADR text**
   - [ ] Update Decision Detail 10 as described (`REQ-001`; `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md`).
2. **Phase 2: Verification**
   - [ ] Run the ADR checkers and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the ADR document | Documentation checks | `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, and `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the edit drops the statement that neither process reads the other's file → **Mitigation**: the first sentence is kept and AC-1 names it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the ADR text | Completed | — | 20261224-131940 |  |
| 2 | Verify | Completed | — | 20261224-131940 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-131525_01_docs_10_adr_adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-130737_adrnxt001_adr007-auth-single-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-131114
- **Evidence revision**: 55e91d2a405da317819167cd4125d915e0184532
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md` | 1, 2 | AC-1 | N/A: documentation only | Verified |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-131525 -->
