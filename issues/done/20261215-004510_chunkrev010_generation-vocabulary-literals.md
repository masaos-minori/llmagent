# Generation file names and the retire-all sentinel are spelled as literals in the splitter

## Priority
Medium

## Summary
`pipeline_utils.py` owns the chunk-generation file naming rules (`chunk_file_name`, `manifest_path`,
`pointer_path`, `_MANIFEST_SUFFIX`, `_POINTER_SUFFIX`), yet `chunk_splitter.py` re-derives those names as
string literals in five places, and `pipeline_utils.py` itself has a sixth. The temp-file suffix `.tmp` has
no name at all. The "retire every generation" case is expressed by passing `keep=""` to
`cleanup_other_generations`, which works only because that function's regex requires 16 hex characters.

## Background
The generation layout is the mechanism the whole chunk lifecycle depends on: files
`{stem}-{generation_id}-{idx:04d}.json`, manifest `{stem}-{generation_id}.manifest`, pointer
`{stem}.active` (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33`). The builders live in
`pipeline_utils.py`: `_MANIFEST_SUFFIX = ".manifest"` (`:40`), `_POINTER_SUFFIX = ".active"` (`:41`),
`chunk_file_name` (`:360-362`), `manifest_path` (`:365-367`), `pointer_path` (`:370-372`). The splitter
imports all three builders (`chunk_splitter.py:39-51`) and uses them in `_write_chunk_files`
(`:533`, `:545-550`). The crawler half already models this correctly: `_crawl_envelope`
(`crawl_persister.py:29-43`) writes the envelope from `ENVELOPE_SCHEMA_VERSION`, `ARTIFACT_TYPE_CRAWL`,
and `CREATED_BY_BY_TYPE`.

## Problem
- The temp suffix is a literal in six places, with no constant: `chunk_splitter.py:349-351`
  (`f"{stem}-*.json.tmp"`, `f"{stem}-*.manifest.tmp"`, `f"{stem}.active.tmp"`), `chunk_splitter.py:546`
  (`manifest_final.name + ".tmp"`), `chunk_splitter.py:550` (`final_path.name + ".tmp"`), and
  `pipeline_utils.py:452` in `write_pointer` (`final.name + ".tmp"`).
- The three cleanup globs (`chunk_splitter.py:349-351`) hard-code all three artifact name shapes a second
  time, inside a module that already owns their builders. A rename of the manifest suffix
  (`pipeline_utils.py:40`) would leave the cleanup globs matching nothing, and the leftover-cleanup
  contract ("a crash in a previous run never leaves temp files", `:340-343`) would silently stop working:
  the glob simply finds no files and returns.
- `write_pointer` composes its temp name from `pointer_path(...).name + ".tmp"` while
  `_cleanup_leftover_temp_files` composes the same file as `f"{stem}.active.tmp"`. The two agree only
  because `_POINTER_SUFFIX` is currently `".active"` in both readings.
- `cleanup_other_generations(self._chunk_dir, stem, "")` (`chunk_splitter.py:534`) is the empty-rebuild
  path: retire the previous generation so its chunks are not ingested. The function expresses the
  exclusion as `match["gen"] == keep` (`pipeline_utils.py:476`), and its pattern requires
  `[0-9a-f]{16}` (`:470-471`), so the empty string matches no generation and everything is deleted. The
  "delete everything" intent is therefore an emergent property of a regex, not a named case.
- No test calls `cleanup_other_generations` directly (`rg -n cleanup_other_generations tests` returns
  nothing), so neither the retire-all behavior nor the globs are pinned at the function boundary.

## Reason for Change
- Name construction that exists in two modules is the failure mode the generation design is meant to
  avoid: the splitter's recovery path (leftover cleanup) is exactly the code that must keep agreeing with
  the writer.
- The sentinel is a readability trap. `keep=""` reads as "keep the empty generation", and its correct
  meaning depends on a regex three statements away in another module. The empty-rebuild rule is
  documented behavior (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33`: "a forced run that
  produces no chunks retires the previous generation"), so the code should state it.
- This batch also adds envelope vocabulary constants to the same payload writer
  (`issues/20261215-004502_chunkrev002_chunk-envelope-literals.md`); landing that first leaves the naming
  literals as the last hand-written vocabulary in `_write_chunk_files`.

## Implementation Intent
Two small changes, both inside the existing ownership boundary:
1. Name the temp suffix once in `pipeline_utils.py` (for example `TEMP_SUFFIX = ".tmp"`) and provide the
   lookup the splitter needs for recovery - a `temp_file_patterns(chunk_dir, stem)` or
   `iter_leftover_temp_files(chunk_dir, stem)` helper that composes the three patterns from
   `chunk_file_name`/`manifest_path`/`pointer_path`. The splitter then deletes what the helper returns and
   contains no file-name literal of its own.
2. Make retire-all an explicit case of `cleanup_other_generations`: either `keep: str | None = None`
   meaning "remove every generation" with the call sites passing `None`, or a separate
   `retire_generation(chunk_dir, stem)` that deletes the pointer and all generation files. Prefer the
   keyword argument if the owner wants one function; the second option is clearer but adds a public name.
Do not move `chunk_file_name`, `manifest_path`, or `pointer_path` out of `pipeline_utils.py`: they are
already the single owners and the crawl half uses them too.

## Target Files or Areas
- `scripts/rag/ingestion/pipeline_utils.py` (`:40-41`, `:360-372`, `:449-459` `write_pointer`, `:461-483`
  `cleanup_other_generations`)
- `scripts/rag/ingestion/chunk_splitter.py` (`:339-358` `_cleanup_leftover_temp_files`, `:529-535`
  empty-rebuild branch, `:545-550` temp names)
- `tests/rag/ingestion/test_generation_lifecycle.py`, `tests/rag/ingestion/test_chunk_splitter.py`
  (`TestGenerationScopedLayout` `:2080`)

## Required Changes
- Remove the `.tmp` literals from `chunk_splitter.py:349-351`, `:546`, `:550`, and
  `pipeline_utils.py:452`, replacing them with one named suffix and the naming builders.
- Replace the hand-written glob trio in `_cleanup_leftover_temp_files` with a helper that derives the
  leftover names from the same builders that produce the final names.
- Replace `keep=""` (`chunk_splitter.py:534`) with an explicit retire-all call or keyword.
- Add a test that a leftover temp file created by the writer is found and removed by the cleanup path.

## Constraints
- The names on disk must not change: `chunk_file_name`, `manifest_path`, and `pointer_path` output feed
  `validate_generation` (`pipeline_utils.py:399-435`), `select_active_chunk_files` (`:486-505`), the
  pointer, and the ingester's file selection. A renamed artifact replaces active generations and
  re-ingests documents.
- `cleanup_other_generations` must keep removing *only* generation-scoped names: the pattern at
  `pipeline_utils.py:469-471` deliberately does not match unrelated files in `rag-src/chunk/`.
- The publish order contract (`publish_chunk_files`, `chunk_splitter.py:581-593`: descending index,
  `-0000` last) is unaffected and must not be touched.
- No behavior change to the empty-rebuild path: it must still unlink the pointer
  (`chunk_splitter.py:533`) and return 0.

## Acceptance Criteria
- `rg -n '"\.tmp"|\.tmp"' scripts/rag/ingestion/chunk_splitter.py` returns nothing, and `.tmp` appears in
  exactly one named constant in `scripts/rag/ingestion/`.
- No file-name shape for a chunk artifact is composed in `chunk_splitter.py` outside the imported
  builders.
- The retire-all case is expressed by a name or a keyword, not by an empty string.
- `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, and
  `uv run python tools/check_contract_drift.py` stay green.

## Testing Expectations
- Add one test in `tests/rag/ingestion/test_generation_lifecycle.py`: write a temp chunk, manifest, and
  pointer the way `_write_chunk_files` does, interrupt before publication, run the cleanup, and assert all
  three are gone and no final file was removed.
- Add one direct test of the retire-all case: two generations on disk, one active pointer, retire-all
  removes both generations and the helper leaves unrelated files alone.
- Keep `TestGenerationScopedLayout` (`tests/rag/ingestion/test_chunk_splitter.py:2080`) and
  `tests/rag/ingestion/test_generation_lifecycle.py` unchanged as the on-disk-name regression net.

## Documentation Impact
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md:71` lists the generation helpers; if a new helper or
  keyword is added, name it there in the same sentence style without describing its implementation.
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33` already states the retire rule; no change
  is needed unless the wording "retires the previous generation" becomes inaccurate.

## Out of Scope
- Envelope value literals: `issues/20261215-004502_chunkrev002_chunk-envelope-literals.md`.
- The skip-path re-parse and the already-active identifier:
  `issues/20261215-004508_chunkrev008_skip-path-reparse.md`.
- The crawl-side artifact names (`crawl_persister.py`), which the crawler batch reviews and which already
  use the shared constants.
- Changing the generation naming scheme itself (the `{stem}-{id}-{idx}` layout is documented behavior).

## Dependencies
- Order: `issues/20261215-004502_chunkrev002_chunk-envelope-literals.md` should land first, so
  `_write_chunk_files` is edited once.
- Related: `issues/20261215-004508_chunkrev008_skip-path-reparse.md` (the same generation identity read
  through `read_pointer` and `pointer_path`).

## Unresolved Questions
- 不明: whether the owner prefers `keep: str | None = None` on the existing function or a separate named
  retire helper. Both remove the empty-string sentinel; the first keeps one public name.
- 不明: whether the leftover-cleanup contract is considered a public guarantee operators rely on after a
  crash, or a best-effort convenience. That decides whether its tests belong in
  `test_generation_lifecycle.py` or in the splitter's own tests.

## AI Implementation Instruction
Add one constant and one helper, and replace six literals plus one sentinel. Do not change any name that
is written to disk, and do not add a new module.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004510
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_generation_lifecycle.py`, `tests/rag/ingestion/test_chunk_splitter.py`
