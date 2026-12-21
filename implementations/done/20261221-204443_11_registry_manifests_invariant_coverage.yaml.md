## Goal
- Record the maintainer decision in the ADR-009 INV-11 entry of `registry/manifests/invariant_coverage.yaml` (REQ-005).

## Scope
**Release unit**: Documentation and decision record

- In scope: the INV-11 entry's `expected_evidence` line at `:476` (`a maintainer decision on scripts/db/store_impl.py`), rewritten to the decision this Plan makes (scope removed by deletion, evidence: this Plan and its commit). The INV-06 entry's `expected_evidence` at `:437` keeps the rebuild-comparison wording; its `cited` test is unaffected.
- Plan: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`, row 11.
- `docs/00_index.md` task-scope mapping: no task row maps `registry/manifests/invariant_coverage.yaml` at HEAD; the change is on this Plan's own task scope (REQ-005).

## Assumptions
- The manifest's INV-06 entry names no `store_impl` scope at all at HEAD (corrected in the Plan at verification 2026-12-21); only INV-11 carries the store_impl scope, so only INV-11's entry changes here.
- The matrix checker parses markdown rows in `docs/10_adr/adr_01_index.md`, not YAML manifest entries, as matrix rows (`tests/tools/test_check_adr_invariant_matrix.py`); the manifest edit must stay consistent with the index edit (Plan row 12) so the two agree on the same decision.
- Status values (`Partial`) and `gate`/`timing` fields stay as recorded; only the expected-evidence wording changes, because the decision itself is the evidence.

## Design decisions
- Record the decision as a completed evidence statement rather than moving the invariant to `Confirmed`: no test covers the deleted path, and the deleted path no longer exists, so the entry states that the scope was removed by deletion and points to this Plan as the decision record.
- Keep the entry's shape (`cited`, `expected_evidence`, `gate`, `invariant`, `status`, `timing`) intact so the matrix and manifest parsers keep reading it.

## Alternatives considered
- N/A: the keep route is the Plan's rejected route (UNK-01 resolved as delete).

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure
- At `:476`, replace `a maintainer decision on scripts/db/store_impl.py` with the recorded decision: the `scripts/db/store_impl.py` insert scope was removed by deletion on 2026-12-21; evidence: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md` and its commit.
- Do not change the INV-06 entry (`:432-441`), the INV-11 `cited` test, `gate`, `invariant`, `status`, or `timing`.

### Method
- English prose, one claim per sentence (`rules/skill-runtime.md` Output language); YAML value string stays on one line.

### Details
- HEAD entry `:476`: `  expected_evidence: a maintainer decision on scripts/db/store_impl.py.`
- The matrix checker test `tests/tools/test_check_adr_invariant_matrix.py` is the Plan row's Related Tests reference, not a companion: it is not a row of the Plan's Implementation Target Files, so it is not modified by this procedure.

## Compatibility considerations
- The manifest is a gate input (`rules/tool-gates.md`); the wording change must keep the entry parseable (no new keys, same indentation).

## Security considerations
- N/A: no security-relevant change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_invariant_matrix.py` — Pass (AC-005).
- `uv run python tools/run_validation_gates.py` — Pass.

## Completion criteria
- The INV-11 entry records the deletion decision instead of an open expected evidence, the manifest and the index agree, and the matrix checker is green (AC-005).

## Out of Scope
- `docs/10_adr/adr_01_index.md` rows (Plan row 12); the UNK-02 docs drift in `db_05` (Plan row 10, out of this Plan's scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-073735 | 20261222-073735 | Files: registry/manifests/invariant_coverage.yaml (:476 rewritten to the recorded decision; entry shape and indentation kept; INV-06 entry unchanged), implemented after rows 8-10 wording agreed with Plan row 12 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-073735 | 20261222-073735 | check_adr_invariant_matrix Pass; manifest and index agree on the same decision sentence; gates Pass; end-of-batch full suite Pass, diff-cover Pass. Deviation recorded: the decision sentence was reworded to current-spec phrasing and the YAML value quoted to satisfy check_docs_quality history-phrasing rule and the manifest YAML parser (pre-commit failed on 'was removed by deletion' and on an unquoted scalar containing ': ') |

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
- **Requirement ID**: `REQ-005` (the maintainer decision is recorded)
- **Source issue**: `issues/20261221-055132_dbrev004_store-impl-unused-surface.md`
- **Source plan**: `plans/20261221-135740_dbrev004_store-impl-unused-surface.md`
- **Generated at**: 20261221-204443
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
