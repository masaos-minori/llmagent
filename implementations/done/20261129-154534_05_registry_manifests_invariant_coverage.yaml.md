# adrr007 procedure 05: regenerate the invariant-coverage manifest

## Goal

Regenerate `registry/manifests/invariant_coverage.yaml` so the manifest carries the
`ADR-002 INV-04` entry produced by procedure 03 (`REQ-005`), with no drift between the matrix,
the manifest, and the committed artifact.

## Scope
**Release unit**: N/A: not part of a release unit

Phase 2 of the plan, same commit as procedure 03 and procedure 04: the manifest is generated from
the matrix rows, so a commit that changes the row without regenerating the manifest fails the
drift check.

## Assumptions

- The manifest is a generated artifact: `_MANIFEST_SOURCES["invariant_coverage"]` names
  `docs/10_adr/adr_01_index.md` at `tools/generate_reference_table.py:511` (the entry is `:525`),
  and `_invariant_coverage_entries` at `:927` builds one entry per matrix row by reusing the
  `tools/check_adr_invariant_matrix.py` parsers.
- The file holds 63 entries today (re-verified 2026-11-29), so this regeneration yields 64.
- Entry shape is derived, not authored: `tools/generate_reference_table.py:952` and `:961` copy
  the row's Type, Timing, and Gate columns, `:966-968` adds `cited` only when the status cell
  names a test path, and the cadence and expected-evidence fields are added only when the cell
  carries those labels. Procedure 03's row names no path and no label, so the entry gains no
  `cited` key, matching the `ADR-008 INV-20` entry at `registry/manifests/invariant_coverage.yaml:353-358`.
- `invariant_coverage` is a fact manifest with no guard block of its own
  (`tools/generate_reference_table.py:495-499`), so no other documentation file is rewritten by
  the regeneration.
- Overlap note (plan Assumptions): adrr004, adrr005, and adrr008 also regenerate this manifest.
  **Compatible**: entries are sorted by `adr` then `invariant`, so the added `ADR-002` entry lands
  between the existing `ADR-002 INV-03` entry and the `ADR-003` entries, and no entry that another
  plan owns is rewritten. Re-run the generator after any of them lands.

## Design decisions

- Regenerate rather than hand-edit: the committed artifact must stay byte-identical to what the
  generator produces, which is what `--check` compares.
- Keep the regeneration in the same commit as the row it mirrors, per the plan's Phase 2 rule.

## Alternatives considered

- Hand-write the entry into the YAML: rejected, `--check` reports manifest-versus-source drift and
  the next regeneration would drop the hand-written formatting.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure

1. Run `uv run python tools/generate_reference_table.py --manifests` after procedure 03 is applied.
2. Confirm the new entry appears and that the diff contains only that entry.
3. Run `uv run python tools/generate_reference_table.py --check` and confirm exit 0.

### Method

- Expected new entry (key order follows the generator's YAML dump, alphabetical per entry):

  ```text
  - adr: ADR-002
    check_type: Integration Test
    gate: Non-Blocking
    invariant: INV-04
    status: Not verified
    timing: CI
  ```

- If the diff touches any other manifest file, stop and re-read the plan: the regeneration
  refreshes every registered manifest, so an unexpected diff means another plan's source changed
  in the working tree, not this one.

### Details

- Do not edit `tools/generate_reference_table.py`: this row consumes the generator, it does not
  change it.
- The `--manifests` run also re-renders the guarded documentation blocks from their manifests;
  with only the matrix row changed, those blocks stay byte-identical.

## Compatibility considerations

- `tests/tools/test_generate_reference_table.py` derives its invariant-coverage assertions from the
  entry list (`:394`, `:545-556`, `:589`) and pins no literal manifest count, so the added entry
  does not break a pin.
- `.github/run_cited_adr_tests.py` reads test nodes from the matrix, not from this manifest, so the
  citation-free entry keeps the pinned cited-node count at 107.

## Security considerations

`N/A: generated artifact; the row it mirrors records a Non-Blocking status.`

## Rollback considerations

`N/A: revert the commit`, which regenerates the manifest back to 63 entries.

## Validation plan

1. `uv run python tools/generate_reference_table.py --manifests` -> exit 0.
2. `uv run python tools/generate_reference_table.py --check` -> exit 0, no drift.
3. Entry count check: 64 entries, with `ADR-002 INV-04` present as `Not verified` and `Non-Blocking`
   and no `cited` key.
4. `uv run pytest tests/tools/test_generate_reference_table.py -q` -> passes unchanged.

## Completion criteria

- The manifest contains one `ADR-002` `INV-04` entry with `check_type: Integration Test`,
  `gate: Non-Blocking`, `status: Not verified`, `timing: CI`, and no `cited` key.
- `--check` exits 0 for every registered manifest.
- The committed diff for this file is the single new entry.

## Out of Scope

- `docs/10_adr/adr_01_index.md` (procedure 03) and `tools/_docs_size_exceptions.py` (procedure 04).
- `tools/generate_reference_table.py`: reference only.
- Registering the new tests as matrix citations, and any gate-promotion decision (`UNK-01`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run `--manifests` and confirm the single new entry | Completed | 20261129-164322 | 20261129-164430 | regenerated after procedure 03; single new entry: ADR-002 INV-04, Integration Test, Non-Blocking, Not verified, CI, no cited key; 63 -> 64 entries |
| 2 | Run `--check` and the manifest tests named in Validation plan | Completed | 20261129-164430 | 20261129-164910 | generate_reference_table --check exit 0 no drift; tests/tools/test_generate_reference_table.py + tests/test_run_cited_adr_tests.py 44 passed (cited-node pin 107 unaffected: new row cites no node); no other doc rewritten per procedure Scope; step5/6 N/A: no docs/00_index.md task-scope mapping for registry/manifests; row stays In Progress until end-of-batch run end-of-batch run passed: 16683 passed / 4 skipped, 0 new failures vs baseline (compare_test_baseline), diff-cover >=90 pass |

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
- **Requirement ID**: `REQ-005` (the manifest entry must be regenerated from the new matrix row)
- **Source issue**: issues/20261125-103313_adrr007_adr002-inv04-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-200358_adrr007_adr002-inv04-coverage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-154534
- **Related target files**: `registry/manifests/invariant_coverage.yaml`