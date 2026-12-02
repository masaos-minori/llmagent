# Implementation Procedure: docs/24_eventbus/eventbus_08_reference_api.md

## Goal
- Let the guarded signature table gain the one row for the new symbol in `scripts/eventbus/retention.py` through the generator, not by hand (REQ-005 generated block).

## Scope
**Release unit**: read-path change and its generated reference outputs

## Assumptions
- Evidence taken from the Plan's recorded revision `f7f7fcce38266111dfb769029b691db3ca98057f`; `check_evidence_freshness.py` reports this file unchanged since that revision.
- The document states the signature table is generated, and `tools/generate_reference_table.py` maps `eventbus_api` to it (`tools/generate_reference_table.py:525`); Step 3a correction (2026-12-03): at current source the `eventbus` doc mapping resolves to line 115 (`docs/24_eventbus/eventbus_08_reference_api.md`), while line 525 is the `invariant_coverage` mapping. The block boundaries are the `AUTO-GENERATED` markers at `docs/24_eventbus/eventbus_08_reference_api.md:45` and `:150`.
- The file is 18112 B, under `MAX_SIZE` 32768 B, so the added row does not need a size exception.

## Design decisions
- Only the guarded block changes; prose outside the markers is untouched, which is what keeps `tools/check_docs_structure.py` and the drift check in agreement.

## Alternatives considered
N/A: generated block, no design alternative.

## Implementation
### Target file
`docs/24_eventbus/eventbus_08_reference_api.md`

### Procedure
- Regenerate the guarded block with `uv run python tools/generate_reference_table.py --manifests --type eventbus` in the same run that regenerates `registry/manifests/eventbus_api.yaml` (procedure 08).

### Method
- Do not type the row: the generator renders the signature and description from `scripts/eventbus/retention.py`, so the table content is a consequence of procedure 01.

### Details
- Commit the regenerated block with the manifest, so the CI drift gate sees a consistent pair.

## Compatibility considerations
- `tests/tools/test_generate_reference_table.py` is the validation companion named by the Plan row 9.
- The row order inside the block is the generator's, so a later procedure must not re-sort it by hand.

## Security considerations
N/A: generated documentation block.

## Rollback considerations
N/A: revert the commit; re-running the generator after a revert reproduces the previous block.

## Validation plan
- `uv run python tools/generate_reference_table.py --check --type eventbus` — no drift between manifest, guarded block, and live sources (AC-005).
- `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_08_reference_api.md` — passes, file stays under `MAX_SIZE`.

## Completion criteria
- The guarded block contains exactly one new row for `get_latest_available_seq` matching the manifest entry, and `--check` reports no drift (AC-005).

## Out of Scope
- The prose sections of the reference document, and the `docs/10_adr/adr_01_index.md` matrix row, which is procedure 11's target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the guarded block from the manifest in the same run as procedure 08 | Completed | 20261203-003600 | 20261203-003700 | Plan Phase 3; REQ-005; Files: docs/24_eventbus/eventbus_08_reference_api.md; guarded block re-rendered by the generator in the same run as procedure 08 (one new row); no hand edit |
| 2 | Run the generator drift check and the docs structure checker | Completed | 20261203-003600 | 20261203-003755 | rules/tool-gates.md rows 45 and 19; drift check passes; check_docs_structure.py all checks passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no standalone Unknown or Risk issue file is filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (regenerate the generated outputs the new public symbol enters)
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-215952_amem004_eventbus-retention-registry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-223503
- **Related target files**: `docs/24_eventbus/eventbus_08_reference_api.md`
