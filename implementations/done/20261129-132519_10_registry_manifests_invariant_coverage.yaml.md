## Goal
- Regenerate `registry/manifests/invariant_coverage.yaml` so the ADR-006 INV-18 entry carries the new test paths and the ADR-008 INV-22 entry reflects the EventBus-half evidence (REQ-004; AC-4).

## Scope
**Release unit**: N/A: not part of a release unit
- Tool-generated update landing in the same commit as procedure 08, after the `jsonl-removal` tests pass (Plan Step 3).

## Assumptions
- The manifest is generated from the `adr_01_index` matrix rows by `tools/generate_reference_table.py --manifests` (executed adrr004 precedent, `implementations/done/20261129-075743_19_registry_manifests_invariant_coverage.yaml.md`); no manual YAML editing.
- Current entries: ADR-006 INV-18 at `:233-238` (status `Not verified`, no `cited:` key) and ADR-008 INV-22 at `:361-366` (status `Not verified`) (re-verified 2026-11-29).

## Design decisions
- Regeneration-only: the status and cited values arrive from procedure 08's cells, keeping index and manifest byte-consistent by construction.

## Alternatives considered
- Direct YAML edits: rejected — the generator is the canonical source and a hand edit would drift from the index cells the coverage checkers compare.

## Compatibility considerations
- Entries appear in index order, so unchanged neighbours keep byte-identical positions; `registry/` is rsynced by `deploy/deploy.sh`, so the manifest reaches the deployed host with the commit.

## Security considerations
- N/A: generated metadata.

## Rollback considerations
- N/A: revert the commit; the manifest regenerates back from the reverted index.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`
### Procedure
1. After procedure 08 lands in the same commit, run `uv run python tools/generate_reference_table.py --manifests` and keep the regenerated file.
2. Confirm the regenerated diff touches only two entries: ADR-006 INV-18 (status becomes `Confirmed`, gains a `cited:` list with the three test node IDs) and ADR-008 INV-22 (status becomes `Partial`, gains the scan-test node ID).
### Method
- Tool-generated write; no manual YAML editing.
### Details
- If the diff touches any other entry, procedure 08's cells are wrong — fix procedure 08 and regenerate rather than hand-editing the manifest.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Generator idempotence | `uv run python tools/generate_reference_table.py --check` | Exit 0 |
| Invariant matrix | `uv run python tools/check_adr_invariant_matrix.py` | Exit 0 |
| Generator tests | `uv run pytest tests/tools/test_generate_reference_table.py -q` | All pass |

## Completion criteria
- AC-4: the manifest shows ADR-006 INV-18 Confirmed with the cited tests and ADR-008 INV-22 Partial, matching the index rows exactly.

## Out of Scope
- The index cell edits (procedure 08) and the ADR-008 prose (procedure 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest after procedure 08 per Implementation > Procedure | Completed | 2026-11-29 | 2026-11-29 | Same commit as procedure 08 |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-11-29 | 2026-11-29 |  |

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
- **Requirement ID**: `REQ-004` (manifest mirrors the updated ADR rows)
- **Source issue**: issues/20261125-103311_adrr005_eventbus-jsonl-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-183615_adrr005_eventbus-jsonl-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-132519
- **Related target files**: `registry/manifests/invariant_coverage.yaml`