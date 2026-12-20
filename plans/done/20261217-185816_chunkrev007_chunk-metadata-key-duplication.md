## Goal
- Give the eight chunk grouping keys one owning definition (`ChunkMetadata` in `pipeline_utils.py`, the digest's key tuple derived from it) and make `compute_chunk_generation_id` fail loudly on a missing key, with generation ids byte-identical for existing corpora.

## Priority
Medium

## Scope
- **In-Scope** (recommendation taken in UNK-01: move the TypedDict, derive the tuple):
  - `scripts/rag/ingestion/pipeline_utils.py`: `ChunkMetadata` defined here; the digest key tuple derived from its declaration order; `compute_chunk_generation_id` reads with `metadata[key]`.
  - `scripts/rag/ingestion/chunk_splitter.py`: imports `ChunkMetadata` instead of defining it.
  - Tests: a golden generation id, the key order, the strict lookup, and the metadata and digest equality.
  - `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`: one sentence naming the owner of the grouping keys.
- **Out-of-Scope**: the key set and its order (unchanged; changing either replaces every active generation); the envelope literals (chunkrev002); `ChunkJsonRaw` and `is_already_processed` (chunkrev012); dropping `source_file` from the grouping contract (UNK-02); the ingester parsing; `tools/_contract_manifests.py` pair (it pins `_build_chunk_payload` to `read_chunk_json` and stays valid).
- **Dependencies**: after the chunkrev002 Plan, which edits the payload builder next to the metadata type.
  - **Depends on**: plans/20261217-185402_chunkrev002_chunk-envelope-literals.md | phase 2 | that phase edits the payload builder and the import block of the same module; this Plan then edits the metadata definition and its import

## Background
The eight document-level keys that identify a chunk generation are declared twice: the `ChunkMetadata` TypedDict in `chunk_splitter.py` and the `_KEY_FIELDS` tuple in `pipeline_utils.py`; `compute_chunk_generation_id` hashes `metadata.get(key)` for each key, so a key absent from the mapping hashes as `None`.

Verified at the evidence revision (HEAD `eefad5978`):
- Both lists hold the same eight names in the same order (`url`, `title`, `lang`, `fetched_at`, `etag`, `last_modified`, `source_file`, `chunking_strategy`); nothing links them.
- `compute_chunk_generation_id` has one production caller (`_write_chunk_files`) and no direct test (`rg` over `tests`); identity is pinned only indirectly by `test_generation_lifecycle.py` and the layout tests.
- `ChunkMetadata` is used only inside `chunk_splitter.py` (`_extract_chunk_metadata`, `_build_chunk_payload`); `pipeline_utils.py` already defines `CrawlJsonPayload` and `ChunkJsonRaw`.
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` says the payload shapes `CrawlJsonPayload`, `ChunkJsonRaw` and `ChunkMetadata` are in `pipeline_utils.py`; today `ChunkMetadata` is in `chunk_splitter.py`, so the sentence is wrong now and becomes true once the type moves.
- `ChunkMetadata`'s docstring claims a missing key fails at construction; that holds for static typing only.
- `tools/check_contract_drift.py` covers the payload to reader pair ("No drift found") and not the metadata to digest axis.

Step 2 corrections to the Issue's wording: moving the type resolves the documentation attribution without a doc edit, so the doc change shrinks to one added sentence about ownership; `compute_chunk_generation_id` has no direct test today, so byte identity is pinned by a new golden test computed from the current code before the change (the Issue relied on the lifecycle tests only).

## Problem
- Two lists that must stay equal are joined by a lenient lookup: a key added to one list never enters the digest, or hashes as `None`, and the stale generation is treated as current.
- No gate covers the metadata to digest axis.
- The type docstring overstates a static guarantee; the docs point at the wrong module.

## Reason for Change
- The generation design exists so a stale artifact is never mistaken for a current one.
- The chunk batch expects payload vocabulary changes; each is one line from a silent digest gap.

## Implementation Intent
Pin first (a golden digest and the key order, green against the current code), then move `ChunkMetadata` into `pipeline_utils.py`, derive the key tuple from the type's declaration order (so the order that feeds the digest is the order of the single definition), and switch the lookup to strict indexing. No key is added, removed or reordered.

## Requirements
- `REQ-001`: The eight key names exist in exactly one definition in `scripts/rag/ingestion/`: `ChunkMetadata` in `pipeline_utils.py`; the digest's key tuple is derived from its declaration order; `chunk_splitter.py` imports the type.
- `REQ-002`: `compute_chunk_generation_id` indexes the metadata with `metadata[key]`: a mapping lacking a grouping key raises `KeyError`.
- `REQ-003`: Generation ids are byte-identical: a golden test fixes the id of a fixed metadata mapping and chunk triples (value recorded from the current code before the change); a test fixes the key order.
- `REQ-004`: A test asserts that the key set `_extract_chunk_metadata` returns equals the keys of `ChunkMetadata`, and that the digest uses all of them (changing any one key value changes the id).
- `REQ-005`: The `ChunkMetadata` docstring states the guarantee that actually holds (static typing, strict lookup at digest time); `test_generation_lifecycle.py`, `TestGenerationScopedLayout` and `uv run python tools/check_contract_drift.py` pass unmodified.
- `REQ-006`: `rag_02_03` names the module that owns the grouping keys and states that a missing key fails instead of being ignored; the key list is not restated.
- `REQ-007`: Mutation check recorded as evidence: reverting to `.get` fails the strict-lookup test; swapping two keys fails the golden or order test.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Define `ChunkMetadata`, derive the key tuple, strict lookup | REQ-001, REQ-002, REQ-005; AC-1, AC-2 | Verified: `_KEY_FIELDS` and `.get(key)` in `compute_chunk_generation_id`; the module already defines the other payload shapes; 18826 B (checked in Step 3) | `tests/rag/ingestion/test_generation_lifecycle.py`, `tests/rag/ingestion/test_pipeline_utils_strict.py` | Verified |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Remove the local `ChunkMetadata`; import it | REQ-001; AC-1 | Verified: `ChunkMetadata` is used only inside this module; 29708 B (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_generation_lifecycle.py` | Modify | Golden digest, key order, strict lookup, equality tests | REQ-003, REQ-004, REQ-007; AC-3, AC-4 | Verified: no direct test of `compute_chunk_generation_id` exists (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | One sentence on the owner of the grouping keys | REQ-006; AC-5 | Verified: the attribution sentence is wrong until the type moves (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_contract_manifests.py` | Contract pair for the chunk payload and reader; must keep matching | REQ-005 |
| `tests/rag/ingestion/test_chunk_splitter.py` | `TestGenerationScopedLayout` is a byte-identity gate | REQ-003 |
| `.importlinter` | Package-level contracts; no edit (both modules are in `rag.ingestion`) | REQ-001 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "\"chunking_strategy\"|_KEY_FIELDS" scripts/rag/ingestion/pipeline_utils.py scripts/rag/ingestion/chunk_splitter.py` shows one definition of the eight names (the metadata builder's dict literal and the payload builder are the producers, not definitions).
- `AC-2` (REQ-002): a metadata mapping missing a key raises `KeyError`.
- `AC-3` (REQ-003): the golden id and key order tests pass before and after; the lifecycle and layout tests pass unmodified.
- `AC-4` (REQ-004, REQ-007): the equality test passes; the two mutations fail tests.
- `AC-5` (REQ-005, REQ-006): `uv run python tools/check_contract_drift.py` reports no drift; the doc sentence reads back at intent level.
- `AC-6` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py` clean.

## Tests
- `REQ-003`, `REQ-004`, `REQ-007`: `TestChunkGenerationIdKeys` in `tests/rag/ingestion/test_generation_lifecycle.py`: golden id for a fixed metadata mapping and triples (recorded from the current code in Phase 1), key order tuple, `KeyError` on a missing key, per-key sensitivity, and `set(_extract_chunk_metadata(...)) == set(ChunkMetadata.__annotations__)` through a real splitter.
- Kept unmodified: `test_generation_lifecycle.py` identity, pointer and cleanup tests; `TestGenerationScopedLayout`; `TestChunkPayloadKeyContract`.
- Mutation checks recorded as evidence: `.get` instead of indexing; swap two keys in `ChunkMetadata`.
- Coverage: the changed lines are covered.

## Documentation Impact
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`: one sentence: `ChunkMetadata` in `pipeline_utils.py` owns the grouping keys, and a metadata mapping lacking one fails when the id is computed. The existing sentence that places the payload shapes in `pipeline_utils.py` becomes accurate.
- No key list is restated.

## Assumptions
- The declaration order of a TypedDict's annotations is stable and equals the current tuple order; the golden and order tests pin it.
- Moving the type does not change any import-linter contract (both modules are in `rag.ingestion`).
- Step 8b overlap judgments: the chunkrev002 Plan is sequenced by the structured dependency; the chunkrev005 and chunkrev006 Plans edit other functions of `chunk_splitter.py`; the chunkrev012 Plan (`ChunkJsonRaw`) edits other definitions of `pipeline_utils.py` and starts after this Plan; `rag_02_03` is edited by other chunk Plans at other paragraphs; `test_generation_lifecycle.py` gets a new class only: compatible.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Move `ChunkMetadata` to `pipeline_utils.py` or keep it and assert equality at import time? | Project preference not stated | Recommendation recorded and taken: move it and derive the tuple (one definition, the docs sentence becomes true) | False |
| UNK-02 | Are the eight names the permanent grouping contract (should `source_file` eventually drop out)? | Not decided; changing the set replaces every active generation | Left unchanged; owner question | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Medium: moved type and strict digest lookup | 3 | High (92% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low: import instead of definition | 8 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_generation_lifecycle.py` | Modify | Low: new test class | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Low: one sentence | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (four rows); the four analyses ran: `chunk_splitter.py` gains one name in an import it already has; `pipeline_utils.py` gains a TypedDict (about 400 B); consumers of `ChunkMetadata` are the splitter only; the digest input is unchanged; no operational change except that generation ids must not change (golden test).
- Predictable fallout checks: `pipeline_utils.py` stays well under the size gate; `vulture` none; the contract drift gate unchanged.
- Release units: none.

## Implementation steps
1. **Phase 1: Pin the digest**
   - [ ] Add `TestChunkGenerationIdKeys` to `tests/rag/ingestion/test_generation_lifecycle.py` with the golden value recorded from the current code; run green (REQ-003, REQ-004).
2. **Phase 2: Single definition and strict lookup**
   - [ ] Move `ChunkMetadata` into `scripts/rag/ingestion/pipeline_utils.py`, derive the key tuple, switch to `metadata[key]`, import the type in `scripts/rag/ingestion/chunk_splitter.py`; correct the docstring; run the lifecycle, layout and drift checks and both mutations (REQ-001, REQ-002, REQ-005, REQ-007).
3. **Phase 3: Documentation**
   - [ ] Edit `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`; run the docs gates (REQ-006).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_contract_drift.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Generation identity | Unit and lifecycle | `uv run pytest tests/rag/ingestion/test_generation_lifecycle.py tests/rag/ingestion/test_chunk_splitter.py -q` | Green; golden id unchanged |
| Contracts | Static | `uv run python tools/check_contract_drift.py`; `PYTHONPATH=scripts uv run lint-imports` | Clean |
| Whole change | Type, lint, size, gates | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: a changed key order silently replaces every active generation → **Mitigation**: golden id and order tests run before the move.
- **Risk**: strict lookup raises in a caller passing a partial mapping → **Mitigation**: the only production caller passes the full metadata; tests cover the splitter path.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pin the digest | Completed | — | 20261219-093925 |  |
| 2 | Single definition and strict lookup | Completed | — | 20261219-093925 |  |
| 3 | Documentation | Completed | — | 20261219-093925 |  |
| 4 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-230437_01_scripts_rag_ingestion_pipeline_utils.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-230437_02_scripts_rag_ingestion_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-230437_04_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-185816
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_generation_lifecycle.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (remove the duplicate eight-name definition) | `scripts/rag/ingestion/pipeline_utils.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_generation_lifecycle.py`, `tests/rag/ingestion/test_pipeline_utils_strict.py` | Explicit in issue |
| REQ-002 | Required Changes (strict lookup in compute_chunk_generation_id) | `scripts/rag/ingestion/pipeline_utils.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_generation_lifecycle.py`, `tests/rag/ingestion/test_pipeline_utils_strict.py` | Explicit in issue |
| REQ-005 | Constraints (reader key set and drift gate unchanged); docstring correction derived | `scripts/rag/ingestion/pipeline_utils.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_generation_lifecycle.py`, `tests/rag/ingestion/test_pipeline_utils_strict.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes (remove the duplicate eight-name definition) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Constraints (digest byte-identical; key order is part of the digest) | `tests/rag/ingestion/test_generation_lifecycle.py` | 1 | AC-3, AC-4 | `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-004 | Required Changes (test that metadata and digest keys cover the same names) | `tests/rag/ingestion/test_generation_lifecycle.py` | 1 | AC-3, AC-4 | `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-007 | Mutation evidence follows the batch convention | `tests/rag/ingestion/test_generation_lifecycle.py` | 1 | AC-3, AC-4 | `tests/rag/ingestion/test_generation_lifecycle.py` | Derived from confirmed evidence |
| REQ-006 | Documentation Impact (correct the module attribution) | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 3 | AC-5 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-230437 -->
