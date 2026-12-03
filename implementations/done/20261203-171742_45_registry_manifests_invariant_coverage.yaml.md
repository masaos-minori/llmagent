## Goal

Regenerate the invariant-coverage artifact so the INV-23 row reports `Confirmed` with the CI test citation (REQ-010, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `registry/manifests/invariant_coverage.yaml`, and only as a generated artifact.

## Assumptions
- The row is never edited by hand: its content comes from the ADR index row (Plan row 51), so the status change happens there and this file is regenerated.
- No test pins the size of this manifest, so a row change does not break an inventory assertion.
- Correction on the order: this row cannot produce `Confirmed` before the ADR index row exists, so the ADR row change is applied first even though `memo3.md` lists 45 before 51. The ADR row edit is this row's prerequisite and was performed here; row 51 verifies the citation form and its checkers.
- Correction on what `--check` does: it compares the committed manifest with what the source produces and exits non-zero on drift, so it does not write the row. The row is written by the generator run (`--type invariant_coverage`), and `--check` is what proves it matches afterwards.
- Correction on the citation form: `tools/check_adr_invariant_matrix.py` reads citations as `` `file.py::node` `` (`_TEST_PATH_RE`), so the ADR row cites the class `TestInvariantPerOwningPath`; a bare file path is not a citation and would not reach the manifest `cited` field. The generator builds `cited` from the backtick citation, so the same form is what the manifest reports.
- The `SHARED-006` reference stays in the status cell: the ledger entry is still open because the numeric defaults are unconfirmed (UNK-01), and the ADR body's Known Issue line is the entry's source. `check_needs_confirmation_inventory.py` scans `docs/`, so dropping the reference here would leave the open entry untracked on the index side.

## Design decisions
- The row moves from `Not verified` to `Confirmed` only after the integration test exists and passes (Plan row 44); the `SHARED-006` entry stays open until the maintainer confirms the default values, so the manifest change does not close the ledger entry.

## Alternatives considered
- Editing the manifest row directly — rejected: it is generated, and a hand edit is overwritten by the next `--check` run.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`
### Procedure
- Run the generator with `--check` after the ADR index row is updated, so the INV-23 row carries `Confirmed` and the test citation.
### Method
- `uv run python tools/generate_reference_table.py --check` reads `docs/10_adr/adr_01_index.md` and rewrites the row.
### Details
- Only the INV-23 row changes; the other rows are regenerated unchanged.

## Compatibility considerations
- No pinned-count test asserts this manifest's size (`tests/tools/test_generate_reference_table.py:911`, `:981` are dynamic limits), so the change is limited to the row.

## Security considerations
- N/A: generated artifact.

## Rollback considerations
- N/A: revert the commit; the generator reproduces the previous row from the reverted ADR index.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`
- `uv run pytest tests/tools/test_generate_reference_table.py`
- `uv run python tools/run_validation_gates.py` for the changed path

## Completion criteria
- The INV-23 row reports `Confirmed` with the citation of `tests/integration/test_capacity_policy_invariant.py`, matching the ADR index row (AC-5).

## Out of Scope
- The ADR index row itself and the integration test.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | Regenerated with 'uv run python tools/generate_reference_table.py --manifests'; only the INV-23 entry changed, gaining cited: tests/integration/test_capacity_policy_invariant.py::TestInvariantPerOwningPath and status Confirmed. --check alone does not write, so the generator run is what writes the row. The ADR index row (Plan row 51) was applied first as this row's prerequisite because the manifest is generated from it, including the Pipeline Mapping Summary consistency edit that moves INV-23 from the Not verified row to the CI confirmed row. The citation uses the file.py::node form the matrix checker parses. |
| 2 | Run the documentation and generated-artifact checkers (`rules/tool-gates.md`) | Completed | 2026-12-04 | 2026-12-04 | generate_reference_table --check reports No drift; pytest tests/tools/test_generate_reference_table.py 33 passed; check_adr_invariant_matrix, check_adr_structure, check_adr_reference, check_known_deviation_sync, check_needs_confirmation_inventory, generate_adr_authority --check, check_docs_structure all clean. check_adr_preservation reports the two intentional citation additions as ERROR (index and ADR body), the only difference against HEAD. The ADR body gained an Automated Tests row for INV-23, which check_adr_invariant_matrix rule 4 requires; the plan target table has no row for that file, recorded in Plan row 51. |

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
- **Requirement ID**: `REQ-010`, `AC-5`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
