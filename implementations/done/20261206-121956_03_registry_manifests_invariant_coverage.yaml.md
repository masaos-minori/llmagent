## Goal

Regenerate `registry/manifests/invariant_coverage.yaml` from the changed `docs/10_adr/adr_01_index.md` rows through the generator (REQ-003); the manifest must never be hand-edited.

## Scope
**Release unit**: N/A: not part of a release unit

Phase 3 (row 3) of Plan `plans/20261206-111649_amem010_final-validation-gate.md`.

## Assumptions

- The manifest content changes only as the generator's parse of the row-2 index edits; no wording decision belongs here.
- The generator-owned block rule (ADR-015 INV-01) holds: hand-editing this file is prohibited, so the change exists only after the generator runs.

## Design decisions

- Run the generator, then verify with `--check`; the committed content must come from the generator, keeping the CI drift check green.

## Alternatives considered

N/A: hand-editing is prohibited by the generator-ownership rule.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure
Regenerate the manifest from the index with `uv run python tools/generate_reference_table.py --manifests` after Plan row 2 lands.

### Method
`_invariant_coverage_entries()` at `tools/generate_reference_table.py:946` parses `docs/10_adr/adr_01_index.md`; the regenerated content is the record. Do not edit the file by hand.

### Details
N/A: generator output only; nothing a reader cannot infer from the Plan requirement.

## Compatibility considerations

Consumers read the manifest as data. CI compares the committed manifest against the generator output (`Regenerate contract manifests` step and `git diff --exit-code registry/manifests/` in `.github/workflows/ci.yml`), so the regenerated file must be committed.

## Security considerations

N/A: generated artifact.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/generate_reference_table.py --manifests`, then `uv run python tools/generate_reference_table.py --check`: no drift after regeneration.
- `uv run pytest tests/tools/test_generate_reference_table.py`: passes (AC-3).

## Completion criteria

The committed manifest equals the regenerated content of the changed index rows, and the drift check exits 0 (AC-3).

## Out of Scope

No hand edit of the manifest. No generator code change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the generator per Procedure/Method after Plan row 2 lands | Completed | — | 20261206-125724 | Generator-owned; no hand edit Completed via the generator after Plan row 2 landed; the manifest gained two citations (tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations for INV-21, tests/tools/test_removed_memory_surface_scan.py for INV-22). No hand edit. |
| 2 | Run the documentation checkers per Validation plan (`rules/tool-gates.md`) | Completed | — | 20261206-125724 | generate_reference_table.py --check reports no drift; tests/tools/test_generate_reference_table.py passes; the other manifests were unchanged by the run. Coverage gate N/A: generated artifact. |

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
- **Requirement ID**: REQ-003 (regenerated coverage manifest from the changed index rows)
- **Source issue**: `issues/20261127-085938_amem010_final-validation-gate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-111649_amem010_final-validation-gate.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-121956
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
