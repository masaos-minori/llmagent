# Implementation Procedure: registry/manifests/invariant_coverage.yaml

## Goal
- Carry the new test node ids into the invariant-coverage manifest so the invariant entries that already
  cover these claims cite the new evidence (REQ-006, AC-006).

## Scope
**Release unit**: read-path change and its generated reference outputs

## Assumptions
- Evidence taken from the Plan's recorded revision `f7f7fcce38266111dfb769029b691db3ca98057f`;
  `check_evidence_freshness.py` reports this file unchanged since that revision.
- Step 3a correction of the row's direction: `generate_reference_table.py`'s `_MANIFEST_SOURCES` maps
  `invariant_coverage` to `docs/10_adr/adr_01_index.md`, so the manifest is generated from the index matrix
  rows, not hand-written, and fact manifests such as `invariant_coverage` have no guard block of their own
  (`tools/generate_reference_table.py`, lines 497-500, 525, 549). The citation text is therefore written in
  the index rows by procedure 11, and this file changes only through `--manifests`. Step 3a correction
  (2026-12-03): the plan's entry line numbers (258-268 for INV-19, 269-274 for INV-20) are stale at current
  source, where the INV-19 entry is at lines 256-266 and the INV-20 entry at 267-274; the line numbers do not
  affect the procedure, which regenerates the whole file.
- The manifest's `cited:` lists are sorted by the generator, so the order written in the index row is a
  human choice; the regenerated file shows the sorted order.
- Every entry in the manifest carries an `invariant` field, so a claim with no existing row would need a new
  invariant identifier, which is an owner decision; this Plan extends existing entries only.
- The overlap on `docs/10_adr/adr_01_index.md` with the plan `auditsql001` (`plans/done/20261202-210050_auditsql001_audit-domain-writer-boundary.md`) is judged compatible per Step 8b: that plan adds rows for a
  new ADR and its invariants, while this Plan extends the citations of the existing ADR-006 entries. The two
  designs do not contradict each other on that file, and the size ceiling is re-recorded by whichever plan
  implements later.
- 不明 (UNK-06, recorded in the Plan): no matrix row covers the `/health` `retention` snapshot reporting, so
  the node id of the new test in `tests/eventbus/test_eventbus_health.py` has no entry to extend, and AC-006
  cannot be met for that test without an owner decision on a new invariant row.
- 不明 (UNK-07, recorded in the Plan): the Plan names INV-20 for the retained-history part, but INV-20's row
  wording covers only the floor and the HTTP 410 response, while the new bounds tests prove the upper edge
  of the retained history, which is the claim of the ADR-006 INV-19 row. The entry that the bounds evidence
  extends must be confirmed by the owner before the citation is written; the procedure below assumes INV-19
  and writes nothing to INV-20.

## Design decisions
- Extend the ADR-006 INV-19 row's citations with the three node ids this Plan creates:
  `tests/eventbus/test_eventbus_retention.py::TestRetainedHistoryBounds` (new),
  `tests/eventbus/test_eventbus_retention.py::TestParticipantStabilityAcrossLifecycleEvents` (new), and
  `tests/eventbus/test_authz_generation_ttl.py::TestTTLExpiryIsNotDecommission` (new).
- Write the citations in the index rows (procedure 11) and regenerate this manifest, so the committed
  artifact and its source stay in agreement with the drift check.

## Alternatives considered
- Hand-editing the manifest's `cited:` lists: rejected, `--check` compares the committed manifest with the
  index matrix, so a hand-edited entry drifts from the generator output.
- Adding a new manifest entry with a new invariant identifier: rejected, an invariant identifier is an owner
  decision and no approved claim text covers the health reporting surface.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests` after procedure 11 writes the extended
  citations, and commit the regenerated `invariant_coverage` entry for ADR-006 INV-19.

### Method
- Nothing is typed here: the entry's `invariant`, `check_type`, `cited`, `gate`, `status` and `timing` fields
  are read from the index matrix row by `tools/_adr_matrix_core.py`'s row reader, which the generator reuses
  in-process.

### Details
- The regenerated entry's `cited:` list must be in the generator's sorted order; do not re-sort it by hand.
- Do not change the entry's `status`, `gate` or `check_type`: the Plan adds evidence, not a new claim.

## Compatibility considerations
- `tools/check_adr_invariant_matrix.py` verifies that each cited node exists and that body-cited test files
  are contained in the index citations for the invariant; extra index citations are allowed, so adding these
  node ids cannot break rule 3, but the node ids must match the class names written by procedures 03 and 05.
- `tests/tools/test_check_adr_invariant_matrix.py` is the validation companion named by the Plan row 10.
- The index matrix row itself is procedure 11's target; the two must come from the same pass.

## Security considerations
N/A: manifest of evidence citations.

## Rollback considerations
N/A: revert the commit; re-running the generator after a revert reproduces the previous content.

## Validation plan
- `uv run python tools/check_adr_invariant_matrix.py` — every cited node resolves, including the three new
  node ids (AC-006).
- `uv run python tools/generate_reference_table.py --check` — no drift between the manifest and the index.
- `uv run pytest tests/tools/test_check_adr_invariant_matrix.py -q` — passes.

## Completion criteria
- The ADR-006 INV-19 entry cites the three new node ids and `check_adr_invariant_matrix.py` reports every
  cited node as existing (AC-006), with no new invariant identifier introduced.

## Out of Scope
- The `/health` snapshot test's node id (UNK-06) and any decision about which entry the bounds tests extend
  (UNK-07).
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`: no Known Issue or Approval Ledger
  entry is created or closed from this Plan (REQ-007).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest from the extended index rows written by procedure 11 | Completed | 20261203-003700 | 20261203-003755 | Plan Phase 3; REQ-006; runs after procedures 03, 05 and 11; Files: registry/manifests/invariant_coverage.yaml; regenerated from the index matrix, the ADR-006 INV-19 entry gains the three node ids in the generator's sorted order; status, gate and check_type unchanged; UNK-06 and UNK-07 left for the owner |
| 2 | Run the matrix checker and the generator drift check | Completed | 20261203-003700 | 20261203-003755 | rules/tool-gates.md rows for the ADR matrix and generated outputs; check_adr_invariant_matrix.py no findings; generate_reference_table.py --check passes; companion tests 105 passed; run_cited_adr_tests.py passes |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker. UNK-06 and UNK-07 are `Blocking? False` and do not gate the entries this row extends | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no standalone Unknown or Risk issue file is filed; UNK-06 and UNK-07 are recorded in the Plan's Unknowns table | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-006` (extend the invariant-coverage citations)
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-215952_amem004_eventbus-retention-registry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-223503
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
