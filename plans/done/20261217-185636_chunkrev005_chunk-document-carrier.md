## Goal
- Make the crawl-to-chunk seam honest in place: `_crawl_to_chunk_document` names its five placeholder fields as not to be read, gives `source_file` a placeholder that matches the documented convention so the real `source_file` has exactly one derivation, and drops its now unused path parameter; tests pin that no splitter output depends on a placeholder.

## Priority
Low

## Scope
- **In-Scope** (Option 1 of the Issue, recommendation taken in UNK-01, its own recommendation): `scripts/rag/ingestion/chunk_splitter.py` (`_crawl_to_chunk_document` body, signature and docstring; its single call in `_read_source_data`); tests in `tests/rag/ingestion/test_chunk_splitter.py`; one sentence in `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`.
- **Out-of-Scope**: Option 2 (a dedicated pre-chunk DTO in `scripts/rag/models_data.py`, which every RAG stage imports and needs the owner's approval, UNK-01); `ChunkDocument`'s fields and defaults and the reader side (`read_chunk_json`); the envelope literals (chunkrev002); the `isinstance` guards (chunkrev006); metadata key duplication (chunkrev007); crawl-side DTO use.
- **Dependencies**: none on other Plans; the chunkrev006 and chunkrev007 Plans edit nearby statements and start from this one.

## Background
`_crawl_to_chunk_document` converts a validated `CrawlDocument` into a `ChunkDocument` at the single `_read_source_data` seam. Five fields have no crawl-stage meaning and are filled with placeholders: `chunking_strategy="text"`, `chunk_index=0`, `source_file=src_path.name`, `chunk_type=""`, `normalized_content=None`; `generation_id` keeps its default `""`.

Verified at the evidence revision (HEAD `eefad5978`):
- No code in `chunk_splitter.py` or the two mixins reads any of the six fields from the carrier (`rg` for `data.chunking_strategy`, `data.chunk_index`, `data.source_file`, `data.chunk_type`, `data.normalized_content`, `data.generation_id` finds no read in the chunk modules; the only hits are in `chunk_grouping.py`, which reads artifacts returned by `read_chunk_json`, not the carrier). The splitter's payload takes the strategy from its own computation and `source_file` from `_extract_chunk_metadata` (`src_path.name`).
- `source_file` is therefore derived twice from `src_path` (carrier and metadata); only the metadata value reaches disk.
- `docs/21_rag/rag_04_dto-models-types.md` states that crawl artifacts always set `chunking_strategy`, `source_file`, `chunk_type` to `"text"`, `""`, `""`, but the code puts `src_path.name` into `source_file`: the documentation and the code disagree, and no reader depends on either value.
- `_crawl_to_chunk_document` has one caller (`_read_source_data`) and no test calls it; tests build `ChunkDocument` through the `_make_chunk_doc` helper with placeholders of their own.
- `ChunkDocument` is also the reader's type (`read_chunk_json`, `validate_generation`); the reader requires a valid `generation_id`, which is why a carrier cannot be mistaken for a persisted chunk today.

Step 2 corrections to the Issue's wording: the Issue proposes dropping the redundant derivation; since `source_file` is a required field of `ChunkDocument`, the derivation is replaced by the documented placeholder `""` rather than removed, which also makes the documentation true. The six-field claim holds (five placeholders plus `generation_id`).

## Problem
- A DTO whose required fields are filled with dummies invites a future read; `data.source_file` looks equivalent to the metadata value and would work.
- The documentation and the code disagree on the `source_file` placeholder.
- Nothing tests that splitter output is independent of the placeholders.

## Reason for Change
- The splitter is the module whose wrong field read would be written to disk and hashed into the generation id.
- Option 1 makes the seam explicit at near zero risk and leaves the shared DTO module alone.

## Implementation Intent
Test first (a placeholder-independence test passes against the current code), then change the carrier function: placeholder `source_file=""`, parameter dropped, docstring naming the placeholders. The written payload is built from `_extract_chunk_metadata`, so its bytes do not change. No edit to `models_data.py`.

## Requirements
- `REQ-001`: `_crawl_to_chunk_document` takes only the `CrawlDocument`, fills `source_file` with `""` (the documented crawl-stage placeholder), and its docstring names the six carrier fields that are placeholders and must not be read; `_read_source_data` is updated.
- `REQ-002`: `_extract_chunk_metadata` stays the only place `source_file` is derived inside the splitter; the written payload's `source_file` equals the source file name and its `chunking_strategy` equals the strategy computed in `process_file`.
- `REQ-003`: Tests: (a) the carrier built from a crawl document has the documented placeholder values; (b) two carriers that differ only in placeholder fields produce identical `_build_chunk_list` output for a text and a Markdown source; (c) the written payload's `source_file` and `chunking_strategy` equal the expected values for a text and a `.md` source.
- `REQ-004`: Written chunk bytes are unchanged: `TestChunkPayloadKeyContract`, the snapshot tests and `test_generation_lifecycle.py` pass unmodified; `scripts/rag/models_data.py` and the reader side are untouched.
- `REQ-005`: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` states, at the seam, that the carrier's chunk-only fields are placeholders the splitter does not read (roles and boundary, no field table); `docs/21_rag/rag_04_dto-models-types.md` is read back and left unchanged because the code now matches it.
- `REQ-006`: Mutation check recorded as evidence: making the splitter read the carrier's `source_file` instead of the metadata value fails (c) or (b).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Carrier function placeholder, signature and docstring; one call site | REQ-001, REQ-002, REQ-004; AC-1, AC-2 | Verified: five placeholders plus default `generation_id`; no read of them in the chunk modules; one caller; 29708 B (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Add the carrier and placeholder-independence tests | REQ-003, REQ-006; AC-3 | Verified: `_make_chunk_doc` builds carriers with placeholders; no test calls `_crawl_to_chunk_document` (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | One sentence at the seam description | REQ-005; AC-4 | Verified: describes the seam and the single `_read_source_data` conversion without mentioning placeholders (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/models_data.py` | `ChunkDocument` and `CrawlDocument` definitions; read-only | REQ-001, REQ-004 |
| `docs/21_rag/rag_04_dto-models-types.md` | States the placeholder convention; read back, no edit | REQ-005 |
| `scripts/rag/ingestion/chunk_grouping.py` | Reads `ChunkDocument` from `read_chunk_json`, not from the carrier | REQ-001 |
| `tools/check_contract_drift.py` | Writer and reader key-set drift check | REQ-004 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "_crawl_to_chunk_document" scripts tests` shows the one-argument call and definition; the docstring names the placeholders.
- `AC-2` (REQ-002, REQ-004): `rg -n "data\.source_file|data\.chunk_type|data\.chunking_strategy|data\.chunk_index|data\.generation_id" scripts/rag/ingestion/chunk_splitter.py` finds nothing; payload tests and snapshots pass unmodified.
- `AC-3` (REQ-003, REQ-006): the three test groups pass and the mutation fails them.
- `AC-4` (REQ-005): the documentation sentence reads back at intent level; gates pass.
- `AC-5` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run python tools/check_contract_drift.py`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` clean.

## Tests
- `REQ-003`: `TestCrawlToChunkCarrier` in `tests/rag/ingestion/test_chunk_splitter.py`: (a) placeholders of `_crawl_to_chunk_document`; (b) placeholder independence through `_build_chunk_list` for `http://example.com/page` and `http://example.com/page.md` documents; (c) `process_all` payload `source_file` and `chunking_strategy` (`text` and `heading`). Written first (Phase 1); (a) is adjusted to the new placeholder in Phase 2.
- Kept unmodified: `TestChunkPayloadKeyContract`, snapshot tests, `test_generation_lifecycle.py`, `test_pipeline_utils_strict.py`.
- Mutation check recorded as evidence: read `data.source_file` in `_extract_chunk_metadata`.
- Coverage: changed lines are covered by the write-path tests.

## Documentation Impact
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`: one sentence at the seam: the converted document carries placeholders for the chunk-only fields and the splitter does not read them.
- `docs/21_rag/rag_04_dto-models-types.md`: read back; the code now matches its crawl-stage placeholder statement.

## Assumptions
- The documented placeholder (`""`) is the intended crawl-stage value (UNK-02); no reader of the carrier exists, so the change cannot alter behavior.
- Step 8b overlap judgments: the chunkrev001 and chunkrev002 Plans edit comments and the payload builder in the same file; the chunkrev006 and chunkrev007 Plans edit `_is_markdown_source`, `_extract_chunk_metadata` and the payload builder and start from this Plan (their structured dependencies); `test_chunk_splitter.py` is also edited by other chunk Plans at other tests: compatible; `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` is edited by other Plans at other paragraphs: compatible.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Does the owner want a dedicated pre-chunk DTO (Option 2)? | Edits the cross-stage `models_data.py`; changes the documented seam | Recommendation recorded and taken: Option 1 | False |
| UNK-02 | Should `chunk_index` use an obviously invalid sentinel, or is the `generation_id` rejection sufficient containment? | No document states a rule | Left as is; recorded as an owner question | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low: carrier function | 8 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low: new test class | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | Low: one sentence | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (three rows); the four analyses ran: no new import edge; the carrier's only consumer is the splitter; no data or operational change.
- Predictable fallout checks: `vulture` none (the parameter disappears); module size falls slightly.
- Release units: none.

## Implementation steps
1. **Phase 1: Tests**
   - [ ] Add `TestCrawlToChunkCarrier` to `tests/rag/ingestion/test_chunk_splitter.py`; run (b) and (c) green against the current code (REQ-003).
2. **Phase 2: Carrier function**
   - [ ] Edit `_crawl_to_chunk_document` and its call in `scripts/rag/ingestion/chunk_splitter.py`; update test (a); run the mutation check and `uv run pytest tests/rag/ingestion -q` (REQ-001, REQ-002, REQ-004, REQ-006).
3. **Phase 3: Documentation**
   - [ ] Edit `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`; read back `docs/21_rag/rag_04_dto-models-types.md`; run the docs gates (REQ-005).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run `uv run mypy scripts`, `uv run python tools/check_contract_drift.py`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Splitter seam | Unit and file-based | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | Green |
| Reader side | Regression | `uv run pytest tests/rag/ingestion/test_generation_lifecycle.py tests/rag/ingestion/test_pipeline_utils_strict.py -q` | Green, unmodified |
| Contracts | Static | `uv run python tools/check_contract_drift.py` | No drift |
| Whole change | Type, lint, size, gates | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: a hidden reader of the carrier's `source_file` → **Mitigation**: `rg` over `scripts` finds none; the placeholder-independence test and mypy catch regressions.
- **Risk**: the doc sentence drifts from code → **Mitigation**: the test (a) pins the placeholders.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests | Completed | 20261219-084959 | 20261219-084959 | TestCrawlToChunkCarrier green; group (a) adjusted to '' after the code change; mutation recorded. |
| 2 | Carrier function | Completed | 20261219-084959 | 20261219-084959 | One-argument carrier, source_file '', docstring names the six placeholders; AC-2 rg empty. |
| 3 | Documentation | Completed | 20261219-084959 | 20261219-084959 | rag_02_07 seam sentence added; rag_04 read back, no change needed. |
| 4 | Verification and deployment hand-off | Completed | 20261219-084959 | 20261219-102905 | Verification gates green (batch run); Deployment hand-off executed 2026-12-19 at revision 7997039ca: deploy.sh sync, binaries rebuilt, eventbus restarted after canonical schema re-creation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-225834_01_scripts_rag_ingestion_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-225834_03_docs_21_rag_rag_02_07_ingestion_pipeline-utils.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004505_chunkrev005_chunk-document-carrier.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-185636
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent Option 1 (docstring names placeholders; single derivation of source_file) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Required Changes (single derivation of source_file inside the splitter) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-004 | Constraints (no behavior change; payload byte-identical; reader untouched) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Testing Expectations (assert source_file and chunking_strategy); placeholder-independence is derived | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-006 | Mutation evidence follows the batch convention | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact (Option 1: none required); one sentence added because the doc and code disagreed | `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | 3 | AC-4 | N/A | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-225834 -->
