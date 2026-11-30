## Goal

Regenerate `registry/manifests/invariant_coverage.yaml` so the four new ADR-009 matrix rows appear as
manifest entries with `Partial` status and `Non-Blocking` gate, generated rather than hand-edited
(`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 2, same commit as procedures 04, 05, 06, 07. The manifest is derived from procedure 05's
matrix rows, and CI's drift step compares the committed file against a fresh generation, so 05 and 08
cannot land apart.

## Assumptions

- Line citations re-verified 2026-11-30 at `db652d4d4`: the manifest holds 64 entries
  (`grep -c "^- adr:"`), the `ADR-009 INV-07` entry is at `registry/manifests/invariant_coverage.yaml:392-401`
  and the `ADR-009 INV-10` entry is at `:402-410`, each with `check_type`, `cited`, `gate`, `invariant`,
  `status`, `timing` fields only. Re-read them if another Plan lands first.
- The generator reads the matrix in-process: `_MANIFEST_SOURCES["invariant_coverage"]` names
  `docs/10_adr/adr_01_index.md` (`tools/generate_reference_table.py:525`) and
  `_invariant_coverage_entries()` (`:927-980`) reuses `check_adr_invariant_matrix`'s `_matrix_rows`,
  `_read_lines`, `_split_row`, so the manifest and the matrix cannot disagree by construction.
- Entry shape and order follow from the generator: `status` is the first matching token of
  `_MATRIX_STATUS_TOKENS` (`Confirmed`, `Partial`, `Manual`, `Not verified`) at `:919` and `:953-957`;
  `cited` is the sorted unique set of `tests/...py::node` citations (`:921` `_COV_CITED_RE`, `:967-968`);
  `cadence` and `expected_evidence` come from `_COV_CADENCE_RE` and `_COV_EXPECTED_RE` (`:922-923`), which
  require the text order `Cadence:` ... `Expected evidence:` ... `Owner:`; entries are sorted by
  `(adr, invariant)` at `:979-980`.
- Sorting consequence: the new ADR-009 entries interleave with the existing ones as
  `INV-05, INV-06, INV-07, INV-08, INV-10, INV-11`, so the existing INV-07 and INV-10 entries keep their
  field values byte-identical but shift position in the file (Plan AC-8 is about their content).
- `.github/workflows/ci.yml:35` runs `--check`, `:37` runs `--manifests`, and `:39` runs
  `git diff --exit-code registry/manifests/`; `.pre-commit-config.yaml:73-74` runs
  `tools.check_adr_invariant_matrix` and `tools.generate_reference_table --check`. A regenerated file that
  was not committed fails CI's drift step.
- `schemas/contract_manifest.json` fixes the allowed vocabulary (`gate`: `Blocking` / `Deployment
  Blocking` / `Non-Blocking`; `status`: `Confirmed` / `Partial` / `Manual` / `Not verified`), which is what
  procedure 05's chosen values must satisfy.

## Design decisions

- Regenerate, never hand-edit: the file's own convention is that it mirrors its source, and CI proves the
  mirror by regenerating and diffing. The edit action is therefore running the generator and committing
  its output.
- No new generator code: the four entries come from the matrix rows procedure 05 writes, so the generator
  needs no change (Plan Out-of-Scope).

## Alternatives considered

- Write the four entries by hand to keep the diff minimal: rejected, `--manifests` then `git diff
  --exit-code registry/manifests/` (`.github/workflows/ci.yml:37-39`) fails whenever the committed file
  differs from generated output, and hand-written entries also lose the `cadence` / `expected_evidence`
  extraction the matrix markers provide.
- Add a manifest-only field for the unverified scope: rejected, `schemas/contract_manifest.json`
  fixes the entry vocabulary and the matrix's `Unverified scope:` sentence is already the source of record.

## Implementation
### Target file
`registry/manifests/invariant_coverage.yaml`

### Procedure

1. Confirm procedures 04, 05, 06 and 07 are applied in the working tree; the generator reads the matrix, so
   its output reflects them.
2. Run `uv run python tools/generate_reference_table.py --manifests`.
3. Review the resulting diff of `registry/manifests/invariant_coverage.yaml` (Method block) and confirm it
   adds exactly four ADR-009 entries and leaves the INV-07 and INV-10 entry bodies unchanged.
4. Commit the generated file as generated; do not reformat it.

### Method

```text
# Run:
uv run python tools/generate_reference_table.py --manifests

# The added entries mirror procedure 05's cells (field order is the generator's own:
# invariant, adr, gate, check_type, timing, status, then cited, cadence, expected_evidence):
- adr: ADR-009
  cadence: CI, and the dictionary drill at any Tokenizer or normalization change
  check_type: Unit Test
  cited:
  - tests/rag/ingestion/test_chunk_splitter.py::TestNormalizationFailureIngest::test_normalization_failure_produces_no_chunks
  - tests/rag/ingestion/test_chunk_splitter.py::TestTokenizerIndependence::test_content_unchanged_across_normalization_settings
  gate: Non-Blocking
  invariant: INV-05
  status: Partial
- adr: ADR-009
  check_type: Integration Test
  cited:
  - tests/rag/test_fts_sync.py::TestDerivedTextNeverRestored::test_rebuild_leaves_content_unchanged
  expected_evidence: the recorded rebuild before/after content comparison
  gate: Non-Blocking
  invariant: INV-06
  status: Partial
  timing: CI
# (the INV-07 entry keeps its existing fields; INV-08 and INV-11 entries follow the same shape)
```

The rendered field order and `cadence` / `expected_evidence` placement come from the generator's dict
insertion order; treat the block above as the content expectation and the generated output as the layout
authority.

### Details

- `cadence` text must not contain a colon-free run that breaks `_COV_CADENCE_RE`
  (`Cadence:\s*(.+?)\s*Expected evidence:`): procedure 05's cells must put `Expected evidence:` after
  `Cadence:` and `Owner:` after `Expected evidence:`, otherwise the manifest silently loses those fields.
- `cited` lists full node ids and is deduplicated and sorted by the generator (`:967-968`), so the same
  node cited by both the INV-05 and INV-08 rows appears once per entry.
- The file has no header comment and no manual edits today; keep it that way.

## Compatibility considerations

- `registry/manifests/invariant_coverage.yaml` is also regenerated by Plans `adrr009` and `adrr012`.
  Judged compatible and sequencing-only: each Plan regenerates after its own matrix rows land.
- `tools/check_docs_content_policy.py` and the coverage checkers read the manifest; the four new entries
  are what make the four invariants visible to them.
- No `tools/TOOL_DESCRIPTIONS.md` change: this is generated data, and the generator's CLI is unchanged.

## Security considerations

`N/A: generated coverage data; it records gate status, not behavior.`

## Rollback considerations

`N/A: revert the commit`, which removes the four entries together with the matrix rows that generated
them; re-running `--manifests` after the revert reproduces the previous 64-entry file.

## Validation plan

1. `uv run python tools/generate_reference_table.py --manifests` then
   `uv run python tools/generate_reference_table.py --check` -> both exit 0 (AC-5).
2. `git diff --exit-code registry/manifests/` immediately after step 1 -> exit 0, which is CI's own drift
   check (`.github/workflows/ci.yml:37-39`).
3. `grep -c "^- adr:" registry/manifests/invariant_coverage.yaml` -> 68 (64 today plus four).
4. `uv run python tools/check_adr_invariant_matrix.py` -> exit 0, confirming the cited nodes the entries
   mirror resolve (AC-6).
5. `uv run pytest tests/tools/test_generate_reference_table.py -q` -> all pass.

## Completion criteria

- The regenerated manifest contains one entry each for `ADR-009` `INV-05`, `INV-06`, `INV-08` and
  `INV-11`, each with `gate: Non-Blocking`, `status: Partial`, the cited node ids, and the
  `cadence` / `expected_evidence` fields extracted from the matrix cells.
- The `ADR-009 INV-07` and `ADR-009 INV-10` entries' field values are unchanged from today's
  `:392-410` content (Plan AC-8).
- `--manifests` followed by `--check` and `git diff --exit-code registry/manifests/` all exit 0, proving the
  committed file is generated output, not a hand edit.

## Out of Scope

- The matrix rows (procedure 05), the ADR body rows (procedure 04), the docs ceiling (procedure 06), and
  the cited-node pin (procedure 07).
- `tools/generate_reference_table.py` and the other manifests under `registry/manifests/`: no generator or
  unrelated manifest change belongs to this Plan.
- `schemas/contract_manifest.json`: the vocabulary is already sufficient for `Partial` + `Non-Blocking`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm procedures 04-07 are applied in the working tree | Completed | 2026-11-30 | 2026-11-30 | All four confirmed before the generator run: ADR body rows and `### Manual Review` rewrite, four matrix rows plus the summary row, ceiling 50216, pin 114 |
| 2 | Run `generate_reference_table.py --manifests` | Completed | 2026-11-30 | 2026-11-30 | Row: REQ-007. Changed file: `registry/manifests/invariant_coverage.yaml` (the only manifest whose content changed; the other 11 were rewritten byte-identical). Diff: 42 insertions, 0 deletions |
| 3 | Review the diff and run the drift checks | Completed | 2026-11-30 | 2026-11-30 | The diff adds exactly four ADR-009 entries (`INV-05`, `INV-06`, `INV-08`, `INV-11`), each `gate: Non-Blocking`, `status: Partial`, with the cited node ids, `cadence` and `expected_evidence` extracted from procedure 05's cell markers; the `INV-07` and `INV-10` entry bodies are byte-identical and only shift position (`INV-05, INV-06, INV-07, INV-08, INV-10, INV-11`). `grep -c "^- adr:"` -> 68 (64 -> 68); `generate_reference_table.py --check` -> "No drift found"; re-running `--manifests` left the file md5-identical (generator idempotent); `check_adr_invariant_matrix.py` -> "No issues found"; `pytest tests/tools/test_generate_reference_table.py -q` -> passed. CI's own `git diff --exit-code registry/manifests/` (`.github/workflows/ci.yml:39`) holds only after the generated file is committed, which this batch does |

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
- **Requirement ID**: `REQ-007` (the docs-structure, cited-test, and manifest gates pass with the new rows present)
- **Source issue**: issues/20261125-103314_adrr008_adr009-verification-gaps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-213005_adrr008_adr009-verification-gaps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-075437
- **Related target files**: `registry/manifests/invariant_coverage.yaml`
