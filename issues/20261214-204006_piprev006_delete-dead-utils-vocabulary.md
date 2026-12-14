# rag/utils.py declares five structured-log keys that no logger uses and a cosine helper that only tests and docs reference

## Priority
Low

## Summary
`scripts/rag/utils.py` declares `LOG_KEY_URL`, `LOG_KEY_DOC_ID`, `LOG_KEY_CHUNK_ID`, `LOG_KEY_SOURCE_TYPE`, and `LOG_KEY_STAGE_NAME` (`:21-26`) under the comment "Structured log field keys for RAG lifecycle tracing", and no file in `scripts/` or `tests/` references any of them: every RAG log call in the package passes positional arguments to `%`-format strings instead. `cosine_sim` (`:77-85`) has no consumer in `scripts/`, is exercised by 7 test assertions in `tests/rag/test_rag_repository.py`, and is described as a live shared helper by two documentation pages. The module's live helpers (`sanitize_document`, `sanitize_field`, `sanitize_document_full`, `normalize_unicode`, `floats_to_blob`, `validate_url`, `RAG_BLOCK_START`/`RAG_BLOCK_END`, `MIN_TEXT_LENGTH_FOR_DETECTION`) sit beside them, so the module's surface mixes an unimplemented logging convention with implemented ones.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Declarations (`scripts/rag/utils.py`):
- `:19` `MIN_TEXT_LENGTH_FOR_DETECTION = 100` - live, 5 references in `scripts/`.
- `:21-26` the five `LOG_KEY_*` string constants. `rg -n "LOG_KEY_" scripts tests` returns exactly the five declaration lines and nothing else: 0 consumers in production and 0 in tests.
- `:56-57` `RAG_BLOCK_START` / `RAG_BLOCK_END` - live, consumed by `scripts/rag/pipeline_refiner.py:13`, `scripts/rag/stages/augment.py:17-18`, and `_MARKER_PATTERN` (`:63-70`).
- `:77-85` `cosine_sim` - `rg -n "cosine_sim" scripts` returns only the definition. `tests/rag/test_rag_repository.py:23` imports it and `:268-306` exercises it (7 assertions: identical, orthogonal, opposite, zero-magnitude, empty-pair cases).

What RAG logging actually looks like:
- `scripts/rag/repository.py` logs with `%`-format positional arguments (`:196-214` for the FTS leg, `:322-328` for `deduplicate_chunks`), not with named structured keys.
- `scripts/rag/stage_lifecycle.py:99` logs `"Stage %s failed: %s"`, `:156-161` logs `"Pipeline degraded stages: %s"`.
- `scripts/rag/stages/search.py:24` uses `Logger(__name__, "/opt/llm/logs/search.log")` from `shared.logger`, again with `%`-format calls.
- No module in `scripts/rag/` builds a dict of log fields, so no key-name constant has a consumer to be passed to.

Documentation state:
- `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:34` "- `cosine_sim()` returns cosine similarity and returns `0.0` when either vector has zero magnitude." under the "Vectors" heading of the shared-utilities inventory.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:54` "`cosine_sim` is not a repository method; it is a shared helper in `rag.utils` - see [rag_02_09...]", i.e. the query-pipeline page points at the helper because the repository layer does not own it.
- No page under `docs/` mentions `LOG_KEY_` or a structured RAG log-field convention.

Dependency coupling: `import math` (`scripts/rag/utils.py:9`) is used only inside `cosine_sim` (`:80-81`); `rg -n "math\." scripts/rag/utils.py` returns those two lines and nothing else, so deleting the helper makes the import an F401 violation.

Module size: `scripts/rag/utils.py` is 7822 B, above the 2 KB consolidation line `piprev013` works on, and it is the shared helper layer that `scripts/rag/llm_prompts.py` and `scripts/rag/llm_client.py` already import from (`scripts/rag/llm_client.py:56`).

## Problem
- The five `LOG_KEY_*` constants assert a logging convention ("Structured log field keys for RAG lifecycle tracing") that the package does not implement anywhere, so a maintainer adding a log line has two conventions to choose between and the constants are the one that no existing call follows.
- `cosine_sim` is documented as part of the shared helper inventory and tested as if it were pipeline behavior, but nothing in the retrieval path computes cosine similarity: distance comes from `sqlite-vec` (`ORDER BY cv.distance`, `scripts/rag/repository.py:118-126`) and ranking comes from BM25 and RRF (`scripts/rag/repository.py:128-140`, `:219-249`).
- The test suite is the only reason `cosine_sim` stays green: `tests/rag/test_rag_repository.py:268-306` sits in a repository test file even though `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:54` states the helper is not a repository concern, so the test's location contradicts the docs.
- Unused names in the module that every other rag module imports raise the review cost of that module: a reader of `rag/utils.py` must classify 13 module-level names to find the 8 that matter.

## Reason for Change
- Dead code removal and comment accuracy: a comment claiming a convention that no call site follows is misleading in a way that a bare constant is not.
- Documentation accuracy: two pages present a helper as part of the shared surface while no production path uses it.
- Module clarity: `rag/utils.py` is the lowest shared layer of the rag package, so its unused surface is the most visible place to remove it.

## Implementation Intent
Two decisions, independent of each other.

1. `LOG_KEY_*` (`scripts/rag/utils.py:21-26`) - delete, unless the owner declares the structured-logging convention as planned work.
   - Delete the five constants and their comment block (`:21-26`).
   - If the owner instead wants the convention, the change is the opposite: convert the existing RAG log calls to keyword-formatted logging with those keys in the same commit, which touches `scripts/rag/repository.py`, `scripts/rag/stage_lifecycle.py`, and `scripts/rag/stages/search.py` and is outside this issue's Low priority.

2. `cosine_sim` (`scripts/rag/utils.py:77-85`) - owner decision:
   - Option A (delete, recommended): delete `cosine_sim` and the now-unused `import math` (`:9`), delete the `TestCosineSim` block (`tests/rag/test_rag_repository.py:268-306`) and its import (`:23`), and remove the two documentation entries (`docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:34`, `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:54`). Add a `not hasattr(rag.utils, "cosine_sim")` guard test in the style of `tests/agent/test_rag_get_cfg.py:161-165`.
   - Option B (keep as a declared utility): keep the helper and record in `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` which future path is expected to use it, and move `TestCosineSim` out of `tests/rag/test_rag_repository.py` into `tests/rag/test_rag_utils.py` so the test file matches the owning module the docs name.

Do not half-do Option B: keeping the helper while leaving its tests in the repository test file keeps the contradiction the review reported.

## Target Files or Areas
- `scripts/rag/utils.py` (`:9`, `:21-26`, `:77-85`)
- `tests/rag/test_rag_repository.py` (`:23`, `:268-306`)
- `tests/rag/test_rag_utils.py` (Option B relocation target, and the new guard-test location under Option A)
- `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` (`:28-36`)
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` (`:54`)
- `scripts/rag/repository.py` (`:196-214`, `:322-328`), `scripts/rag/stage_lifecycle.py` (`:99`, `:156-161`), `scripts/rag/stages/search.py` (`:24`) - read-only evidence for the logging convention, touched only if the owner chooses to implement it

## Required Changes
- Deleting `cosine_sim` must delete `import math` in the same commit, otherwise `uv run ruff check .` reports F401 unused import (`scripts/rag/utils.py:9`).
- Removing the `TestCosineSim` assertions requires a replacement guard assertion, so the removal is recorded rather than just lost (repository convention: `tests/agent/test_rag_get_cfg.py:161-165`, `tests/audit_store/test_removed_audit_names.py`).
- The docs edits must be in the same commit as the code deletion: `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` is an inventory page, and leaving an inventory entry for a deleted helper recreates exactly the drift this issue reports.
- `scripts/rag/utils.py`'s module docstring (`:2-6`) lists the module's consumers as the ingestion pipeline; if `rag/utils.py` also serves the query layer (it does - `scripts/rag/llm_client.py:56` and `scripts/rag/stages/augment.py` import it), correct that docstring while editing this module. That correction is part of `piprev014`'s stale-docstring set, and the two must not conflict: `piprev014` owns the wording.

## Constraints
- Do not change `MIN_TEXT_LENGTH_FOR_DETECTION`, `_INJECTION_PATTERNS`, `_MARKER_PATTERN`, `_MARKER_CATEGORY`, `RAG_BLOCK_START`, `RAG_BLOCK_END`, or any sanitizer behavior (`scripts/rag/utils.py:19-135`); the injection-control values are settled by the existing record and `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:64`.
- Do not change `floats_to_blob`'s validation contract or its `struct.error` re-raise (`scripts/rag/utils.py:151-170`), which `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:35` documents.
- Do not change `normalize_unicode`'s NFKC behavior (`:137-148`), which ingestion depends on (`6` references in `scripts/`).
- Do not introduce a structured-logging framework in this issue; if the convention is wanted, it is a separate change with its own docs page.
- Keep the `rag must not import from agent or mcp_servers` contract intact (`PYTHONPATH=scripts uv run lint-imports`).

## Acceptance Criteria
- `rg -n "LOG_KEY_" scripts tests docs` returns no match.
- After Option A, `rg -n "cosine_sim" scripts tests docs` returns no match; after Option B, `rg -n "cosine_sim" tests/rag/test_rag_repository.py` returns no match while `tests/rag/test_rag_utils.py` holds the assertions.
- `uv run ruff check .` reports no F401 for `scripts/rag/utils.py` after the deletion, with no new suppression added.
- `uv run pytest tests/rag -q`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green, and `uv run python tools/check_docstrings.py` reports no new baseline entry (`tools/check_docstrings_baseline.txt:236` is the file-level row for `rag/utils.py` and stays).

## Testing Expectations
- Record the `TestCosineSim` assertion list before deletion so the removed coverage is visible in the commit message; 7 assertions currently pin the zero-magnitude and empty-vector edge cases.
- Add one guard test asserting the name is absent from `rag.utils` (`hasattr` form), named for the removal, matching `tests/audit_store/test_removed_audit_names.py` and `tests/agent/test_rag_get_cfg.py:161-165`.
- Under Option B, verify the moved assertions still pass unchanged (`uv run pytest tests/rag/test_rag_utils.py -q`) before deleting them from `tests/rag/test_rag_repository.py`, so coverage never drops to zero between the two edits.
- Impact set: `uv run pytest tests/rag/test_rag_utils.py tests/rag/test_rag_repository.py tests/rag/test_rag_stages.py -q`.

## Documentation Impact
- `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:28-36`: remove the `cosine_sim()` bullet (Option A) or state its intended consumer (Option B), and correct the module-consumer sentence so it names both ingestion and query-time importers.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:54`: remove the cross-reference (Option A) or restate it after the tests move (Option B). Coordinate with `piprev005`, which edits the same page at `:42`.
- Applies under the `docs/00_index.md` task-scope mapping for the `docs/21_rag/rag_02_09` and `rag_03_06` pages.

## Out of Scope
- The unconsumed module-level retrieval functions in `scripts/rag/repository.py` (`piprev005`).
- Implementing structured RAG logging with these keys, which is a feature decision the review does not make.
- The shared-renderer extraction that also touches `rag/utils.py` (`piprev002`).
- `rag/utils.py` module docstring wording (`piprev014`).

## Dependencies
- `piprev002` may add a chunk-rendering helper to `scripts/rag/utils.py` ("Place it in `scripts/rag/utils.py`, where the sanitizers already live"); land either order, but if `piprev002` lands first, re-verify this issue's line numbers (`:21-26`, `:77-85`) before editing.
- `piprev005` and this issue both edit `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` (`:42` and `:54`); land them as separate commits, in either order, and re-verify line numbers for the second.
- `piprev013` does not merge `scripts/rag/utils.py` (7822 B, above the consolidation line), so no coupling there.

## Unresolved Questions
- Whether the `LOG_KEY_*` constants are the start of a planned structured-logging convention for RAG lifecycle tracing or an abandoned one: `不明`. No `docs/` page, ADR, or config key describes a RAG log-field schema; `docs/21_rag/rag_05_03-logging.md` documents log files and levels, not field keys.
- Whether `cosine_sim` is retained for offline evaluation tooling (for example comparing stored embeddings) that lives outside `scripts/`: `不明`. No tool under `tools/` imports it either.
- Whether the owner prefers Option A's guard test in `tests/rag/` or in `tests/tools/` style: `不明`; both conventions exist in this repository.

## AI Implementation Instruction
Delete the five `LOG_KEY_*` constants first - they have zero consumers and zero documentation, so the change is verifiable by a single `rg` run. Then handle `cosine_sim` only after the owner picks an option; under Option A, delete the helper, the `import math` line, the `TestCosineSim` class, its import in `tests/rag/test_rag_repository.py:23`, and the two docs entries in one commit, and add the `hasattr` guard in the same commit. Run `uv run ruff check .` immediately after the helper deletion, because the unused-import failure is the expected first error. Do not add any `# noqa` suppression, and do not touch the sanitizer block (`scripts/rag/utils.py:19-135`) in the same commit.

## Traceability
- Finding: unimplemented logging-key vocabulary and a documented-but-unconsumed vector helper in the rag shared-utils layer.
- Evidence: `scripts/rag/utils.py:2-6,9,19-26,77-85`; `scripts/rag/repository.py:118-126,128-140,196-214,219-249,322-328`; `scripts/rag/stage_lifecycle.py:99,156-161`; `scripts/rag/stages/search.py:24`; `scripts/rag/llm_client.py:56`; `tests/rag/test_rag_repository.py:23,268-306`; `tests/agent/test_rag_get_cfg.py:161-165`; `tools/check_docstrings_baseline.txt:236`; `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:28-36`; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:54`.
- Related done work: `ragrev00x` RAG review batch, `ragcrv006`, `refactor_005`, `refactor_006`.
- Related open issues: `piprev002`, `piprev005`, `piprev013`, `piprev014`.
