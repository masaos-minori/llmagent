## Goal

Regenerate `registry/manifests/invariant_coverage.yaml` so its `ADR-008 INV-19` entry mirrors the rewritten
matrix row procedure 04 writes: the six cited node ids and the new `cadence` and `expected_evidence` fields,
with `gate`, `status`, `check_type`, and `timing` unchanged (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 2. The manifest is generated from `docs/10_adr/adr_01_index.md`, so it can only be regenerated
after procedure 04 is applied, and it must land in the same commit as procedures 03, 04, 05, 08.

## Assumptions

- Re-verified 2026-11-30 at `eb8797995` after procedures 03, 04, 05, 06 were applied: the `ADR-008 INV-19`
  entry is still at `:355-365` with the same `cadence`, single `cited:` entry, `expected_evidence`, `gate`,
  `invariant`, `status`, and `timing` values the Before block shows. Stale values corrected: sibling Plans landed
  first, so the file is 23482 B with 68 entries (not 15245 B and 64); `ADR-008` appears in 7 entries and the
  entry count stays unchanged by this Plan, which rewrites one entry only. `tools/detect_stale_references.py`
  reported "Procedure is not stale — all referenced constructs found."
- Regenerated values matched the Method After block byte-for-byte apart from YAML line wrapping, as the Details
  section allows: the generator wrapped `expected_evidence` after "covering" rather than after "store".
- Before regeneration `--check` exited 1 with `DRIFT: registry/manifests/invariant_coverage.yaml (manifest
  stale)` and no other manifest reported drift, which is the evidence the regeneration belongs in this commit.
- Line citations as generated: the current entry is
  `registry/manifests/invariant_coverage.yaml:355-365` — `adr: ADR-008`, `cadence: CI once the check covers
  them.`, `check_type: Static Check`, one `cited:` entry
  (`tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations`), `expected_evidence`
  naming `mcp_dedup.sqlite` and `mdq.sqlite`, `gate: Non-Blocking`, `invariant: INV-19`, `status: Partial`,
  `timing: CI`.
- The file is generated output, never hand-edited: entries come from `_invariant_coverage_entries()`
  (`tools/generate_reference_table.py:927-980`), which parses the matrix rows with
  `_COV_ADR_INV_RE` (`:920`) over `_split_row()` (`tools/_adr_matrix_core.py:87`), requires exactly six columns
  (`:947-950`), unpacks them as `Invariant | Statement | Type | Timing | Gate | Verification Status` (`:951-952`),
  and writes `cited:` as `sorted(set(...))` (`:966-968`), entries sorted by `(adr, invariant)` (`:979`), dumped
  with `yaml.safe_dump(..., sort_keys=True)` (`tools/_contract_manifests.py:71-73`).
- Field extraction is order-dependent and reads only the Verification Status cell: `_COV_CITED_RE` (`:921`)
  collects `` `tests/...py` `` tokens with or without a `::` node, `_COV_CADENCE_RE` (`:922`) captures between
  `Cadence:` and `Expected evidence:`, and `_COV_EXPECTED_RE` (`:923`) captures between `Expected evidence:` and
  ` Owner:` (`:966-974`). Procedure 04 keeps that field order, which is what makes the regenerated values
  correct.
- The three optional keys appear whenever the Status cell contains them; the generator does not gate them by
  status. The status value itself comes from `_MATRIX_STATUS_TOKENS` (`:919`) matching the cell's prefix
  (`:953-957`), and the `ADR-008 INV-19` cell keeps its `Partial` prefix.
- `check_type` is the matrix `Type` column verbatim (`:952`, `:962`); procedure 04 does not change that cell, so
  the regenerated entry keeps `check_type: Static Check`, and `timing` keeps `CI` (`:963`).
- Entry count stays 64 as generated (68 today: sibling Plans added entries; see the first bullet): this Plan
  rewrites an existing entry and adds no matrix row.
- The file is 23482 B before regeneration and 23918 B after it, with no entry in
  `tools/_docs_size_exceptions.py`; it lives under `registry/`, which `tools/check_docs_structure.py` does not
  collect (`docs/**/*.md` glob default, `:442`).
- Overlap judgment (`tools/check_plan_target_rows.py`, re-run 2026-11-30): Plans `adrr011` and `adrr012` also
  target this file. Judged **compatible**: each Plan regenerates the whole file from the index as it exists at
  its own commit, so no hand-written entry is shared between Plans.

## Design decisions

- Regenerate rather than patch the entry: the generator reuses the matrix row parsers, which is the repository
  rule of one parsing implementation, and a hand-written entry would drift the next time the manifest is
  regenerated.
- Run the generator twice and verify byte-identity, then verify with `--check` and a file-scoped `git diff`:
  idempotence plus a diff limited to the `ADR-008 INV-19` entry is the evidence that the manifest matches the
  index exactly.

## Alternatives considered

- Edit the YAML lines at `:355-365` by hand: rejected, the next generator run silently rewrites them, and the
  `cadence` / `expected_evidence` values must be byte-derived from the row to survive
  `tools/generate_reference_table.py --check`.
- Skip the manifest and let the CI drift gate fail: rejected. The CI `lint` job regenerates every manifest and
  fails on any leftover diff (`.github/workflows/ci.yml:36-39`), and `tools/generate_reference_table.py --check`
  (run at `.github/workflows/ci.yml:34-35`) reports `registry/manifests/invariant_coverage.yaml (manifest stale)`
  through `check_manifest_drift()` (`tools/generate_reference_table.py:1144-1154`) when the committed entry no
  longer equals the entry rebuilt from the index.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure

1. Apply procedure 04 to `docs/10_adr/adr_01_index.md` first (the generator reads the index), and apply
   procedure 03 to the ADR body so the body/index containment check holds.
2. Run `uv run python tools/generate_reference_table.py --manifests`.
3. Confirm the regenerated `ADR-008 INV-19` entry matches the Before/After shape in Method, including the
   six sorted `cited:` entries.
4. Run `uv run python tools/generate_reference_table.py --manifests` a second time and confirm the file is
   byte-identical (idempotence).
5. Run `uv run python tools/generate_reference_table.py --check` -> exit 0.
6. Confirm `git diff --stat` shows no change to any other manifest under `registry/manifests/`, and that
   `git diff registry/manifests/invariant_coverage.yaml` touches only the `ADR-008 INV-19` entry.

### Method

```text
# Before (:355-365):
- adr: ADR-008
  cadence: CI once the check covers them.
  check_type: Static Check
  cited:
  - tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations
  expected_evidence: extend the check to `mcp_dedup.sqlite` and `mdq.sqlite` with
    a real automated test.
  gate: Non-Blocking
  invariant: INV-19
  status: Partial
  timing: CI
# After (generated from the row procedure 04 writes; keys in sorted order, six `cited:` entries):
- adr: ADR-008
  cadence: CI.
  check_type: Static Check
  cited:
  - tests/tools/test_check_db_separation.py::test_detects_attach_of_mdq_store
  - tests/tools/test_check_db_separation.py::test_detects_cross_store_foreign_key_into_mdq
  - tests/tools/test_check_db_separation.py::test_detects_mdq_shared_physical_path
  - tests/tools/test_check_db_separation.py::test_detects_qualified_mdq_table_access
  - tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations
  - tests/tools/test_check_db_separation.py::test_table_name_overlap_outside_allowlist_reported
  expected_evidence: maintainer decision on the `mcp_dedup.` store alias and on covering store
    paths beyond the six registered values.
  gate: Non-Blocking
  invariant: INV-19
  status: Partial
  timing: CI
```

### Details

- The `cited:` list appears only because the row cites pytest node ids: the current entry has one entry
  (`tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations`), and procedure 04's cell
  cites six node ids, so the regenerated entry has six. `_COV_CITED_RE` (`tools/generate_reference_table.py:921`)
  also matches a bare `` `tests/…py` `` token with no `::` node, which is why procedure 04 cites node ids only: a
  bare token would appear in `cited:` without `.github/run_cited_adr_tests.py` ever executing it.
- `cadence: CI once the check covers them.` becomes `cadence: CI.` because the generator copies the text after
  `Cadence:` verbatim; procedure 04 removes the trailing clause the checker now satisfies.
- `gate`, `status`, `check_type`, and `timing` must be unchanged; if any of them changes, the row written by
  procedure 04 changed a cell this document does not intend to change, and `--check` would report the entry as
  stale.
- The regenerated `expected_evidence` text must match the row's `Expected evidence:` text byte-for-byte apart
  from YAML line wrapping; a mismatch between the two wordings is the gap this document exists to close.

## Compatibility considerations

- Procedure 04 must be applied before this run, and the two must be committed together with procedures 03, 05,
  and 08: a manifest generated from an unrewritten index would reintroduce the stale evidence sentence.
- The committed manifest aligns with the index only through regeneration: `check_manifest_drift()`
  (`tools/generate_reference_table.py:1144-1154`) compares the committed file against `build_manifest(name)`
  rebuilt from `docs/10_adr/adr_01_index.md` (`_MANIFEST_SOURCES` `:525`), and CI runs the regeneration plus a diff
  check (`.github/workflows/ci.yml:36-39`). No test compares the manifest against the index row directly
  (`tests/tools/test_generate_reference_table.py` tests the generator's behaviour), and nothing parses the
  Pipeline Mapping Summary table: `_invariant_coverage_entries()` skips its rows because they fail
  `_COV_ADR_INV_RE` (`tools/generate_reference_table.py:942-946`), so regeneration is the only alignment path.
- If adrr011 or adrr012 lands first, the regeneration still produces the correct file for the then-current
  index; re-verify the entry line numbers before diffing, since other Plans add or move entries.

## Security considerations

`N/A: generated evidence registry. The entry is what automated drift tests compare against the matrix, so a
stale entry silently approves an unverified invariant.`

## Rollback considerations

`N/A: revert the commit`, which restores the entry to its pre-change eleven lines together with the matrix row,
body row, ceilings, and tool-description row that the entry mirrors.

## Validation plan

1. `uv run python tools/generate_reference_table.py --check` after regeneration -> exit 0 (AC-7, AC-10). Before
   regeneration it reports `registry/manifests/invariant_coverage.yaml (manifest stale)`, which is the evidence the
   regeneration belongs in the same commit.
2. `uv run python tools/generate_reference_table.py --manifests` twice -> the file is byte-identical after the
   second run.
3. `uv run pytest tests/tools/test_generate_reference_table.py -q` -> exit 0 (AC-10).
4. CI's own shape: `uv run python tools/generate_reference_table.py --manifests` then
   `git diff --exit-code registry/manifests/` (`ci.yml:36-39`) -> exit 0 once the regenerated file is staged.
5. `git diff registry/manifests/invariant_coverage.yaml` -> only the `ADR-008 INV-19` entry changed;
   `git diff --stat registry/manifests/` -> no other manifest touched.

## Completion criteria

- The `ADR-008 INV-19` entry carries `cadence: CI.`, the six cited node ids procedure 04 cites, and the
  maintainer-decision `expected_evidence` text, with `gate: Non-Blocking`, `status: Partial`,
  `check_type: Static Check`, and `timing: CI` unchanged.
- The manifest is byte-identical under a second regeneration and `--check` exits 0.
- The manifest's evidence wording and procedure 04's row wording describe the same remaining gap (AC-7).

## Out of Scope

- Any hand edit of a generated manifest, and any change to the generator (`tools/generate_reference_table.py`,
  `tools/_contract_manifests.py`).
- The matrix row, ADR body row, ceilings, and tool-description row (procedures 04, 03, 05, 08).
- Adding or removing manifest entries: the entry count stays 64.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply procedures 04 and 03, then run `--manifests` | Completed | 2026-11-30 | 2026-11-30 | REQ-007; generator exit 0 |
| 2 | Confirm the regenerated `ADR-008 INV-19` entry matches the Method After block, six `cited:` entries | Completed | 2026-11-30 | 2026-11-30 | AC-7; six sorted `cited:` entries, `cadence: CI.`, `gate`/`status`/`check_type`/`timing` unchanged; `expected_evidence` differs only in YAML wrap position |
| 3 | Re-run `--manifests` and confirm the file is byte-identical | Completed | 2026-11-30 | 2026-11-30 | md5sum -c: OK (idempotent) |
| 4 | Run `--check` -> exit 0 | Completed | 2026-11-30 | 2026-11-30 | AC-7, AC-10; before: exit 1 with "manifest stale", after: exit 0 "No drift found" |
| 5 | Run `uv run pytest tests/tools/test_generate_reference_table.py -q` | Completed | 2026-11-30 | 2026-11-30 | AC-10; 33 passed |
| 6 | Confirm `git diff` touches only the `ADR-008 INV-19` entry and no other manifest | Completed | 2026-11-30 | 2026-11-30 | AC-7; `git diff --stat registry/manifests/` shows 1 file, 8 insertions / 3 deletions, all inside the `ADR-008 INV-19` entry. CI shape check: staged, regenerated, `git diff --exit-code registry/manifests/` exit 0. Changed files: `registry/manifests/invariant_coverage.yaml` |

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
- **Requirement ID**: `REQ-007` (update ADR-008 INV-19 evidence after the six-store coverage passes)
- **Source issue**: issues/20261125-103315_adrr009_db-separation-mdq.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-220018_adrr009_db-separation-mdq.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-091329
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
