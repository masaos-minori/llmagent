## Goal

Record test evidence for ADR-009 INV-05, INV-06, INV-08 and INV-11 in
`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`'s `### Automated Tests` table, and stop the
`### Manual Review` section from claiming those invariants have no dedicated test (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 2, in the same commit as procedures 05-08. This document's four body rows are the evidence
the four matrix rows (procedure 05) cite: `check_index_only_evidence` in `tools/_adr_matrix_core.py`
reports an ERROR for an index row that cites test files when the body records no test evidence for
that invariant, so 04 and 05 cannot land apart.

## Assumptions

- Section positions re-verified 2026-11-30 at `db652d4d4`: `## Verification` at `:215`,
  `### Automated Tests` at `:217` with its six data rows ending at `:226`, `### Startup Validation` at
  `:228`, `### Manual Review` at `:246`, and the gap bullet
  `- INV-05, INV-06, INV-08, INV-11 have no dedicated automated test` at `:250`. The file is 19676 B
  against `MAX_SIZE = 32768` (`tools/check_docs_structure.py:41`), so no ceiling work is needed here.
- The invariant statements at `:158-167` (under the `## Invariants` heading at `:156`) and the
  `INV-09 is not used` notation at `:169` stay
  byte-identical: `invariants()` in `tools/check_adr_preservation.py` compares every
  `- INV-NN: <text>` line and reports `text changed` as an ERROR.
- The body rows cite test files only, never `path.py::node`: `_TEST_REF_RE`
  (`tools/check_adr_preservation.py:61`) requires a `::` before it reports a citation, and an added
  node citation is an ERROR. `_CITED_TEST_FILE_RE` (`tools/_adr_matrix_core.py:49`) accepts the
  file-only form as body evidence. The Plan's Assumptions record the in-process verification of both
  checkers, including the negative control that produced `test citation added`.
- The four test nodes exist only after procedures 01-03 land; this document must not be committed
  before them.

## Design decisions

- Copy the existing table shape exactly: five columns (`Test`, `Verifies`, `Type`, `Blocking`,
  `Implementation`), with `Blocking` written as `No` for the four new rows. `_body_automated_tests_rows`
  (`tools/_adr_matrix_core.py:123-135`) reads only the `Verifies` and `Implementation` columns, so the
  invariant id must appear in `Verifies`.
- Rewrite the `:250` bullet into two bullets that name the automated coverage and the remaining manual
  scope, so the ADR body and the matrix rows state the same `Unverified scope:` (Plan AC-6).

## Alternatives considered

- Cite the full node ids in the body table, as the existing six rows do: rejected for these four rows,
  because `check_adr_preservation.compare()` would report four `test citation added` ERRORs, and the
  Plan's Design fixes nodes in the index and files in the body. The existing rows keep their citations
  unchanged.
- Leave the `:250` bullet as-is: rejected, it becomes false once the tests exist (Plan AC-6).

## Implementation
### Target file
`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`

### Procedure

1. Append four rows to the `### Automated Tests` table after the `INV-10` row at `:226`, in the shape
   of the Method block.
2. Replace the single bullet at `:250` with the two bullets in the Method block.
3. Change nothing else: the `## Invariants` lines, `INV-09 is not used`, `## Known Deviations`,
   `## Approval`, `## Related ADRs`, `## Implementation References`, the H2 sequence, and the front
   matter stay byte-identical.

### Method

```text
# Append after the row at :226 (Test | Verifies | Type | Blocking | Implementation):
| A normalization failure produces no chunk and leaves existing chunks unchanged | INV-05 | Unit | No | `tests/rag/ingestion/test_chunk_splitter.py` |
| The original text is never restored from normalized text by a rebuild | INV-06 | Integration | No | `tests/rag/test_fts_sync.py` |
| Tokenizer and normalization-setting changes do not change the original text | INV-08 | Unit | No | `tests/rag/ingestion/test_chunk_splitter.py` |
| An empty normalized value is stored as NULL with its original content | INV-11 | Unit | No | `tests/rag/ingestion/test_ingester.py` |

# Replace the bullet at :250 with:
- INV-05, INV-06, INV-08 and INV-11 are covered by the automated rows above for the ingestion,
  rebuild, and storage paths
- Manual review still covers a real Sudachi dictionary failure, a SplitMode or dictionary change, and
  the `scripts/db/store_impl.py` insert path that no production call site reaches
```

### Details

- The four `Implementation` cells are file paths in backticks with no `::`, which is the form
  `check_body_index_agreement` and `check_index_only_evidence` accept as body evidence for the
  matching index rows.
- `Type` values are the body table's own vocabulary (`Unit`, `Integration`, `Regression` as already used
  in the data rows at `:221-226`); the matrix `Type` column has its own vocabulary (`Unit Test`,
  `Integration Test`) and is procedure 05's concern.
- The file grows by the four rows and one extra bullet, which stays far below the 32768 B default
  ceiling (`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` is 19676 B today).

## Compatibility considerations

- `rules/tool-gates.md:53` selects `tools/check_adr_preservation.py` for a shortened or reworded
  `docs/10_adr/*.md` edit. AC-9 runs it and records the clean result: no invariant text change, no
  `Related ADRs` or `Implementation References` item change, no added `path.py::node` citation, and
  `Verification` is neither an ERROR nor a WARNING section.
- The four ids must also appear in the matrix rows (procedure 05) and in the regenerated manifest
  (procedure 08); an ADR body row without its matrix row leaves the invariant gate-invisible.
- The same file is targeted by Plans `adrr009` and `adrr012`. Judged compatible: those rows touch
  `### Decision`, `## Failure Policy`, and the ADR-008 document respectively, not these table rows.

## Security considerations

`N/A: documentation evidence rows; the behavior they record is proved by the cited tests.`

## Rollback considerations

`N/A: revert the commit`, which restores the four rows and the `:250` bullet together with the matrix
rows, ceiling, pin, and manifest entries.

## Validation plan

1. `uv run python tools/check_adr_structure.py` -> exit 0.
2. `uv run python tools/check_adr_reference.py` -> exit 0, no ADR-009 finding.
3. `uv run python tools/check_adr_invariant_matrix.py` -> exit 0 once procedures 01-03 and 05 have
   landed; before that run it is expected to report the missing cited nodes (AC-5).
4. `uv run python tools/check_adr_preservation.py` -> no ERROR and no WARNING for this file (AC-9).
5. `uv run python tools/check_docs_structure.py "docs/**/*.md"` -> exit 0 (the invocation
   `.github/workflows/governance-docs-consistency.yml:89` uses). `docs/10_adr/adr_01_index.md` only
   passes this gate together with procedure 06's ceiling.
6. `uv run python tools/check_docs_content_policy.py` -> exit 0.

## Completion criteria

- The `### Automated Tests` table carries one row each for INV-05, INV-06, INV-08 and INV-11, each with
  `Blocking` recorded as `No` and a file-only citation of the module that holds the test.
- The `### Manual Review` section no longer claims those four invariants have no dedicated test, and
  names the scope that remains manual.
- `check_adr_preservation.py` reports no ERROR and no WARNING for this file.

## Out of Scope

- The matrix rows and the Pipeline Mapping Summary entry (procedure 05), the docs ceiling (procedure
  06), the cited-node pin (procedure 07), and the manifest (procedure 08).
- `## Invariants`, `## Known Deviations`, `## Approval`, `## Related ADRs`, and
  `## Implementation References` (Plan Out-of-Scope and `tools/check_adr_preservation.py` ERROR cases).
- The `INV-09 is not used` notation at `:169`, which belongs to issue 20261125-103317.
- Any status claim of `Confirmed` for the four invariants (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Append the four evidence rows and rewrite the Manual Review bullet | Completed | 2026-11-30 | 2026-11-30 | Row: REQ-005. Changed file: `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` (only). The four rows follow the existing five-column shape; the existing `INV-10` row records `Blocking` as `Yes` (the Method block's `No` applies to the four new rows only). File 19676 -> 20486 B, below the 32768 B default ceiling |
| 2 | Run the ADR checkers named in the Validation plan with procedures 01-03 and 05 applied | Completed | 2026-11-30 | 2026-11-30 | `check_adr_structure.py` exit 0; `check_adr_reference.py` exit 0; `check_adr_invariant_matrix.py` "No issues found"; `check_adr_preservation.py docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` "No issues found" (no invariant, reference, or citation change); `check_docs_structure.py "docs/**/*.md"` exit 0; `check_docs_content_policy.py` exit 0 with one pre-existing WARNING in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85` (unrelated). Recorded, not suppressed: the unscoped `check_adr_preservation.py` run reports 4 `test citation added` ERRORs and one cross-line backtick-span WARNING, all for `adr_01_index.md`'s four new matrix citations; that tool is not a pre-commit hook or CI step (`tools/_validation_gate_defs.py:578-589`, `rules/tool-gates.md:54`) and an intentional citation addition is the established precedent (`implementations/done/20261129-193507_01_docs_10_adr_adr_01_index.md.md`, `plans/done/20261129-175111_adrr013_adr002-inv04-gate-promotion.md:187`) |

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
- **Requirement ID**: `REQ-005` (the ADR body records test evidence for the four invariants and its Manual Review bullet stops claiming no test)
- **Source issue**: issues/20261125-103314_adrr008_adr009-verification-gaps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-213005_adrr008_adr009-verification-gaps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-075437
- **Related target files**: `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`
