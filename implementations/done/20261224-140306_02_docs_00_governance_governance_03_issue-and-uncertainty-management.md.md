## Goal
Add the ledger entry AAL-054 (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Part 5 `### Active Items`.

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Changing the chunker so every heading chunk is NULL: rejected in the Plan Design (it would break the approved REQ-004 behavior pinned by tests).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Add under `### Active Items` an entry `#### AAL-054` with the fields ID `AAL-054`, ADR `ADR-009`, Decision `Decision Detail 5, INV-04, and the ChunkSplitter Implementation Note limit the NULL normalized_content rule for Markdown heading chunks to non-Japanese sources and state that a Japanese Markdown heading chunk carries the normalized value.`, Approver `Not recorded`, Date `Not recorded`, Scope `Decision Detail 5, INV-04, and the Implementation Notes sentence`.

### Method
- Use the field layout of the removed AAL-053 entry (visible in `git show 43ff64c16^`).

### Details
- Highest used id is AAL-053; confirm `AAL-054` is unused with `rg -n AAL-054 docs`.

## Compatibility considerations
- No identifier, INV number, or Decision Detail number changes; the Decision text changes only by narrowing to the behavior the code already has.

## Security considerations
N/A: no approval text is written; the change is recorded in the pending form with an unrecorded approver and date.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_needs_confirmation_inventory.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The entry exists with the six fields and unrecorded approver and date.

## Out of Scope
- Other ledger parts and existing entries.

- Any file not named as a target of the Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | done |
| 2 | Run the validation checks named in the Validation plan | Completed | — | — | done |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-133551_ragdoc001_adr009-heading-chunk-normalization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134739_ragdoc001_adr009-heading-chunk-normalization.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-140306
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
