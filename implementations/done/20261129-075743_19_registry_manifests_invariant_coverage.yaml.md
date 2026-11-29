## Goal

Regenerate the invariant-coverage manifest so the ADR-006 INV-19 to INV-22 entries carry the verified status and cited test paths (REQ-006; AC-6).

## Scope
**Release unit**: N/A: evidence-registration row (generated manifest)

- Updates `registry/manifests/invariant_coverage.yaml` (Plan row 19).

## Assumptions

- The manifest is generated: `tools/generate_reference_table.py` builds `invariant_coverage` entries from the `docs/10_adr/adr_01_index.md` invariant matrix (the tool's source map lists `invariant_coverage` with `docs/10_adr/adr_01_index.md` as its source), so the entries follow document 18 rather than being hand-edited.
- The identically numbered ADR-008 entries at `:329-347` are a different invariant set this Plan does not change.

## Design decisions

- Never hand-edit the YAML: edit the index rows (document 18) and regenerate; a hand-edited manifest fails `--check` at the next run.

## Alternatives considered

- Editing the four entries directly: rejected — generated content, and CI compares it against the live source.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure

- After document 18 lands in the same commit, run `uv run python tools/generate_reference_table.py --manifests` and commit the regenerated file.
- Confirm the regenerated diff touches only the four ADR-006 entries (status becomes `Confirmed` and each gains a `cited:` list with the new test node IDs).

### Method

- Tool-generated write; no manual YAML editing.

### Details

- The ADR-006 entries are at `:241-260`; entries appear in index order, so unchanged neighbours keep their byte-identical positions.

## Compatibility considerations

- `registry/` is rsynced by `deploy/deploy.sh:82`, so the manifest reaches the deployed host with the commit.

## Security considerations

- N/A: generated metadata.

## Rollback considerations

- N/A: revert the commit; the manifest regenerates back to Not verified from the reverted index.

## Validation plan

- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/check_adr_invariant_matrix.py`
- `uv run pytest tests/tools/test_generate_reference_table.py -q`

## Completion criteria

- AC-6: the manifest reports INV-19 to INV-22 as Confirmed with the new test citations and `--check` reports no drift.

## Out of Scope

- The index rows themselves (document 18) and the ADR-008 entries.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-111920 | 20261129-111920 | Implemented and validated 2026-11-29: manifest regenerated from index; --check no drift; matrix + generator tests pass. |
| 2 | Run the validation sequence (`rules/tool-gates.md` manifest checks) | Completed | 20261129-111920 | 20261129-111920 | Implemented and validated 2026-11-29: manifest regenerated from index; --check no drift; matrix + generator tests pass. |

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
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
