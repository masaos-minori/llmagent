# Type guards on model-typed chunk fields are statically unreachable

## Priority
Medium

## Summary
`_is_markdown_source` guards `data.url` and `data.content` with `isinstance(..., str)` checks, but its
parameter is typed `ChunkDocument`, whose `url` and `content` are declared `str`. mypy reports both
guard bodies as unreachable. Remove the dead branches (or make the type express the uncertainty the
guards assume) so the module's defensive code matches the DTO contract it claims to defend.

## Background
The chunk batch audited the defensive paths of `scripts/rag/ingestion/chunk_splitter.py`. The sibling
batch already removed the unreachable defensive paths in the ingester half
(`issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md`); the chunk half has the same
shape in two statements that no existing tool reports, because the repository's mypy configuration does
not enable `warn_unreachable` (`pyproject.toml`, `[tool.mypy]`: `warn_return_any` and
`warn_unused_ignores` only).

## Problem
- Measured 2026-12-15 with `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py`:
  two errors, `chunk_splitter.py:373: error: Statement is unreachable [unreachable]` and
  `chunk_splitter.py:380: error: Statement is unreachable [unreachable]`.
- The statements are the `return False` bodies of `if not isinstance(url, str)` (`:372-373`) and
  `if not isinstance(content, str)` (`:379-380`) inside `_is_markdown_source(self, data: ChunkDocument)`
  (`:365`). `scripts/rag/models_data.py:28-31` declares `url`, `lang`, `content`, and
  `chunking_strategy` as non-default `str`, and `docs/21_rag/rag_04_dto-models-types.md:34-36` states
  the same contract in prose.
- Both inputs reach the function through `read_crawl_json` -> `_crawl_to_chunk_document`
  (`chunk_splitter.py:463-469`, `:56-72`), and `read_crawl_json` (`pipeline_utils.py:177`) validates the
  same fields with `_validate_str` (`pipeline_utils.py:130-146`) before the DTO is constructed. The value
  cannot be a non-`str` by the time the guard runs.
- Repo-wide, the same class of finding is not rare but is unmeasured in CI:
  `uv run mypy --warn-unreachable scripts` reports 22 unreachable statements in 20 files (run
  2026-12-15, 516 source files), of which 2 are in this allocation.
- Dead guards cost more than their lines here: they are the reason the DTO boundary is untrustworthy.
  A reader who sees `isinstance(data.url, str)` in `chunk_splitter.py` has no way to know the DTO
  guarantees it, so the next defensive read of a model field looks like house style.

## Reason for Change
- The guards promise validation they cannot perform, and the code that actually catches a bad value
  lives in the reader (`pipeline_utils.py:130-146` and `read_crawl_json` at `:177`), not in the splitter.
- Unreachable branches hide the real failure surface. If a future DTO change makes `content` nullable,
  mypy would stop flagging these lines and the change would be silent instead of a visible signature
  edit.
- The chunk batch is otherwise about to widen the same function (
  `issues/20261215-004501_chunkrev001_heading-chunk-size-bound.md`), and editing a function whose
  branches are dead is how dead code becomes load-bearing.

## Implementation Intent
Delete the two `isinstance` guards and their `return False` bodies in `_is_markdown_source`, keeping the
extension check, the `md_index_enable` check, and the heading-count check in the same order. Verify with
`--warn-unreachable` that the file reports nothing afterwards. Do not enable `warn_unreachable` in
`pyproject.toml` as part of this issue: 20 files would need work first, and that decision belongs to a
separate review.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_splitter.py` (`:365-384`)
- `tests/rag/ingestion/test_chunk_splitter.py` (`TestIsMarkdownSource`, `:234-266`)

## Required Changes
- Remove `if not isinstance(url, str): return False` (`:372-373`) and `if not isinstance(content, str):
  return False` (`:379-380`), and drop the now-pointless local `url = data.url` / `content = data.content`
  aliases only if they add no readability.
- Confirm `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py` reports no error.
- Leave the sibling guard style in the readers untouched: `pipeline_utils.py` validates `dict` input and
  its presence checks are reachable and required.

## Constraints
- `TestIsMarkdownSource` (`tests/rag/ingestion/test_chunk_splitter.py:234-266`) locks the extension and
  `md_index_enable` behavior; it must pass unchanged, which is the proof the removed branches were dead.
- Do not retype `ChunkDocument` to make the guards reachable: `models_data.py` is imported by the whole
  RAG layer, and the DTO contract (`docs/21_rag/rag_04_dto-models-types.md:34-36`) says these fields are
  non-nullable.
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:135` and
  `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md:72-76` already state the reader validates before
  the DTO exists; no documentation change is needed unless that statement changes.

## Acceptance Criteria
- `chunk_splitter.py` contains no `isinstance` check against a field whose model type is already `str`.
- `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py` exits clean.
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` passes with no expectation edits.

## Testing Expectations
- Regression proof is the unchanged pass of `TestIsMarkdownSource` (`:234-266`) and
  `TestEnglishMarkdownCharacterization` (`:1500`).
- Run `uv run mypy --warn-unreachable scripts/rag/ingestion/chunk_splitter.py` before and after, and
  record both outputs in the change description: 2 errors before, 0 after.

## Documentation Impact
- None required. If a doc currently describes the splitter as re-checking types the reader guarantees,
  that sentence should be removed rather than restated, per `skills/DESIGN.md` "Docs content policy -
  remove".

## Out of Scope
- Enabling `warn_unreachable` in `pyproject.toml`, and the 20 other files it would report.
- The unreachable defensive paths in the ingester half, already filed as
  `issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md`.
- The `assert outcome.reason is not None` invariant at `chunk_splitter.py:271`, which is a reachable
  cross-function invariant, not a type guard.

## Dependencies
- Related: `issues/20261215-004505_chunkrev005_chunk-document-carrier.md` (why the DTO types are read
  inconsistently here) and `issues/20261215-004501_chunkrev001_heading-chunk-size-bound.md` (same
  function, size rule).

## Unresolved Questions
- 不明: whether the maintainers want `--warn-unreachable` enabled for `scripts/` at all. The 22 current
  findings are untriaged, and the flag is currently only a manual measurement.

## AI Implementation Instruction
Delete two guards and their bodies only, then prove the file is clean under `--warn-unreachable`. Do not
edit `scripts/rag/models_data.py`, `pipeline_utils.py`, or `pyproject.toml`.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004506
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`
