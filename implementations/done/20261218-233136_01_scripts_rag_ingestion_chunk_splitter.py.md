## Goal

Rewrite the module docstring of `scripts/rag/ingestion/chunk_splitter.py` to the current generation-scoped artifact layout — chunk file, manifest and active pointer in name-shape terms, no payload-key enumeration, `read_chunk_json` named as the key-contract enforcer — while keeping the grandfathered docstring baseline entry accurate and unchanged (REQ-001, REQ-002, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_splitter.py` — the module docstring only (lines 1-13).
- Companion test file (covered here, no own procedure): `tests/rag/ingestion/test_chunk_splitter.py` — a regression pin kept unmodified (Plan Related Tests).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims with current anchors: the docstring (`:1-13`) names `rag-src/chunk/{stem}-{idx:04d}.json` and enumerates seven keys `{url, title, lang, source_file, chunk_index, chunk_type, content}`; the CLI description (`:653`) already reads `rag-src/chunk/{stem}-{generation_id}-{idx:04d}.json`; `_build_chunk_payload` writes the 17-key payload (13 reader-required plus 4 envelope keys) (Plan Background).
- Baseline state verified live: `tools/check_docstrings_baseline.txt` line 194 holds `rag/ingestion/chunk_splitter.py missing separator`; `uv run python tools/check_docstrings.py` today prints "OK - no new violations (239 grandfathered in the baseline)". UNK-02 recommendation taken: the rewritten docstring contains no em dash, the violation stays grandfathered, and the baseline file is not touched (`--update-baseline` not used) (REQ-002).
- The Plan's Step 2 correction stands (baseline entry now at line 194, drift from the Issue's 205-208). `check_evidence_freshness.py` flags `rag_01_system_overview.md`, `rag_02_01_ingestion_pipeline-overview.md`, `pipeline_utils.py` and `check_docstrings_baseline.txt` as changed since the evidence revision; all four claims were re-verified live above (the registered-artifact line `rag_02_01:36` remains out of scope). No Plan correction needed.
- UNK-01 recommendation taken: keep the "Pipeline position: crawler → chunk_splitter → ingester" line (arrow is not an em dash; sibling docs keep pipeline-position statements).
- Landing order: the Plan's Scope Dependencies place this Plan after chunkrev010 (whose helper consolidation the docstring's naming wording must describe consistently with `docs/21_rag/rag_02_07`, edited by the chunkrev010 procedure) and after chunkrev012 (whose seq 02 procedure rewrites neighbouring sentences of the rag_02_03 page). Cross-plan overlap on this file (11 Frozen Plans); the chunkrev011 procedure edits this module's imports and `__init__`, not its docstring (Plan Background). `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 14. Sequencing dependency, not a conflict.

## Design decisions

- Name-shape terms, not key lists (Plan recommendation): the docstring states the artifact shapes and points to `read_chunk_json` for the key contract, so a payload change never makes the module docstring stale again (REQ-001); the old seven-key enumeration is deleted with the rewrite.

## Alternatives considered

N/A: adding an em dash to clear the grandfathered violation is recorded in the Plan (UNK-02) and rejected; removing the Pipeline position line is UNK-01 and rejected.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. Rewrite the module docstring (lines 1-13): keep the header line and the "JSON payloads, not plain text" NOTE; state the outputs in name-shape terms — generation-scoped chunk files named by source stem, 16-hex generation id and zero-padded index; the manifest of the generation; the active pointer switched last — agreeing with the CLI description at `:653` (REQ-001).
2. Delete the seven-key enumeration and replace it with a pointer to the key contract: the written payload's key set is enforced by `read_chunk_json` in `rag.ingestion.pipeline_utils` (REQ-001).
3. Keep the "Pipeline position: crawler → chunk_splitter → ingester" line unchanged (UNK-01 recommendation) (REQ-005: no code line other than the docstring changes).
4. Write no em dash anywhere in the new text; run `uv run python tools/check_docstrings.py` and confirm "no new violations" with the grandfathered count unchanged and `tools/check_docstrings_baseline.txt` untouched (REQ-002).

### Method

Docstring-only edit; module behavior, imports and the CLI description unchanged (REQ-005).

### Details

The name shapes must agree with `pipeline_utils`'s generation helpers (`chunk_file_name`, `manifest_path`, `pointer_path`) as consolidated by the chunkrev010 procedure — the docstring describes shapes, not function names beyond `read_chunk_json` (REQ-001); module size impact is small (docstring length roughly neutral).

## Compatibility considerations

`tests/rag/ingestion/test_chunk_splitter.py` passes unmodified (no test reads the module docstring); the docstring checker's grandfathered entry stays accurate (REQ-002); `check_docstrings.py` grandfathered count unchanged as recorded evidence (Plan Tests).

## Security considerations

N/A: documentation text inside a module docstring; no behavior change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docstrings.py` — "no new violations", grandfathered count unchanged (evidence recorded before and after); `uv run pytest tests/rag/ingestion -q` — green unchanged (Plan phase 1).
- `uv run rg` shows no `{stem}-{idx:04d}` outside the registered-artifact line owned by another batch (REQ-006, shared with seq 02/03); `uv run ruff check`, `uv run mypy scripts`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` — green (Plan phase 3).

## Completion criteria

- AC-1: the docstring names the generation-scoped chunk/manifest/pointer shapes, agrees with the CLI description, lists no payload keys, and names `read_chunk_json` as the key-contract enforcer.
- AC-3: the baseline file is unchanged and `check_docstrings.py` reports no new violations with the same grandfathered count.

## Out of Scope

Any code behavior, `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` (registered-artifact naming, ingester batch), `ChunkJsonRaw` and `ChunkMetadata` vocabulary (chunkrev012, chunkrev007), a docstring-claims gate, and `tools/check_docstrings_baseline.txt` (UNK-02: unchanged).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120150 | 20261219-120150 | Docstring-only edit. Header line and the JSON payload NOTE kept; the seven-key enumeration deleted and replaced by the pointer to the key contract enforced by read_chunk_json in rag.ingestion.pipeline_utils; outputs stated in name-shape terms, generation-scoped chunk files by source stem, 16-hex generation id and zero-padded index, the manifest of the generation, the active pointer switched last, agreeing with the CLI description and with the pipeline_utils helpers consolidated by chunkrev010; the Pipeline position line unchanged; no em dash written anywhere in the new text, so the grandfathered violation stays. Baseline line 194 unchanged, grandfathered count 239 before and after, baseline file untouched, --update-baseline not used. |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_chunk_splitter.py` kept unmodified) | Completed | 20261219-120150 | 20261219-120150 | Zero test-file changes, 105 passed after the edit. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120150 | 20261219-120150 | check_docstrings reports no new violations with the count unchanged; ruff format and check, mypy on the file, check_module_size green, the docstring grew the module by about 40 B, no gate violation. Fast gates green for the changed files; the full suite run is recorded at batch close. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs pages handled by seq 02/03 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-001` (generation-scoped docstring), `REQ-002` (no em dash, baseline unchanged), `REQ-005` (docstring-only change); supports `REQ-006` via the rg evidence
- **Source issue**: issues/20261215-004514_chunkrev014_stale-module-docstring.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190433_chunkrev014_stale-module-docstring.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-233136
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`

## Companion test files
- `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: no edits — the regression pin proving the docstring-only edit changed no behavior (Plan Related Tests); run green after the edit.
  - Validation: `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` green with zero test-file changes.
