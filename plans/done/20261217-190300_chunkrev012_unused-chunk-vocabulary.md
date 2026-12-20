## Goal
- Delete the unused `ChunkJsonRaw` TypedDict and the uncalled `is_already_processed` helper from `pipeline_utils.py`, and make the three documentation sentences name the mechanism that really enforces the chunk payload shape (the writer and reader pair, the drift gate and the field contract table), without changing the reader's validation.

## Priority
Medium

## Scope
- **In-Scope** (deletion, recommendation taken in UNK-01 and UNK-02, the Issue's own recommendation): `scripts/rag/ingestion/pipeline_utils.py` (the two definitions and any import that becomes unused); `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (two sentences); `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` (the module summary).
- **Out-of-Scope**: promoting `ChunkJsonRaw` to the payload type (a new contract; the writer and reader plus `tools/check_contract_drift.py` stay the contract); `CrawlJsonPayload`; `read_chunk_json` and its key set; `ChunkMetadata` attribution and the digest keys (chunkrev007); envelope literals (chunkrev002); a gate that flags documentation naming unused symbols (UNK-03); merging small modules.
- **Dependencies**: after the chunkrev007 and chunkrev010 Plans, which edit other definitions of `pipeline_utils.py` and other sentences of the same documentation paragraph.
  - **Depends on**: plans/20261217-185816_chunkrev007_chunk-metadata-key-duplication.md | phase 3 | that phase edits the same documentation paragraph (the payload shape owners) after moving `ChunkMetadata`
  - **Depends on**: plans/20261217-190114_chunkrev010_generation-vocabulary-literals.md | phase 2 | that phase edits the helper section of `pipeline_utils.py` next to these definitions

## Background
The chunk splitter documentation presents `ChunkJsonRaw` as the exact output JSON shape, and the shared-module page credits `pipeline_utils.py` with "checking processed sentinels". `ChunkJsonRaw` and `is_already_processed` have no caller.

Verified at the evidence revision (HEAD `eefad5978`):
- `rg -n "ChunkJsonRaw|is_already_processed" scripts tests tools deploy` finds only the two definitions in `pipeline_utils.py`; the documentation hits are `rag_02_03` (line 33 and line 93) and `rag_02_08` (the module summary).
- `ChunkJsonRaw` marks every key except `url`, `content` and `fetched_at` as `NotRequired`; `read_chunk_json` requires the full key set and rejects unknown keys; the writer `_build_chunk_payload` is annotated `dict[str, object]`. The type constrains neither side.
- `is_already_processed(sentinel_path, force)` expresses a sentinel-file skip that the generation pointer replaced; the only remaining "sentinel" in `scripts/rag` is the `-0000` publish sentinel, a different mechanism.
- `CrawlJsonPayload` is used by `crawl_persister.py` and stays.
- The field contract is in section 3.4a of the splitter page, so the replacement sentence can point at it.
- `tools/check_contract_drift.py` reports no drift for the writer and reader pair, and `tools/check_docs_content_policy.py` checks field tables, not prose naming a type.

Step 2 corrections to the Issue's wording: the three documentation sites are two sentences in `rag_02_03` (lines 33 and 93) and one in `rag_02_08` (line 42), as the Issue lists; the `rag_02_03` line 33 sentence also lists `ChunkMetadata`, which the chunkrev007 Plan relocates into `pipeline_utils.py` (making that part true), so this Plan removes only the `ChunkJsonRaw` name from it. No test references either name, so the deletion needs no test edit.

## Problem
- Documentation presents a TypedDict as the authoritative payload shape that neither writer nor reader uses and that contradicts the enforced optionality.
- A public helper with no caller documents a retired mechanism as a current responsibility.

## Reason for Change
- The payload shape is the strictest contract of the ingestion pipeline; the docs must point at what enforces it.
- Settling which type is the contract before the chunk batch changes the vocabulary further prevents a third definition.

## Implementation Intent
Delete both definitions, remove unused imports, and correct the three sentences by removing the stale claim and pointing at the writer, the reader and the field contract table. No behavior changes; the existing payload contract and strict-reader tests are the proof.

## Requirements
- `REQ-001`: `ChunkJsonRaw` and `is_already_processed` are deleted from `scripts/rag/ingestion/pipeline_utils.py`, with any import that becomes unused (`NotRequired`, if nothing else uses it).
- `REQ-002`: `read_chunk_json`, its key set, unknown-key rejection, `ENVELOPE_KEYS`, `CrawlJsonPayload` and the writer are unchanged.
- `REQ-003`: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` no longer names `ChunkJsonRaw`: the sentence at the payload overview lists the remaining shape owners accurately, and the output-shape sentence points at the writer, the reader and the canonical field contract table in section 3.4a; no key list is restated.
- `REQ-004`: `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` removes the processed-sentinel responsibility and the `ChunkJsonRaw` clause from the `pipeline_utils.py` summary and names the helpers the module really provides at the same level of detail.
- `REQ-005`: `rg -n "ChunkJsonRaw|is_already_processed" scripts tests docs tools deploy` returns nothing.
- `REQ-006`: Verification evidence recorded: `TestChunkPayloadKeyContract`, `test_pipeline_utils_strict.py`, `uv run python tools/check_contract_drift.py` and `uv run python tools/check_docs_content_policy.py` pass unmodified.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Delete `ChunkJsonRaw` and `is_already_processed`; drop unused imports | REQ-001, REQ-002; AC-1, AC-2 | Verified: both definitions have no caller in `scripts`, `tests`, `tools`, `deploy`; the reader and `CrawlJsonPayload` are independent of them; 18826 B (checked in Step 3) | `tests/rag/ingestion/test_pipeline_utils_strict.py`, `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Two sentences name the real shape owners | REQ-003; AC-3 | Verified: lines 33 and 93 name `ChunkJsonRaw`; section 3.4a is the field contract (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` | Modify | Module summary of `pipeline_utils.py` | REQ-004; AC-3 | Verified: the summary credits processed-sentinel checking and `ChunkJsonRaw` (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | `_build_chunk_payload` is the writer half of the contract; read-only | REQ-002 |
| `tools/_contract_manifests.py` | Pins the writer and reader pair; must keep resolving both symbols | REQ-002 |
| `tests/rag/ingestion/test_chunk_splitter.py` | `TestChunkPayloadKeyContract` proves the enforced shape does not depend on `ChunkJsonRaw` | REQ-006 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-005): `rg -n "ChunkJsonRaw|is_already_processed" scripts tests docs tools deploy` returns nothing.
- `AC-2` (REQ-002, REQ-006): `TestChunkPayloadKeyContract`, `test_pipeline_utils_strict.py` and `uv run python tools/check_contract_drift.py` pass unmodified.
- `AC-3` (REQ-003, REQ-004): the three sentences name the writer and reader pair, the field contract table and the helpers that exist; `uv run python tools/check_docs_content_policy.py` and `uv run python tools/run_validation_gates.py` pass.
- `AC-4` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py` clean.

## Tests
- No new test: a deletion of names with no caller. The proof is the unchanged pass of `TestChunkPayloadKeyContract` and `test_pipeline_utils_strict.py` and the `rg` result.
- Gates recorded as evidence: `check_contract_drift.py`, `check_docs_content_policy.py`.
- Coverage: no executable line is added.

## Documentation Impact
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`: the payload overview sentence lists the shape owners without `ChunkJsonRaw`; the output-shape sentence names the writer and reader pair and the field contract table of section 3.4a. The stale claim is deleted, not restated.
- `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`: the `pipeline_utils.py` summary drops the sentinel clause and the `ChunkJsonRaw` clause.

## Assumptions
- No operational script outside the repository calls `is_already_processed` (UNK-02); deleting a public name of a shared module is covered by the Issue's own recommendation.
- Step 8b overlap judgments: the chunkrev007 and chunkrev010 Plans edit other definitions of `pipeline_utils.py` and the first also a sentence of the same `rag_02_03` paragraph (sequenced by the structured dependencies); the ingestrev Plans of the earlier batch that touch `pipeline_utils.py` import helpers only; the chunkrev001, 004, 008 Plans edit other paragraphs of `rag_02_03`: compatible.
- `scripts/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Was `ChunkJsonRaw` meant to become the shared payload type? | No rationale record found | Recommendation recorded and taken: delete it; the contract stays in the writer, the reader and the drift gate | False |
| UNK-02 | Is `is_already_processed` used by an operational script outside the repository? | No caller in `scripts`, `tools` or `deploy` | Recommendation recorded and taken: delete; the owner can restore it from history if a caller appears | False |
| UNK-03 | Should a gate fail when documentation names an unused symbol? | Not decided | Left open; reported as an incidental finding (separate issue candidate) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Low: two unused definitions deleted | 3 | High (92% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Low: two sentences | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` | Modify | Low: module summary | 0 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (three rows); the four analyses ran: deletions with no import consumers; no data change; the drift manifest pins other symbols; no operational dependency except UNK-02.
- Predictable fallout checks: `ruff` F401 for `NotRequired` after the deletion; `pipeline_utils.py` shrinks by about 1.2 KB; `vulture` improves.
- Release units: none.

## Implementation steps
1. **Phase 1: Deletion**
   - [ ] Delete `ChunkJsonRaw` and `is_already_processed` and any unused import in `scripts/rag/ingestion/pipeline_utils.py`; run `uv run pytest tests/rag/ingestion -q`, `uv run python tools/check_contract_drift.py` (REQ-001, REQ-002, REQ-005, REQ-006).
2. **Phase 2: Documentation**
   - [ ] Edit `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` and `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`; run `uv run python tools/check_docs_content_policy.py` and the docs gates (REQ-003, REQ-004).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py`, and the `rg` of AC-1.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Reader and writer contract | Regression | `uv run pytest tests/rag/ingestion -q`; `uv run python tools/check_contract_drift.py` | Green; no drift |
| Dead names | Readback | `rg -n "ChunkJsonRaw|is_already_processed" scripts tests docs tools deploy` | No hit |
| Whole change | Type, lint, docs, size | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_docs_content_policy.py`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: an external caller of `is_already_processed` → **Mitigation**: none in the repository; restoring from history is trivial; UNK-02.
- **Risk**: the documentation edits collide with the chunkrev007 sentence → **Mitigation**: structured dependency on that Plan's documentation phase.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Deletion | Completed | 20261219-120155 | 20261219-120155 | ChunkJsonRaw and is_already_processed deleted, NotRequired dropped from the import; no caller remained. |
| 2 | Documentation | Completed | 20261219-120155 | 20261219-120155 | Docs edited per procedure rows 2 and 3. |
| 3 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-232339_01_scripts_rag_ingestion_pipeline_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-232339_02_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-232339_03_docs_21_rag_rag_02_08_ingestion_pipeline-shared.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004512_chunkrev012_unused-chunk-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-190300
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (remove ChunkJsonRaw and is_already_processed) | `scripts/rag/ingestion/pipeline_utils.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_pipeline_utils_strict.py`, `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Constraints (read_chunk_json accepted key set unchanged) | `scripts/rag/ingestion/pipeline_utils.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_pipeline_utils_strict.py`, `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Required Changes (correct the documentation sentences) | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 2 | AC-3 | N/A | Explicit in issue |
| REQ-004 | Documentation Impact (remove the processed-sentinel responsibility) | `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` | 2 | AC-3 | N/A | Explicit in issue |
| REQ-005 | Acceptance Criteria (rg returns nothing) | N/A: verification only, no file row | 1 | AC-1 | `rg` readback of AC-1 | Explicit in issue |
| REQ-006 | Testing Expectations (contract tests pass unchanged) | N/A: verification only, no file row | 1 | AC-2 | `tests/rag/ingestion/test_pipeline_utils_strict.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `tools/check_contract_drift.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-232339 -->
