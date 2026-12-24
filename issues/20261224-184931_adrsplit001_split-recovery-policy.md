# Split the recovery policy of ADR-008 into a new ADR-020

## Priority
Low

## Summary
Move ADR-008's physical-recovery and schema-mismatch decisions into a new ADR-020 (SQLite store recovery policy), so that ADR-008 keeps store separation, ownership, retention, and capacity. No decision changes its meaning.

## Background
ADR-008 is 64663 bytes against the 65536-byte limit of `tools/check_docs_structure.py`. On 2026-12-24 it exceeded its former per-file ceiling; the Approval Record was condensed, the per-file exception removed, and three operational Matrix rows moved to `db_07` section 9.7.

## Problem
873 bytes of headroom remain. The amendments of one day added about 1.6 KB, so the next substantial amendment will fail the governance structure check again.

## Reason for Change
ADR-008 holds two subjects that change independently: store separation and lifecycle, and recovery of a damaged or mismatched store.

## Implementation Intent
Move text verbatim where possible. Plan and implement through the normal issue, plan, and procedure pipeline, after checking that no other open work edits ADR-008.

## Target Files or Areas
- `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
- New `docs/10_adr/` file for ADR-020
- `docs/10_adr/adr_01_index.md` (index and Invariant Verification Matrix)
- `config/adr_authority.toml`
- Citations of the moved identifiers: ADR-006; `agent_09_01`, `agent_10_01`, `agent_11_01`; `db_03`, `db_06`, `db_07`, `db_08`; `deployment_01`; `scripts/db/schema_sql.py`

## Required Changes
- Create ADR-020 with DD-14 to DD-22 and INV-13 to INV-18 of ADR-008, numbered from DD-01 and INV-01.
- Move these Recovery Policy Matrix rows to ADR-020: supported recovery source, automatic restore, manual restore, operator approval requirement, physical integrity verification, rollback condition, restore sidecar handling, data-loss disclosure requirement, schema-mismatch rule.
- In ADR-008, declare the moved identifiers unused; do not renumber or reuse them.
- Register ADR-020's decision target and its relationship to ADR-008 in `config/adr_authority.toml`.
- Rewrite every citation of a moved identifier.

## Constraints
- `governance_01` ADR Decision and Invariant Identifiers: identifiers are append-only; declaring a gap does not approve removing a decision.
- `governance_01` ADR Change Protocol says to update the current ADR rather than create a new one when a decision changes. This split changes no decision, and the Approval Records of both ADRs must say so.
- Both ADRs must stay under 65536 bytes.
- The repository owner approves the split and the Approval Record text.

## Acceptance Criteria
- Every moved decision, invariant, and Matrix cell appears once, in ADR-020, with unchanged meaning.
- No citation of a moved ADR-008 identifier remains outside approval history.
- ADR-008 is about 55 KB (estimate).
- `check_adr_structure.py`, `check_adr_authority.py`, `check_docs_structure.py`, `check_adr_preservation.py` (every reported change explained), and the validation gates pass.

## Testing Expectations
Documentation checkers and `tests/test_run_cited_adr_tests.py`; update the pinned citation count if the matrix changes.

## Documentation Impact
ADR-008, ADR-020, the ADR index, and the guides that cite the moved identifiers.

## Out of Scope
- Any change to what a decision or invariant says.
- The backup, retention, capacity, and verification rows of the Matrix.

## Dependencies
N/A: none

## Unresolved Questions
- Owner approval of the split.
- Whether 020 is the next free ADR number.
- How the Matrix columns are presented in ADR-020 for stores whose moved cells are all "not applicable".

## AI Implementation Instruction
Do not reword moved text. Do not write approval text before the owner states the approval.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-184931
- **Related target files**: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md, docs/10_adr/adr_01_index.md, config/adr_authority.toml
