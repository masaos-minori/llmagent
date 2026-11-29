## Goal

Record the `AAL-042` approval, close the ADR-006 Known Deviation entry, and move Decision Detail 18-20 and INV-19 to INV-22 from Not verified to verified with the new test citations (REQ-006; AC-6).

## Scope
**Release unit**: N/A: evidence-registration row

- Updates `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` (Plan row 17).

## Assumptions

- The approval text already recorded in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (AAL-042 entry, commit `c1eadf27b`) is the approval evidence this document cites; the ADR does not restate the whole decision.
- Test evidence comes from documents 09-11 passing in CI.

## Design decisions

- Replace the "Current Decision Approval (pending)" bullet (`:359`) with a recorded-approval bullet naming the decision scope (registry table shape, registration at first successful ACK, ADMIN decommission procedure, ownership, legal-hold flag) and the 2026-11-29 date with its `governance_03` citation.
- Keep INV-18 and INV-17 untouched: this Plan supplies no evidence for them, and the row-17 wording covers only Decision Detail 18-20 and INV-19 to INV-22.

## Alternatives considered

- Marking INV-21 verified from existing outbox tests: rejected — INV-21's claim is about purge never deleting `pending`/`failed` rows, which only the new retention tests exercise.

## Implementation
### Target file
`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

### Procedure

- Verification rows: update `:292` (Decision Detail 20 capacity signals and retention task state) and the INV block sentence at `:301`, replacing "Not verified ... Expected evidence" with the implemented evidence and test file paths for INV-19 to INV-22; keep INV-17 and INV-18 wording unchanged.
- Known Deviations (`:315-318`): remove the `EVENTBUS-002` bullet. The governance checker forbids a "Resolved" bullet in an ADR Known Deviations list (`tools/check_known_deviation_sync.py` check 1, rule GV-022): a resolved deviation is deleted, and the still-applicable requirements already live in this ADR's current sections (Decision Details 18 to 20, INV-19 to INV-22). Keep the `EVENTBUS-001` bullet (issue adrr005's scope).
- Approval Record: rewrite the pending bullet at `:359` as described above.

### Method

- ADR text only; invariant statement text (`:215-218`) is unchanged, so `tools/check_adr_invariant_matrix.py` compares the same invariant wording against the index and manifest.

### Details

- The file sits exactly at its recorded size ceiling (40950 B, `tools/_docs_size_exceptions.py:74`); the ceiling re-acceptance lands in the same commit as document 25.

## Compatibility considerations

- `docs/10_adr/adr_01_index.md` (document 18) and `registry/manifests/invariant_coverage.yaml` (document 19) must move in the same commit or the invariant-matrix checker reports drift.

## Security considerations

- N/A: documentation.

## Rollback considerations

- N/A: revert the commit; the issue reopens as open in governance.

## Validation plan

- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_invariant_matrix.py`
- `uv run python tools/check_known_deviation_sync.py` (must land in the same commit as document 20, which removes the governance entry)
- `uv run python tools/check_docs_quality.py`

## Completion criteria

- AC-6: ADR-006 cites the new test evidence for INV-19 to INV-22, records the `AAL-042` approval, and closes `EVENTBUS-002` in Known Deviations.

## Out of Scope

- Invariant text changes and the index/manifest updates (documents 18-19).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-111511 | 20261129-111511 | Implemented and validated 2026-11-29: adr structure/invariant-matrix/known-deviation-sync/docs-quality gates pass; adr_006 ceiling 40950 -> 41005 recorded (doc 25 entry landed early). |
| 2 | Run the validation sequence (`rules/tool-gates.md` ADR checks) | Completed | 20261129-111511 | 20261129-111511 | Implemented and validated 2026-11-29: adr structure/invariant-matrix/known-deviation-sync/docs-quality gates pass; adr_006 ceiling 40950 -> 41005 recorded (doc 25 entry landed early). |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
