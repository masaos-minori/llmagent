# Keep MCP authentication rules in one ADR (ADR-007 and ADR-017)

## Priority
Medium

## Summary
ADR-007 Decision Details 9 and 10 and INV-09 and INV-12 restate token supply, same-variable resolution, and Bearer rejection that ADR-017 owns. Reduce ADR-007 to the transport decision plus a pointer, so one rule has one text.

## Background
- ADR-007 Decision Detail 9 states loopback binding, a required non-empty token, Bearer rejection on every endpoint including mdq-mcp, and the `allowed_dirs` boundary; Decision Detail 10 states that the Agent and each server read their own token from their own file, each file holds only a `${ENV:MCP_<SERVER_KEY>_AUTH_TOKEN}` reference, and both sides resolve the same variable (Explicit in code of the ADR: `rg -n "AUTH_TOKEN" docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md`).
- ADR-017 Decision Details 1 to 3 and INV-05 state the same variable and resolution rule; ADR-017 says it is the single authoritative record (Summary) and the index lists `ADR-007 <-> ADR-017` as an intentional pair where ADR-007 defers details to ADR-017.
- The ADR-017 amendment of 2026-12-04 had to correct the same text in ADR-017 (control credential), showing the cost of two statements (Approval Record of ADR-017).
- This review compared Decision Details with Invariants and found the ADR-007 list nearly identical to its INV list (8 of 12 near-duplicates; ad hoc script, Derived).

## Problem
The same authentication rule has two texts in two ADRs; a change to one leaves the other stale and the matrix cannot tell which is authoritative.

## Reason for Change
Medium: it is a documentation-consistency risk in a security rule, with a recent real example, but no behavior is wrong today.

## Implementation Intent
Keep in ADR-007 only what is transport-level: loopback binding and the requirement that every server carries Bearer authentication, each with a pointer to ADR-017 for token supply, resolution, and the fail-closed rules. Keep the `allowed_dirs` boundary statement (INV-12), which is not in ADR-017's scope. Because Decision Details are approved text, write the change in the pending form with a new ledger entry; the implementer writes no approval text.

## Target Files or Areas
- `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (new ledger entry)
- `docs/10_adr/adr_01_index.md` only if an INV row cited from ADR-007 changes

## Required Changes
- Re-read ADR-007 Decision Details 9 and 10 and ADR-017 Decision Details 1 to 3, 5, 6 and INV-02, INV-04, INV-05 and list which sentences are duplicated.
- Reword ADR-007 Decision Detail 10 (and the duplicated part of 9) to a pointer to ADR-017; keep every INV ID and the INV-12 statement.
- Add the pending bullet and ledger entry (use the next unused `AAL-NNN`; highest used so far is AAL-053).

## Constraints
- No INV ID, title, or existing Approval Record bullet changes.
- ADR-017 text is not changed in this issue.
- The implementer writes no approval text.

## Acceptance Criteria
- ADR-007 no longer states token supply or same-variable resolution; it points to ADR-017.
- `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, `check_adr_invariant_matrix.py`, `check_adr_authority.py`, and `uv run python tools/run_validation_gates.py` pass.
- The pending bullet cites an existing ledger entry.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
ADR-007 and the ledger.

## Out of Scope
- Changing authentication behavior or ADR-017 content.
- Decision Details 1 to 8 and 11, 12 of ADR-007.

## Dependencies
- N/A: none (sibling check: `uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "ADR-007|ADR-017"` shows only archived items).

## Unresolved Questions
- Whether the owner wants the INV-09 wording kept in ADR-007 as a statement is 不明.
- Whether ADR-007 Decision Detail 7 (Retry in the common transport) conflicts with ADR-003 Decision Detail 18 (retry classification owned by each tool's `retry_policy`) is Needs confirmation: they may address different things (transport retry versus dedup retry class); read `scripts/shared/http_transport.py` before deciding.

## AI Implementation Instruction
Edit ADR-007 only. Stop and report if a duplicated sentence has no counterpart in ADR-017 (then keep it).

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-130737
- **Related target files**: `docs/10_adr/adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md`, `docs/10_adr/adr_02_03_017_mcp-authentication.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
