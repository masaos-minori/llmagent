## Goal
Register the approvals that cannot be traced as one Needs confirmation entry and state the ledger's cross-reference to the minimal approval record (`REQ-010`, `REQ-002`; `Plan`: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md)

## Scope
**Release unit**: adr-retention-cutover

## Assumptions
- Release unit adr-retention-cutover (Plan Phases 1 to 5): the Issue requires one commit, and Phase 1 alone fails `generate_adr_authority.py --check`. Run the static checks per row and the unit validation named in the last row of the unit (seq 12).
- Phase 4. High-churn file (63 commits in 30 days): re-read it immediately before editing and change only the text named here.
- The twelve ADRs by approval record text: ADR-001, 002, 004, 005, 006, 007, 008, 009, 010, 012, 013, and 014 carry `Not recorded` dates and cite only the Acceptance Evidence Standard. ADR-003, 015, 016, 017, and 018 carry a dated record. All 17 stay valid by grandfathering (Plan D2); whether the five dated ones trace to an original instruction beyond their record text cannot be verified from the repository (Plan UNK-02).
- No inline `Needs confirmation` marker is added to any ADR (D6: no ADR body is edited); `tools/check_needs_confirmation_inventory.py` reports only a marker without an entry or a resolved entry whose file still has a marker, so an open entry without a marker is allowed (Plan Step 3).
- The next free id is `NC-015` (`rg -n NC-015 docs` finds nothing); confirm again immediately before writing.

## Design decisions
- One consolidated entry, not twelve: the question is the same for each ADR and the entry lists them in Evidence (Plan D6).
- The entry states that the approvals are valid under grandfathering and only the trace of the instruction is unconfirmed, so it is not read as invalidating them.

## Alternatives considered
One entry per ADR: rejected, twelve identical questions with fifteen fields each.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
1. Append `#### NC-015` after the last entry of Part 2 Active Items (before the next `## Part` heading), using the fifteen fields of Part 2 in the order of the existing entries (ID, Source File, Section, Line Number, Question, Evidence, Impact, Required Action, Status, Assigned To, Last Reviewed, Priority, Related NC, Resolution Target, Blocking).
2. Field values: Source File `governance_01_documentation-policy.md`; Section `ADR Acceptance Evidence Standard`; Line Number the line of that heading when written; Question: which original instruction approved each of the twelve ADRs listed in Evidence; Evidence: the twelve ids, that their records state `Not recorded` and cite only the Standard, and that the five dated records are traceable only by their record text; Impact: the approvals stay valid by grandfathering but cannot be audited; Required Action: the maintainer states or confirms the instruction and date per ADR, and the implementer writes no approval text; Status `open`; Assigned To `maintainer`; Last Reviewed the date of writing; Priority `Low`; Related NC `None`; Resolution Target: a dated record or an explicit confirmation in each ADR through an approved change; Blocking `None`.
3. In Part 5 `### Rules`, extend the bullet that says an entry is removed once its approval is recorded in the ADR's `### Approval Record` with the clause that the record follows the minimal form of the Acceptance Evidence Standard in `governance_01`; change nothing else in Part 5.

### Method
- Write in English; no counts or line numbers beyond the one Line Number field the entry format requires.

### Details
- `uv run python tools/check_needs_confirmation_inventory.py` must pass; `uv run python tools/check_known_deviation_sync.py` must still pass (a cited `NC-` id resolves to exactly one heading).
- `git diff --stat -- docs/10_adr` lists no file after this row (AC-8).

## Compatibility considerations
Documentation only; the Part 5 rules and the `AAL-NNN` correspondence are unchanged in meaning.

## Security considerations
N/A: no secret or approval evidence is created; the entry records only an unconfirmed trace.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_needs_confirmation_inventory.py`
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py <this file>` (repo-root path), `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_japanese.py`
- `uv run python tools/check_adr_structure.py` (the ledger checks still pass)

## Completion criteria
- Part 2 holds the one new entry with all fifteen fields; Part 5 states the cross-reference; the inventory checker passes; no ADR file changed.

## Out of Scope
Any change to an ADR; entries for the five dated approvals; resolving the entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the document as described in Implementation > Procedure/Method/Details | Completed | 20261209-174249 | 20261209-174311 | Step 2: structure ok; stale check clean; freshness unchanged; baseline: governance_03 not modified ; Files: docs/00_governance/governance_03_issue-and-uncertainty-management.md (NC-015 added, Part 5 rule clause) |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (Validation plan); the unit validation runs after seq 12 | Completed | 20261209-174311 | 20261209-175102 | release unit adr-retention-cutover check_needs_confirmation_inventory, docs checkers, known-deviation sync, adr structure pass; no ADR file changed; Step 5/6 N/A (the target is the document itself); unit validation after seq 12 ; end-of-unit run passed: docs checkers, five ADR checkers, generate_adr_authority.py --check, run_validation_gates.py; no ADR file changed |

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
- **Requirement ID**: `REQ-010`, `REQ-002`
- **Source issue**: issues/20261207-122928_adrpolicy001_adr-retention-policy-revision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-171429_adrpolicy001_adr-retention-policy-revision.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-172818
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
