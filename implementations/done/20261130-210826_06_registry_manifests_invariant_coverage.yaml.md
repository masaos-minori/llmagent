## Goal

Regenerate the committed coverage manifest row for ADR-012 from the edited index row (REQ-005, the generated output must match its source): the `cited` list of the `INV-01, INV-02, INV-03` row is the generator's output, never hand-edited.

## Scope
**Release unit**: decision record with its derived outputs

Plan row 6, Phase 3, after procedure 05 writes the index row it is generated from.

## Assumptions
- The direction is index → manifest: `tools/generate_reference_table.py:525` names `docs/10_adr/adr_01_index.md` as the source of `invariant_coverage`, and `UNBOUND_MANIFESTS` at `:546-550` is the set that includes it, so writing the YAML by hand would fail the drift check.
- Only the ADR-012 rows change (`:458-469` for `INV-01, INV-02, INV-03`; `:470-478` for `INV-04` is untouched; corrected
  2026-12-01 at HEAD `3f637170d` from `:458-468` and `:470-480`, which are one line short and one line long at the
  current file — the rows end at `:469` and `:478`; recorded as `:453-464` and `:465-472` at HEAD `6836c63a2`, shifted by
  commit `01543a92a`), and the generator's own ordering of the `cited` entries is the expected output, not an ordering this document chooses.
- `check_type`, `gate`, `status`, and `timing` values come from the index row's fields, so they stay as recorded.

### Verification record (2026-12-01, HEAD `3f637170d`)

- Re-verified at HEAD: `tools/generate_reference_table.py:525` names `docs/10_adr/adr_01_index.md` as the source of
  `invariant_coverage`, `UNBOUND_MANIFESTS` at `:546-550` includes it, and `_invariant_coverage_entries()` (`:927`) is the
  generator function registered for it at `:1052`; `generate_reference_table.py --check` reports no drift at HEAD before
  any edit.
- One correction, recorded above: the ADR-012 rows are `:458-469` and `:470-478` at HEAD.
- The `cited` values are the generator's output from the index row's `Verification Status` cell, so this procedure has
  nothing to regenerate until procedure 05 writes that row; the diff must show only the `:458-469` row.
- Executed 2026-12-01 with `generate_reference_table.py --manifests`. `git diff --stat registry/manifests/` shows only
  `invariant_coverage.yaml`, 3 insertions, all inside the ADR-012 `INV-01, INV-02, INV-03` row's `cited` list: the two
  `TestLiveCallToolAuthorization` node ids and `TestHeadDestinationProtection`, each added in the generator's sorted order.
  The `INV-04` row is untouched and no other manifest changed. `generate_reference_table.py --check` exits 0 with no drift.
  The row remains generated, not hand-edited.

## Design decisions
N/A: generated artifact; the only decision is to run the generator rather than edit the file.

## Alternatives considered
N/A: hand-editing is forbidden by the generator's guard for this manifest.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests` and commit the resulting change to the ADR-012 `INV-01, INV-02, INV-03` row.

### Method
N/A: no hand edit; confirm the diff touches only that row.

### Details
- If the generator writes nothing, the index row's citations are what it reads, so the change is incomplete on the index side (procedure 05), not here.

## Compatibility considerations
`generate_reference_table.py --check` is the gate for this artifact, and it also guards the `AUTO-GENERATED` blocks in `docs/`; the graph sections in `adr_01_index.md` are generated from `config/adr_authority.toml` and are not affected by an invariant-text change.

## Security considerations
N/A: generated data file.

## Rollback considerations
N/A: revert the commit, or re-run the generator against the reverted index row.

## Validation plan
- `uv run python tools/generate_reference_table.py --check` — no drift for the ADR-012 row.
- `uv run python tools/check_docs_consistency.py --domain mcp` for the whole change.

## Completion criteria
The committed manifest equals the generator's output for the edited index row, and `--check` exits 0.

## Out of Scope
No hand edit of the YAML, no change to other manifest rows or to the generator itself, no change to the index row (procedure 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest with `--manifests` and commit the ADR-012 row | Completed | — | — | generator run wrote the manifest; diff is 3 insertions in the ADR-012 INV-01, INV-02, INV-03 cited list only |
| 2 | Run `generate_reference_table.py --check` | Completed | — | — | generate_reference_table.py --check reports no drift; check_docs_consistency --domain mcp clean for the whole change |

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
- **Requirement ID**: `REQ-005` (index row, generated manifest, and size ceiling agree)
- **Source issue**: `issues/20261130-092947_adrr018_mcp005-head-protection-scope.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261130-184047_adrr018_mcp005-head-protection-scope.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-210826
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
