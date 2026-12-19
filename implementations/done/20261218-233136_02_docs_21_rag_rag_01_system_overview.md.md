## Goal

Update the `chunk_splitter.py` row of the stage table in `docs/21_rag/rag_01_system_overview.md` so its output column shows the generation-scoped chunk pattern instead of the pre-generation `{stem}-{idx:04d}.json` shape (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `docs/21_rag/rag_01_system_overview.md` only (the stage table row at line 84).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claim on the current file after its post-freeze change: line 84 reads `| chunk_splitter.py | Chunking | rag-src/*.json | rag-src/chunk/{stem}-{idx:04d}.json (JSON) |` — the old shape (Plan row: "the row shows {stem}-{idx:04d}.json").
- `check_evidence_freshness.py` flagged this page as changed since the evidence revision; the claim was re-verified on the current text (above). No Plan correction needed.
- `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md:36` keeps `{stem}-{idx:04d}.json` for the registered/ staging area — a different, generation-less artifact owned by the ingester batch; the Plan's REQ-006 rg evidence explicitly allows it (Plan Out-of-Scope).
- Cross-plan overlap: this page is the overview of the whole rag system; no other memo2-plan targets it. The docstring rewrite (seq 01) and the rag_02_03 sentinel fix (seq 03) use the same name shapes — one rule, three texts. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 14.

## Design decisions

- Table-cell shape update only (Plan row: "Stage table output column"): the generation-scoped pattern is written as a name shape, matching the CLI description and the seq 01 docstring wording; no manifest/pointer columns are added (REQ-003).

## Alternatives considered

N/A: the Plan fixed the single-cell change; expanding the stage table is out of scope.

## Implementation
### Target file
`docs/21_rag/rag_01_system_overview.md`

### Procedure
1. In the stage table row for `chunk_splitter.py` (line 84), replace the output cell's `rag-src/chunk/{stem}-{idx:04d}.json` with the generation-scoped shape: chunk files named by source stem, 16-hex generation id and zero-padded index (written as the pattern `rag-src/chunk/{stem}-{generation_id}-{idx:04d}.json`), keeping the "(JSON)" suffix (REQ-003).

### Method

One table-cell edit; the rest of the table and page stay intact.

### Details

The pattern must match the CLI description at `chunk_splitter.py:653` and the seq 01 docstring shapes (REQ-001/REQ-003 agreement); the manifest and pointer are already described on the rag_02_03 page and are not added here.

## Compatibility considerations

No other page changes; the rag_02_01 registered-artifact line stays as is (Plan Out-of-Scope).

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run rg -n "{stem}-{idx:04d}" scripts/rag docs` shows only the rag_02_01 registered-artifact line (REQ-006).
- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_content_policy.py --strict` — clean (`rules/tool-gates.md` docs row).

## Completion criteria

AC-2: the stage table names the generation-scoped output pattern, the old pattern survives only in the out-of-scope registered-artifact line, and the docs gates pass.

## Out of Scope

`docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` (ingester batch), manifest/pointer table columns, the module docstring (seq 01), and the sentinel sentence (seq 03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120150 | 20261219-120150 | One table cell replaced with the generation-scoped pattern, the (JSON) suffix kept, no manifest or pointer columns added, the rest of the table and page intact. Pattern matches the CLI description and the seq 01 docstring shapes, one rule three texts. Citation verified on the current file, the row is still line 84. |
| 2 | N/A: doc-only row, no tests added | N/A | — | — |  |
| 3 | Run the docs checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261219-120152 | 20261219-120152 | check_docs_quality, check_docs_consistency --domain rag, and check_docs_content_policy --strict clean. REQ-006 green, rg shows the old pattern only in the out-of-scope registered-artifact line at rag_02_01:36. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-120152 | 20261219-120152 | This document is the documentation update |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-003` (Documentation Impact: generation-scoped stage table output), supports `REQ-006` (rg evidence)
- **Source issue**: issues/20261215-004514_chunkrev014_stale-module-docstring.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190433_chunkrev014_stale-module-docstring.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-233136
- **Related target files**: `docs/21_rag/rag_01_system_overview.md`
