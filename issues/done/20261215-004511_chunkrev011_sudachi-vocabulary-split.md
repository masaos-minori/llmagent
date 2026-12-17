# Sudachi vocabulary is split across three modules with no seam for the tokenizer

## Priority
Medium

## Summary
The Sudachi adapter is defined in `scripts/rag/ingestion/chunk_japanese.py` (`Tokenizer` and `_Token`
Protocols, `_SPLIT_MODE_C`) but the dictionary and tokenizer object are constructed in
`scripts/rag/ingestion/chunk_splitter.py`, and the identical construction appears a third time in the
query layer (`scripts/rag/repository.py`). The split-mode rationale is duplicated verbatim in two files,
and the Protocol types the mode as `object`, so nothing in the type system connects the mode constant to
the tokenizer the docs describe as "SplitMode.C".

## Background
The ragcrv006 refactor introduced the local Protocols so the tokenization path carries no `Any` and no
third-party Sudachi type in annotations (`chunk_japanese.py:27-46`, marked `ragcrv006, REQ-006`). The
settings were consolidated into the `ChunkSettings` value object at the same time
(`chunk_splitter.py:203-211`), and the tokenizer was left as a host-built field. `docs/21_rag/
rag_02_08_ingestion_pipeline-shared.md:34` describes the module as "Morphological analysis-based chunking
for Japanese text using Sudachi SplitMode.C".

## Problem
- Ownership is split one field wide: `chunk_japanese.py:61` declares `_tokenizer: Tokenizer` on the mixin,
  `chunk_splitter.py:216` assigns `self._tokenizer: Tokenizer = sd_dict.create()`, and
  `chunk_japanese.py:87` is the only consumer (`self._tokenizer.tokenize(text, _SPLIT_MODE_C)`).
- The mode constant lives in the consumer module (`chunk_japanese.py:51`) while the object it is passed to
  is created in the host module (`chunk_splitter.py:215-216`). The rationale comment is written twice:
  `chunk_japanese.py:49-50` ("SplitMode.C: longest compound unit; optimal for NLP downstream tasks. Kept
  at the consumer so the adapter stays a single `self._tokenizer` field.") and `chunk_splitter.py:213-214`
  ("SplitMode.C: longest compound unit; optimal for NLP downstream tasks. Stored behind the local
  Tokenizer Protocol so no Any leaks into the path."). Two copies of one design decision drift
  independently.
- The typed seam does not constrain the mode. `Tokenizer.tokenize(self, text: str, mode: object)`
  (`chunk_japanese.py:46`) accepts any value, so a future call site passing a different `SplitMode`, or a
  raw string, type-checks. `_normalize_ja_sentence`'s docstring (`:83`) and
  `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md:34` both state SplitMode.C as the behavior, but the
  type is what the next contributor reads. `normalized_content` is written into chunk artifacts and
  indexed (`docs/21_rag/rag_05_07-rag-index-consistency-checks.md:62`), so a silent mode change is a
  retrieval-behavior change.
- Construction has no seam: `ChunkSplitter.__init__` builds `sudachi_dict.Dictionary(...)` directly
  (`chunk_splitter.py:215`). The tests therefore patch the third-party class globally
  (`tests/rag/ingestion/test_chunk_splitter.py:1218` and `:1246`
  `monkeypatch.setattr("sudachipy.dictionary.Dictionary", mock_dictionary)`) instead of injecting a
  tokenizer, and `TestSudachiResolverWiring` asserts the wiring by inspecting a mock's call arguments
  rather than the splitter's collaborator.
- The same vocabulary exists a third time in the query layer: `_SudachiTokenizer`
  (`scripts/rag/repository.py:28-48`) independently resolves `resolve_sudachi_dict_path()` (`:46`) and
  re-derives `SplitMode.C` (`:48`), with its own `self._mode: object = None` (`:34`) and its own
  `type: ignore[attr-defined]` at `:56`. Two layers of RAG now hold Sudachi adapters with the same rule
  and no shared definition.
- Cost is not the argument for changing this. Measured 2026-12-15 with `uv run python`:
  `Dictionary(dict="/opt/llm/dict/system.dic")` (the 217 MB production dictionary) plus `create()` takes
  0.063 s and 69.8 MB peak RSS; `dict="core"` takes 0.025 s. Building it eagerly in `__init__` is not a
  measurable startup penalty, so this issue is about vocabulary ownership, not about deferring work.

## Reason for Change
- The Protocols were introduced to make the tokenization boundary explicit; leaving the mode as `object`
  and the construction hard-coded in the host keeps the boundary half-typed, which is the half a future
  edit will rely on.
- The duplicated rationale comments are the only record of why SplitMode.C was chosen. Two copies mean a
  future change to one reads as "the mode changed in this module", not "the mode changed".
- Consolidating the query-side copy is where the real duplication is, but `scripts/rag/repository.py` is
  outside this allocation (the query pipeline batch reviews it), so this issue names it and does not act
  on it.

## Implementation Intent
Keep the Sudachi vocabulary in one chunk-side module and give construction one seam.
1. Move the tokenizer construction out of the inline statement in `ChunkSplitter.__init__` into a small
   named factory in `chunk_japanese.py` (for example `build_sudachi_tokenizer() -> Tokenizer`) that owns
   both `resolve_sudachi_dict_path()` and `sudachipy.dictionary`, and call it once from `__init__`. That
   puts the Sudachi imports in one module and makes the collaborator replaceable without patching a
   third-party class.
2. Keep the single copy of the SplitMode.C rationale in `chunk_japanese.py` next to `_SPLIT_MODE_C`, and
   delete the duplicate comment in `chunk_splitter.py`.
3. Decide the mode's type deliberately: either type `Tokenizer.tokenize`'s `mode` parameter as
   `sudachipy.tokenizer.Tokenizer.SplitMode` (accepting a Sudachi type in one Protocol signature), or keep
   `object` and record in the Protocol docstring that the only permitted value is `_SPLIT_MODE_C`. Both
   remove the ambiguity; the first is stricter and is the recommendation only if the owner accepts a
   third-party type in the signature.
Do not unify with `scripts/rag/repository.py` in this issue: that file belongs to the query pipeline and
needs the owner's explicit approval.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_japanese.py` (`:17`, `:27-51`, `:61`, `:83-87`)
- `scripts/rag/ingestion/chunk_splitter.py` (`:28-29`, `:37`, `:213-216`)
- `tests/rag/ingestion/test_chunk_splitter.py` (`TestSudachiResolverWiring` `:1205-1342`,
  `_StubToken` `:26`, `_StubTokenizer` `:36`, `_FixedTokenizer` `:57`, `_RaisingTokenizer` `:67`)
- `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` (`:34`)
- Out of this allocation, related: `scripts/rag/repository.py` (`:28-56`)

## Required Changes
- Introduce one named tokenizer factory on the chunk side and call it from `ChunkSplitter.__init__`.
- Remove the Sudachi dictionary import and construction from `chunk_splitter.py` once the factory owns
  them, keeping `Tokenizer` imported from `chunk_japanese.py` (`:37`) as the annotation.
- Keep one copy of the SplitMode.C rationale.
- Record the permitted value of `mode` in the `Tokenizer` Protocol, or type it as the Sudachi enum.
- Keep the existing tests passing; move them from patching `sudachipy.dictionary.Dictionary` to injecting
  the factory only if the factory is added.

## Constraints
- `normalized_content` values must not change: the mode is part of chunk content identity
  (`compute_chunk_generation_id`, `pipeline_utils.py:115-127`), and `normalized_content` is what FTS5
  indexes for Japanese (`docs/21_rag/rag_05_07-rag-index-consistency-checks.md:62`). A mode change is a
  re-ingest event, not a refactor.
- `TokenizationError` must keep propagating per file
  (`docs/21_rag/rag_05_04-error-handling-reference.md:36`): moving construction into a factory must not
  move a dictionary failure from `__init__` time into the middle of a file's processing without stating
  it. Today a dictionary failure fails at construction; `TestSudachiResolverWiring` and the
  `_RaisingTokenizer` fixture (`tests/rag/ingestion/test_chunk_splitter.py:67-81`, whose marker text is
  `"sudachi dictionary failure"` at `:79`) exercise that boundary.
- Do not change which dictionary is resolved. `resolve_sudachi_dict_path`
  (`scripts/shared/runtime_paths.py:125-147`) is shared with the query layer and its precedence is
  documented behavior.
- Do not edit `scripts/rag/repository.py` or `scripts/shared/runtime_paths.py` without explicit owner
  approval: both are shared with the query pipeline.

## Acceptance Criteria
- Sudachi is imported by exactly one chunk-side module.
- The SplitMode.C rationale appears once in `scripts/rag/ingestion/`.
- A test can replace the tokenizer without patching `sudachipy.dictionary.Dictionary`.
- The `mode` parameter's permitted value is either typed or documented in the Protocol it is passed
  through.
- `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, and `uv run lint-imports` stay green.

## Testing Expectations
- `TestSudachiResolverWiring` (`tests/rag/ingestion/test_chunk_splitter.py:1205-1342`) must keep asserting
  that the resolved dictionary argument is forwarded verbatim; it may assert it through the factory
  instead of a globally patched third-party class.
- Keep `TestJapaneseChunkOverlap` (`:304-415`) and the `TokenizationError` propagation tests
  (`:2020`, `:2063-2065`) unchanged: they are the proof the consumer path is untouched.
- Add one test that the factory returns an object satisfying the `Tokenizer` Protocol, so the seam is
  pinned by a test rather than by an annotation.

## Documentation Impact
- `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md:34` describes the module's Sudachi use; if the
  factory becomes the named seam, name it there without describing its internals.
- No configuration documentation changes: the dictionary precedence rule lives in
  `scripts/shared/runtime_paths.py` and is already the shared contract.

## Out of Scope
- Changing the split mode, the dictionary, or the `ja_stop_pos` categories.
- Unifying the chunk-side and query-side Sudachi adapters (`scripts/rag/repository.py:28-56`), which
  requires owner approval and belongs to the query pipeline review.
- Lazy-loading Sudachi for startup cost: the measured cost (0.063 s, 69.8 MB RSS with the production
  dictionary) does not justify it.

## Dependencies
- Related: `issues/20261215-004513_chunkrev013_chunk-strategy-module-split.md` (moving the mixins moves
  this adapter with them, so settle the adapter's owner first).
- Related: `issues/20261215-004505_chunkrev005_chunk-document-carrier.md` (the same module boundary:
  what the host passes to the mixin).

## Unresolved Questions
- 不明: whether the owner accepts a Sudachi type (`sudachipy.tokenizer.Tokenizer.SplitMode`) appearing in
  the `Tokenizer` Protocol signature, which is the only way to type `mode` strictly.
- 不明: whether the query layer's `_SudachiTokenizer` (`scripts/rag/repository.py:28-56`) should share the
  chunk-side factory. That would add a `rag/repository.py` to `rag/ingestion/` dependency, which the
  current `.importlinter` contracts do not describe.
- 不明: whether production runs a compiled build. `resolve_sudachi_dict_path`
  (`scripts/shared/runtime_paths.py:130-147`) uses `/opt/llm/dict/system.dic` only when `__compiled__` is
  present, and the deployment runs `uv run`, which resolves `"core"`. `docs/21_rag/
  rag_03_06_query_pipeline-helpers-and-cache.md:50` documents the query side as loading dictionary `core`;
  whether the 217 MB dictionary is meant to be used in production was not recorded.

## AI Implementation Instruction
Move construction into one factory in `chunk_japanese.py`, delete one duplicate comment, and record the
mode's permitted value. Do not change the split mode, the dictionary argument, or any file under
`scripts/rag/` outside `rag/ingestion/`.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004511
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`
