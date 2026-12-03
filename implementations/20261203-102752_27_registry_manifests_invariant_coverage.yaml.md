## Goal

Regenerate the invariant-coverage fact manifest so the ADR-008 INV-21 row reflects the test citation (REQ-014; AC-09).

## Scope
**Release unit**: evidence and governance

## Assumptions

- This file is generated from `docs/10_adr/adr_01_index.md` (`tools/generate_reference_table.py:525`); it is not hand-edited.
- The row to change is the ADR-008 INV-21 row at `registry/manifests/invariant_coverage.yaml:383-385`. The row at `registry/manifests/invariant_coverage.yaml:288-290` is ADR-006 EventBus retention, a different invariant that happens to carry the same number, and it must not change.

## Design decisions

- The change comes from regenerating after Plan row 26 updates the index, so the manifest and the index cannot diverge; a hand edit here would be reported as drift by `--check`.

## Alternatives considered

N/A: generated manifest.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure
- Update Plan row 26 first, then run `uv run python tools/generate_reference_table.py --manifests --type invariant_coverage` and `uv run python tools/generate_reference_table.py --check`.

### Method

- Generator output only; no hand-written entry.

### Details

- The regenerated row keeps the same field shape as its neighbours (invariant, verification method, gate, blocking level, evidence); only the coverage value and the evidence reference change.
- The ADR-006 INV-21 row stays `Not verified`, since the EventBus retention invariant has no test yet and is outside this plan.

## Compatibility considerations

- Other rows in the manifest are unchanged.

## Security considerations

N/A: generated coverage data.

## Rollback considerations

N/A: revert the regenerated file.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Manifest drift | `uv run python tools/generate_reference_table.py --check` | Pass |
| Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria

The ADR-008 INV-21 row in the manifest cites the passing contract test, the ADR-006 INV-21 row is unchanged, and the drift check reports no difference from the index.

## Out of Scope

- The index row itself, which is Plan row 26, and ADR-008's invariant text, which is Plan row 1.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest after Plan row 26 | Pending | — | — | Same change set as the index |
| 2 | Run the drift check and the docs gates | Pending | — | — | Confirms ADR-006 INV-21 is unchanged |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Depends on Plan row 26 and the passing test in Plan row 21 | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-014` (the regenerated coverage manifest for INV-21)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
