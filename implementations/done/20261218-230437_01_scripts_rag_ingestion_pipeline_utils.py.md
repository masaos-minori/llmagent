## Goal

Make `scripts/rag/ingestion/pipeline_utils.py` the single owner of the eight chunk grouping keys: `ChunkMetadata` defined here, the digest key tuple derived from its declaration order, and `compute_chunk_generation_id` failing loudly on a missing key (REQ-001, REQ-002), with generation ids byte-identical for existing corpora (REQ-003), pinned by the companion tests (REQ-004, REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/pipeline_utils.py` — add `ChunkMetadata`, derive `_KEY_FIELDS` from it, switch the digest to strict indexing, and fix the docstring guarantee wording.
- Companion test file: `tests/rag/ingestion/test_generation_lifecycle.py` — the new `TestChunkGenerationIdKeys` (new) class (Plan row 3, covered here per the companion rule).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: `_KEY_FIELDS` at `pipeline_utils.py:43-52` holds the eight names in the same order as the `ChunkMetadata` TypedDict at `chunk_splitter.py:118-132`; `compute_chunk_generation_id` (`:117`) hashes `metadata.get(key)` at `:127`; `ChunkMetadata`'s docstring (`:119-123`) claims construction-time failure that only static typing provides; no test calls `compute_chunk_generation_id` directly today.
- `check_evidence_freshness.py` flagged `pipeline_utils.py` and `tools/_contract_manifests.py` as changed since the evidence revision: `pipeline_utils.py` grew to 20510 B through the 20261218 merge batch (the Plan's 18826 B evidence figure is stale but the headroom against the 32768 B gate is larger, so the size claim still holds), and the manifest pair `writer_symbol="_build_chunk_payload"` / `reader_symbol="read_chunk_json"` (`tools/_contract_manifests.py:157-159`) is intact and stays valid (Plan Out-of-Scope). No Plan correction needed.
- Landing order: the Plan's Scope Dependency places this Plan after chunkrev002 (whose procedure `implementations/20261218-224659_01_...` edits the payload builder and the import block of this module); `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 7. Sequencing dependency, not a conflict.
- The key set and order are the permanent grouping contract for this Plan (UNK-02 left open): derived tuple, same eight names, same order, byte-identical ids.

## Design decisions

- Move `ChunkMetadata` to `pipeline_utils.py` and derive `_KEY_FIELDS` from `ChunkMetadata.__annotations__` order (Plan UNK-01 recommendation): one definition, and the existing rag_02_03 sentence about payload shapes living in `pipeline_utils.py` becomes true without rewording (REQ-001, REQ-006 handled by seq 04).
- Strict `metadata[key]` indexing replaces `.get(key)`: a mapping lacking a grouping key raises `KeyError` instead of hashing `None` (REQ-002); the docstring wording states the guarantee that actually holds — static typing plus strict lookup at digest time (REQ-005).

## Alternatives considered

N/A: keeping the type local with an import-time equality assert is recorded and rejected in the Plan (UNK-01).

## Implementation
### Target file
`scripts/rag/ingestion/pipeline_utils.py`

### Procedure
1. Before editing the code, add the companion test class (see Companion test files) and record the golden generation id from the current code (Plan phase 1); run it green.
2. Move the `ChunkMetadata` TypedDict definition (fields, order and optionality exactly as at `chunk_splitter.py:118-132`) into this module next to `CrawlJsonPayload` and `ChunkJsonRaw`; replace the literal `_KEY_FIELDS` tuple (`:43-52`) with one derived from `tuple(ChunkMetadata.__annotations__)` (REQ-001).
3. In `compute_chunk_generation_id` (`:117`), replace `metadata.get(key)` (`:127`) with `metadata[key]` (REQ-002). Keep the sibling `.get` uses in the crawl/candidate helpers untouched — they are different contracts.
4. Rewrite the moved `ChunkMetadata` docstring: all eight keys are required by static typing and the digest reads them strictly, so a missing key raises `KeyError` at digest time (REQ-005).

### Method
Type relocation plus tuple derivation plus one lookup change; no key name or order change (REQ-003); module size impact is small against the 12258 B headroom (Plan Design, re-measured above).

### Details
`tuple(ChunkMetadata.__annotations__)` preserves declaration order (Python 3.13 dicts), which is what the golden id depends on; the key order test pins it independently (REQ-003).

### Companion test files
- `tests/rag/ingestion/test_generation_lifecycle.py`
  - Procedure: Add `TestChunkGenerationIdKeys` (new) (Plan Tests): a golden generation id for a fixed metadata mapping and chunk triples recorded from the current code before any edit; a key-order test pinning the eight names in order; a strict-lookup test asserting `KeyError` when the mapping lacks a key; a per-key sensitivity test (changing any one key value changes the id); and an equality test `set(_extract_chunk_metadata(...)) == set(ChunkMetadata.__annotations__)` through a real splitter (REQ-003, REQ-004). Keep the existing lifecycle, pointer, cleanup tests and `TestChunkPayloadKeyContract` unmodified; `TestGenerationScopedLayout` lives in `test_chunk_splitter.py` and also stays unmodified (REQ-005).
  - Validation: golden and order tests green before and after the code edit; two mutation checks with evidence recorded and restore: reverting to `.get` fails the strict-lookup test; swapping two keys in `ChunkMetadata` fails the golden or order test (REQ-007, AC-4).

## Compatibility considerations

Generation ids are byte-identical for existing corpora (REQ-003), so no generation retirement; `test_generation_lifecycle.py` identity tests, `TestGenerationScopedLayout` and `uv run python tools/check_contract_drift.py` pass unmodified (REQ-005, AC-5); `chunk_splitter.py` imports the type (sibling procedure seq 02).

## Security considerations

N/A: internal contract hardening; no I/O or trust-boundary change.

## Rollback considerations

N/A: revert the commit (the golden id makes accidental id drift visible either way).

## Validation plan

- `uv run pytest tests/rag/ingestion/test_generation_lifecycle.py tests/rag/ingestion/test_pipeline_utils_strict.py -q` — green (Plan Validation plan).
- `uv run python tools/check_contract_drift.py`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py` — clean (AC-5, AC-6).
- `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/run_validation_gates.py` — green (AC-6).

## Completion criteria

- AC-1: `rg` shows the eight names defined once (the metadata and payload builder dict literals are producers, not definitions).
- AC-2/AC-3: a missing key raises `KeyError`; golden id and key order green before and after; lifecycle and layout tests unmodified.
- AC-4: equality test green; both mutation results recorded.

## Out of Scope

The key set and its order (UNCHANGED; UNK-02 owner question), the envelope literals (chunkrev002), `ChunkJsonRaw` and `is_already_processed` (chunkrev012), the ingester parsing, `tools/_contract_manifests.py`, and the docs page (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-093841 | 20261219-093841 | Executed in the batch order: companion tests and the golden id first, then the move. `ChunkMetadata` now at `pipeline_utils.py:65` next to `CrawlJsonPayload`/`ChunkJsonRaw` with fields, order and optionality unchanged; the literal tuple replaced by `_KEY_FIELDS = tuple(ChunkMetadata.__annotations__)` (`:85`); the digest reads `metadata[key]` (`:141`); docstring states the guarantee that holds. Sibling `.get` uses in the crawl/candidate helpers untouched. Module 21102 B, inside the 32768 B gate. |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_generation_lifecycle.py`) | Completed | 20261219-093841 | 20261219-093841 | `TestChunkGenerationIdKeys` added (5 tests) with the golden id `1d7bfe31ed63d5e5` recorded from the code before any edit; golden and order pins green before and after. Mutation evidence with restore: reverting to `.get` fails the strict-lookup test (1 failed, 4 passed); swapping `url` and `title` declaration order fails the golden and order tests (2 failed, 3 passed); restored, 5 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-093841 | 20261219-093841 | mypy, ruff, `check_module_size`, `PYTHONPATH=scripts uv run lint-imports` and the full gate run green. `check_contract_drift.py` reported the eight grouping keys as writer-versus-reader drift after the move: `check_contract_drift.py` resolves `{**metadata}` only for a TypedDict defined in the writer's own module, so the relocated type became a false positive. Added the minimal resolver `_imported_typed_dicts` (skips unreadable or non-TypedDict imports), 2 tests plus fixtures; 13 tests pass and the checker reports no drift. Recorded as an out-of-target-file change needed to keep the gate honest. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261219-093841 | 20261219-093841 | Documentation is the seq 04 procedure's row: the ownership sentence added to the section 3.1 paragraph; no key list, wording agrees with the moved docstring. |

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
- **Requirement ID**: `REQ-001` (single definition, derived tuple), `REQ-002` (strict lookup), `REQ-003` (byte-identical ids), `REQ-005` (docstring honesty, unmodified tests); via the companion row also `REQ-004` (equality and sensitivity tests), `REQ-007` (mutation evidence)
- **Source issue**: issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185816_chunkrev007_chunk-metadata-key-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-230437
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `tests/rag/ingestion/test_generation_lifecycle.py`
