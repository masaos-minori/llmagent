## Goal

Regenerate the invariant-coverage artifact so the INV-23 row reports `Confirmed` with the CI test citation (REQ-010, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `registry/manifests/invariant_coverage.yaml`, and only as a generated artifact.

## Assumptions
- The row is never edited by hand: its content comes from the ADR index row (Plan row 51), so the status change happens there and this file is regenerated.
- No test pins the size of this manifest, so a row change does not break an inventory assertion.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 44 and 51 |
| 2 | Run the documentation and generated-artifact checkers (`rules/tool-gates.md`) | Pending | — | — | `run_validation_gates.py`, `generate_reference_table.py --check` |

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
