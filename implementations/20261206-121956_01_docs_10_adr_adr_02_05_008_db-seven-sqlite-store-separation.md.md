## Goal

Reconcile the ADR-008 evidence record: restate the `## Known Deviations` entry for SHARED-004 so it matches the canonical Issue Inventory entry (REQ-001), narrow the `### Manual Review` evidence sentence for INV-20 to INV-22 to evidence that exists and runs (REQ-002), and record the preservation mapping for maintainer approval (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

Phase 1 (row 1) of Plan `plans/20261206-111649_amem010_final-validation-gate.md`.

## Assumptions

- The wording change is an intentional content amendment that needs owner approval before it lands. `tools/check_adr_preservation.py` reports an ERROR when a Known Deviations entry changes, so the mapping is reported for approval; this document writes no approval text.
- `tools/check_known_deviation_sync.py` compares Known Issue IDs, not wording, so the AC-1 comparison is manual.
- UNK-01 is open: whether the preservation check reports ERROR or WARNING for the final wording is known only after the change is executed.

## Design decisions

- Only wording and citations change. No `Manual`, `Partial`, or `Not verified` status moves to `Confirmed`; this procedure creates no test evidence.
- The `## Known Deviations` entry must match the canonical Issue Inventory entry title at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:157`: retention is implemented, and what stays open is the memory-model scope of INV-21.

## Alternatives considered

N/A: no tool compares wording, so a stale Known Deviations sentence can only be fixed by a manual reconciliation.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`

### Procedure
Rewrite the `## Known Deviations` entry for SHARED-004 (line 377), narrow the `### Manual Review` evidence sentence for INV-20, INV-21, INV-22 (line 365), and record the preservation mapping.

### Method
- Restate the SHARED-004 entry so it states that state-aware Episodic retention is implemented (`scripts/db/episodic_retention.py`) and tested (`tests/db/test_episodic_retention.py`), and that the open scope is the memory-model half of INV-21, matching the canonical entry title.
- Narrow the Manual Review sentence so every cited element is evidence that exists and runs: record `tests/tools/test_removed_memory_surface_scan.py` as existing evidence instead of expected evidence, and state plainly which clauses remain unverified.
- Keep the existing memory-model evidence that `tools/check_db_separation.py:64-74` already provides (table ownership).
- Add the citations the narrowed sentence names; the index mirror (Plan row 2) must land in the same change so the containment rule holds.

### Details
Record the preservation mapping as a report for maintainer approval: the file, the changed clauses (`## Known Deviations` SHARED-004 entry and the `### Manual Review` sentence for INV-20 to INV-22), the reason (factual correction against the canonical Issue Inventory), and that approval is the owner's decision.

## Compatibility considerations

The file is read as text by `tools/check_adr_structure.py`, `tools/check_adr_reference.py`, `tools/check_adr_authority.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_known_deviation_sync.py`, and `tools/generate_reference_table.py`; no consumer imports a symbol from it, so no consumer needs modification.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit. A re-landing needs the same owner approval.

## Validation plan

- `uv run python tools/check_adr_structure.py`; `uv run python tools/check_adr_reference.py`: exit 0.
- `uv run python tools/check_adr_preservation.py`: reports the intentional Known Deviations and Manual Review wording change for owner approval.
- `uv run python .github/run_cited_adr_tests.py`: all 130 cited tests pass.
- `uv run python tools/check_known_deviation_sync.py`: passes (ID comparison only).

## Completion criteria

- The SHARED-004 entry states that state-aware Episodic retention is implemented and tested and names the open memory-model scope of INV-21, matching the canonical entry title (AC-1, manual comparison).
- Every test path cited in the INV-20 to INV-22 `### Manual Review` section exists and passes, and each incomplete clause keeps `Manual`, `Partial`, or `Not verified` (AC-2).
- The preservation mapping is recorded and reported for maintainer approval (AC-7).

## Out of Scope

No new tests (test gaps are recorded, not filled); no approval text; no fix of any defect the gate reports.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Needs owner approval of the intentional amendment before the change lands |
| 2 | Run the documentation checkers per Validation plan (`rules/tool-gates.md`) | Pending | — | — | |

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
- **Requirement ID**: REQ-001 (Known Deviations wording match), REQ-002 (narrowed Verification evidence), REQ-007 (preservation mapping record)
- **Source issue**: `issues/20261127-085938_amem010_final-validation-gate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-111649_amem010_final-validation-gate.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-121956
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
