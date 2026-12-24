# Keep MCP authentication rules in one ADR (ADR-007 and ADR-017)

## Priority
Low

## Summary
ADR-007 Decision Detail 10 restates the token supply rule (each file holds only a `${ENV:...}` reference, both sides resolve the same variable) that ADR-017 Decision Detail 2 and INV-05 own. Trim only that restatement to a pointer; keep what only ADR-007 states.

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
In ADR-007 Decision Detail 10 keep the first sentence (each process reads its own configuration file; neither reads the other's file, ADR-002) and replace the rest by a pointer: token supply, the `${ENV:MCP_<SERVER_KEY>_AUTH_TOKEN}` reference, and same-variable resolution are recorded in ADR-017 Decision Detail 2 and INV-05. Leave Decision Detail 9 and every INV unchanged. The edit does not change the decision, so no approval text is written.

## Target Files or Areas
- `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md` (Decision Detail 10 only)

## Required Changes
- Reword Decision Detail 10 as described in Implementation Intent.
- Do not touch the Approval Record bullets; the 2026-12-06 amendment bullet stays as history of approved text.

## Constraints
- No INV ID, title, Decision Detail 9, or Approval Record bullet changes.
- ADR-017 text is not changed.
- The implementer writes no approval text.

## Acceptance Criteria
- ADR-007 Decision Detail 10 no longer restates the `${ENV:...}` reference or the same-variable rule and points to ADR-017 Decision Detail 2 and INV-05.
- `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, `check_adr_authority.py`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
ADR-007 Decision Detail 10.

## Out of Scope
- Changing authentication behavior or ADR-017 content.
- ADR-007 Decision Details 1 to 9, 11, 12 and INV-09.

## Dependencies
- N/A: none (sibling check: `uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "ADR-007|ADR-017"` shows only archived items).

## Unresolved Questions
- Whether the owner wants the restatement kept as a statement is 不明; the recommended pointer stands unless the owner objects.

## AI Implementation Instruction
Edit ADR-007 Decision Detail 10 only. Stop and report if the reworded text would drop the statement that neither process reads the other's file.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-130737
- **Related target files**: `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md`, `docs/10_adr/adr_02_03_017_mcp-authentication.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
