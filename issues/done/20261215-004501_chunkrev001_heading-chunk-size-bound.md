# Markdown heading chunks can exceed max_chunk when md_index_enable is false

## Priority
High

## Summary
`md_snippet_max_chars` is checked against `max_chunk` only when `md_index_enable` is true, but heading
chunking also runs for `.md`/`.markdown`/`.mdx` sources when the flag is false. With the shipped
`config/chunk_splitter.toml` values (`max_chunk = 500`, `md_snippet_max_chars = 600`,
`md_index_enable = false`) a heading section up to 600 characters is written as one chunk, so the
`max_chunk` bound documented as a chunk-size limit is not enforced on that path. Decide which of the
three consistent readings is intended and make code, config, and docs state the same rule.

## Background
The chunk review batch (`python-code-review` over `scripts/rag/ingestion/chunk_splitter.py`,
`chunk_english.py`, `chunk_japanese.py`, `chunk_utils.py`, and the chunk-side vocabulary of
`pipeline_utils.py`) measured the size rules end to end. The chunk-size values themselves are an
accepted unvalidated heuristic (`NC-034`, `docs/21_rag/rag_05_01-configuration-reference.md:47`) and
are not re-opened by this issue; what is open is the relation between the two bounds, which the
constructor validates conditionally.

## Problem
- `scripts/rag/ingestion/chunk_splitter.py:194-197` validates `min_chunk <= md_snippet_max_chars <=
  max_chunk` only under `if md_index_enable:`, and
  `tests/rag/ingestion/test_chunk_splitter.py:226-232` locks that condition as intended behavior
  ("the 600 vs 500 mismatch is unchecked").
- `scripts/rag/ingestion/chunk_splitter.py:374-377` applies heading chunking to
  `.md`/`.markdown`/`.mdx` URLs **regardless of `md_index_enable`**, so with the shipped config the
  heading path is live while its bound is unchecked.
- `scripts/rag/ingestion/chunk_splitter.py:399-407` emits a section as one chunk when
  `len(section) <= md_snippet_max_chars`; the `max_chunk` fallback (`_chunk_english` /
  `_chunk_japanese`, `:412-417`) is only reached above `md_snippet_max_chars`.
- Measured 2026-12-15 with a throwaway probe against the real `ChunkSplitter`
  (`/tmp/opencode/chunkrev/probe_md_cap.py`, config copied from `config/chunk_splitter.toml`): a
  555-character section of a `http://example.com/page.md` source produced one chunk of
  `content_len=555`, `chunking_strategy=heading`, with `max_chunk = 500`. The chunk was written,
  validated, and activated as a normal generation.
- No test asserts an upper bound for heading chunks: the only size-bound assertion in the chunk
  suite is the code path (`tests/rag/ingestion/test_chunk_splitter.py:268-273`), and
  `TestMdSnippetValidation` (`:205-232`) covers construction-time relations only.
- `docs/21_rag/rag_05_01-configuration-reference.md:46` describes `md_snippet_max_chars` as a
  fallback threshold and `:47` as the only place the relation is enforced, while
  `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:37` describes the same two keys without
  stating that a heading chunk may be larger than `max_chunk`.

## Reason for Change
- The downstream consumers treat `max_chunk` as the size contract for chunk content
  (`_split_overlong` in `scripts/rag/ingestion/chunk_utils.py:73-95` and the code chunker both cap at
  `max_chunk`); a heading chunk above it is the only way an oversized chunk reaches
  `scripts/rag/ingestion/ingester.py` and the embedding stage.
- The gap is invisible in the shipped configuration because the guard that would have caught it is
  switched off by the same flag that is not required for the path to run: `md_index_enable` gates the
  *detection* heuristic (`:378-383`), not the *size rule* (`:399`).
- Leaving the three artifacts inconsistent means the next reviewer re-measures the same numbers, and
  an operator who lowers `md_snippet_max_chars` below `max_chunk` gets a construction error instead of
  the intended bound only when the unrelated detection flag happens to be true.

## Implementation Intent
Resolve one question first, then make one edit per layer. The decision is a Needs-Confirmation item
(`不明` in the final report) because all three options change observable output or documented meaning:
1. Enforce the relation unconditionally in `ChunkSplitter.__init__` (config becomes the fix; the
   shipped `600`/`500` pair then fails at construction and must be re-chosen by the owner).
2. Keep the conditional validation and bound the heading path itself: fall back to language
   chunking when `len(section) > max_chunk`, so `md_snippet_max_chars` only decides *which* bound
   applies and `max_chunk` is the unconditional ceiling.
3. Keep the code as-is and state in `docs/21_rag/rag_05_01-configuration-reference.md` and
   `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` that heading chunks are deliberately
   exempt from `max_chunk` up to `md_snippet_max_chars`, and rename the docs' "chunk size" wording so
   it no longer reads as a global ceiling.
Option 3 is the only choice that changes no written chunk file; options 1 and 2 change chunk content,
which changes `compute_chunk_generation_id` output (`scripts/rag/ingestion/pipeline_utils.py:115-127`)
and therefore retires and rewrites the active generation of every affected source on the next run.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_splitter.py` (`:186-207` settings validation, `:365-418` Markdown
  heading path)
- `config/chunk_splitter.toml` (chunk-size group)
- `tests/rag/ingestion/test_chunk_splitter.py` (`TestMdSnippetValidation`, `TestCodeChunkSizeBound`)
- `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

## Required Changes
- Record the owner's decision between the three options above before any code change; the decision is
  a prerequisite, not an implementation detail.
- Under option 1: move the `md_snippet_max_chars` relation check out of the `md_index_enable`
  condition, update `TestMdSnippetValidation` so the disabled-flag case asserts the same rejection,
  and set `config/chunk_splitter.toml` to values that satisfy the unconditional rule.
- Under option 2: make the oversized-section fallback trigger on `max_chunk` and keep
  `md_snippet_max_chars` as the *heading-vs-language-split* threshold, so a chunk never exceeds
  `max_chunk` on any path.
- Under option 3: keep code and config unchanged and state the exemption in both docs pages.
- In all three options: add one regression test that asserts the chosen rule for a `.md` source with
  `md_index_enable = false`, because no existing test covers that combination.

## Constraints
- The chunk-size values themselves are `NC-034` (unvalidated heuristic,
  `docs/21_rag/rag_05_01-configuration-reference.md:47`); this issue MUST NOT re-derive or re-tune
  `min_chunk`, `max_chunk`, or `chunk_overlap`.
- Chunk content is hashed into the generation id (`scripts/rag/ingestion/pipeline_utils.py:115-127`),
  so any change that alters chunk content forces a generation swap and re-ingestion for every
  affected source. `scripts/rag/ingestion/ingester.py` and the freshness check
  (`issues/20261214-215047_ingestrev003_freshness-query-duplication.md`) then see new chunk rows.
- `tests/rag/ingestion/test_chunk_splitter.py:226-232` currently locks the unchecked case; changing
  it is a behavior change and is only allowed under the option the owner selects.
- `md_index_enable` also gates heuristic Markdown *detection* for non-`.md` sources
  (`chunk_splitter.py:376-384`); the fix must not silently widen detection.

## Acceptance Criteria
- Code, config, and the two documentation pages state one consistent rule about whether a written
  chunk may be longer than `max_chunk`, with no remaining conditional-on-`md_index_enable` wording.
- A `.md` source with `md_index_enable = false` has a test that asserts the rule.
- The shipped `config/chunk_splitter.toml` either satisfies the enforced relation or is documented as
  intentionally outside it.
- `uv run pytest tests/rag/ingestion -q` and `uv run mypy scripts` stay green.

## Testing Expectations
- Keep the existing probe as a regression test inside `tests/rag/ingestion/test_chunk_splitter.py`:
  build a `ChunkSplitter` from the shipped-size config, feed one `.md`-URL source with a section
  between `max_chunk` and `md_snippet_max_chars`, and assert the chosen outcome (rejected at
  construction, split below `max_chunk`, or documented exemption).
- Assert `chunking_strategy` in the written payload for that case, since `chunk_splitter.py:299`
  records the strategy and `scripts/rag/ingestion/ingester.py` persists it.
- Run `uv run python tools/check_contract_drift.py` (chunk writer/reader pair must stay aligned) and
  `uv run pytest tests/rag -q`.

## Documentation Impact
- `docs/21_rag/rag_05_01-configuration-reference.md` (chunk-size group) and
  `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (chunking strategies) must state the
  resolved rule and where the bound is enforced. Describe the rule and its enforcement point, not a
  re-listing of constants or method signatures.
- If option 1 or 2 is chosen, record the operational consequence in the docs: existing chunk
  generations for affected sources are replaced and re-ingested on the next run.

## Out of Scope
- Re-tuning `min_chunk`, `max_chunk`, `chunk_overlap`, or the `NC-034` rationale.
- `MIN_HEADING_LINES_FOR_MARKDOWN` (`chunk_splitter.py:76`, `:383`), whose value 2 is already
  confirmed (`issues/done/20260802-080020_rag_02_03_cleanup_and_heading_lines_rationale.md`).
- Markdown heading chunk count, ordering, or normalized-content behavior, which
  `tests/rag/ingestion/test_chunk_splitter.py:1500-1607` locks.
- The ingester-side consumption of oversized chunks (`scripts/rag/ingestion/ingester.py`,
  `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`).

## Dependencies
- Depends on an owner decision recorded in `## Implementation Intent` (blocking).
- Downstream: `issues/20261214-215047_ingestrev003_freshness-query-duplication.md` reads stored
  freshness for existing chunks; under option 1 or 2 its inputs change because affected sources get a
  new generation and new chunk rows.
- Not a dependency: the crawl artifact side (`scripts/rag/ingestion/crawl_persister.py`) imposes no
  chunk-size bound and is reviewed by the crawler batch.

## Unresolved Questions
- 不明: is `max_chunk` meant to be the ceiling for every chunk file written, or only for
  text/code-split chunks? The docs read as a global ceiling, the code enforces it per path.
- 不明: is the shipped `md_snippet_max_chars = 600` above `max_chunk = 500` intentional, or a value
  left behind when the conditional validation was written?
- 不明: how many crawled sources in the current `rag-src` set end in `.md`/`.markdown`/`.mdx`, i.e.
  how large the re-ingestion blast radius of option 1 or 2 actually is. Not measured here.

## AI Implementation Instruction
Do not change any code until the option in `## Implementation Intent` is recorded. Keep the change to
`ChunkSplitter.__init__` and `_chunk_markdown_by_heading` plus their tests; do not touch the mixins.
Do not restate constant values or method tables in `docs/`: state the rule and the enforcement point.
Verify with a `.md`-URL source built from the shipped config values, and confirm whether the
generation ids of existing chunk generations change as a result.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004501
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `config/chunk_splitter.toml`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
