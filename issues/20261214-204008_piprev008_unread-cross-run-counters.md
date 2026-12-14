# Four cross-run search counters in rag/pipeline.py and rag/stage_lifecycle.py are written on every request and read by no production code

## Priority
Medium

## Summary
`RagPipeline` and `RagPipelineStageLifecycle` each declare a pair of cumulative search-failure counters - `stat_search_embed_failed` and `stat_search_fts_errors` (`scripts/rag/pipeline.py:111-112`, `scripts/rag/stage_lifecycle.py:53-54`) - and accumulate them on every run (`scripts/rag/pipeline.py:170-171`, `scripts/rag/stage_lifecycle.py:152-153`). Nothing in `scripts/` ever reads them: they appear in no diagnostics payload, no log line, no HTTP or MCP response, and no reset path. The only readers in the repository are two test files, and one of them exists to assert that the counters are absent from the diagnostics output (`tests/rag/test_diagnostics.py:259-262`). The lifecycle-level pair is additionally unreachable as a counter, because a new lifecycle object is built inside every `RagPipeline.run()` (`scripts/rag/pipeline.py:156-161`), so its `+=` always adds to a freshly-zeroed field. The same numbers already exist in a place that is read: `SearchDiagnostics.embed_failed` and `.fts_errors`, exposed through `PipelineDiagnostics.to_dict()` (`scripts/rag/diagnostics.py:32-70`). This issue asks the owner to either delete the counters or make them real observability, and records the stale diagnostics binding the dead accessors hide.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Declarations and writes:
- `scripts/rag/pipeline.py:110-112` - comment "Cumulative search failure counters across all run() calls on this instance", then `self.stat_search_embed_failed: int = 0` and `self.stat_search_fts_errors: int = 0`.
- `scripts/rag/pipeline.py:169-171` - inside `run()`, after copying the lifecycle's diagnostics: `self.stat_search_embed_failed += lifecycle.stat_search_embed_failed` and the `fts_errors` sibling.
- `scripts/rag/stage_lifecycle.py:53-54` - the same two fields initialized to `0` in `__init__`.
- `scripts/rag/stage_lifecycle.py:150-153` - comment "Save search diagnostics and accumulate cumulative counters", then `self.stat_search_embed_failed += ctx.search_diagnostics.embed_failed` and the sibling.
- `rg -n "stat_search_embed_failed|stat_search_fts_errors" scripts tests` returns 16 matches: 4 declarations, 4 accumulation writes, 4 test reads in `tests/rag/test_stage_lifecycle.py:168,169,173,174`, and 4 assertions in `tests/rag/test_diagnostics.py:251,259,260,261,262`. Zero production reads.

The lifecycle-level accumulation cannot accumulate:
- `scripts/rag/pipeline.py:156-161` constructs a new `RagPipelineStageLifecycle` on every `run()` call, so `stage_lifecycle.py:152-153` executes exactly once per object, adding a per-run value to a field that was zeroed in the same object's `__init__`. The comment at `:150` ("accumulate cumulative counters") therefore describes behavior the object lifetime makes impossible.
- The pipeline-level pair does accumulate, because the only production holder keeps one pipeline instance for the whole process: `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:92` declares `self._pipeline`, `:115` builds it once in `start()`, `:133-137` (`_pipeline_or_raise`) returns it, and every request path reuses it (`:174`, `:207`, `:236`). So in the rag-pipeline MCP server these two integers grow for the process lifetime with no reader and no reset.

The counters are deliberately excluded from the diagnostics payload:
- `PipelineDiagnostics.to_dict()` (`scripts/rag/diagnostics.py:32-70`) returns `stage_results`, `timings`, `fetch_result`, `fusion_mode`, `fallback_count`, `fallback_reasons`, and the `search_diagnostics` sub-dict; the counters are not inputs to `PipelineDiagnostics` at all (`scripts/rag/diagnostics.py:24-28`).
- `RagPipeline.get_diagnostics()` (`scripts/rag/pipeline.py:269-285`) builds that payload from `last_*` fields only.
- `tests/rag/test_diagnostics.py:251-262` is an explicit regression test that the two names do not appear in the diagnostics dict or in its `search_diagnostics` sub-dict, so the exclusion is intentional and enforced.
- No stats route exists to read them: `rg -n "stats" scripts/mcp_servers/rag_pipeline/*.py` returns only `rag_pipeline_security.py:36`, a comment about `os.stat` on `sqlite_vec_so`.

The live equivalent already exists:
- `SearchDiagnostics` (`scripts/rag/models_result.py:85-124`) carries `embed_failed`, `embed_ok`, `vector_errors`, `fts_errors`, `degraded`, and `to_dict()`; `SearchStage` fills it per query (`scripts/rag/stages/search.py`), and `ctx.search_diagnostics` is the per-run object the lifecycle saves at `scripts/rag/stage_lifecycle.py:151`.
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` documents the diagnostics payload as the observability surface; no `docs/` page mentions the `stat_*` counters (`rg -n "cumulative|stat_search" docs/21_rag docs/22_mcp` returns one unrelated match at `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:128` about `/mcp` serialization statistics).

Adjacent dead plumbing the counters hide (same ownership question, `scripts/rag/augment.py`):
- `AugmentRefiner.search_diagnostics` getter and setter (`scripts/rag/augment.py:74-80`) have no production reader or writer: production supplies diagnostics only through the constructor (`scripts/rag/pipeline.py:135` in `__init__`, and `:276` when building the diagnostics payload), and `reset_request_state()` (`scripts/rag/augment.py:63-71`, called at `scripts/rag/pipeline.py:217`) replaces `_search_diagnostics` with a fresh object. The only reads and writes of the accessor are in tests (`tests/rag/test_augment_refiner.py:101-104`, `tests/rag/test_augment_integration.py:94`).
- Because the accessor is unread, a stale binding is invisible: `scripts/rag/pipeline.py:135` passes the constructor-time `self.last_search_diagnostics` object into the refiner at construction, `run()` then rebinds `self.last_search_diagnostics` to the lifecycle's object (`:169`), and the refiner keeps the initial empty object for its lifetime. No code observes the difference today.
- `AugmentRefiner.last_stage_results` getter is live (`scripts/rag/pipeline.py:250-252` reads it) but its setter (`scripts/rag/augment.py:58-60`) has no production assignment; `reset_request_state()` writes the private field directly (`scripts/rag/augment.py:71`).

Test-only growth assertion:
- `tests/rag/test_stage_lifecycle.py:168-174` snapshots the lifecycle counters before a run and asserts `>=` afterwards, which passes whether or not the field is ever read by anything, and would still pass if the accumulation were deleted and the field kept as a constant zero.

## Problem
- Two integers grow for the lifetime of a long-lived server process (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:115` holds one pipeline) while nothing reports them: an operator diagnosing repeated embedding failures cannot see them, and a maintainer adding observability has two candidate sources and no documented one.
- The lifecycle-level pair is a false abstraction: the comment at `scripts/rag/stage_lifecycle.py:150` claims accumulation, the object lifetime (`scripts/rag/pipeline.py:156-161`) makes it impossible, so the code teaches the next reader a per-run value is cross-run state.
- The duplication is not harmless: `SearchDiagnostics.embed_failed`/`fts_errors` (read, serialized, documented) and `stat_search_embed_failed`/`stat_search_fts_errors` (never read) hold the same two numbers with different lifetimes and different names, so a reader must learn which one is authoritative.
- `tests/rag/test_diagnostics.py:259-262` proves the counters were considered for the payload and rejected, yet the fields and the accumulation were kept: the repository now enforces that a field nothing reads stays invisible.
- The dead `AugmentRefiner.search_diagnostics` accessor (`scripts/rag/augment.py:74-80`) conceals a stale-object binding between `scripts/rag/pipeline.py:135` and `:169`; the bug class is only latent because the accessor is unread.

## Reason for Change
- Observability honesty: state that no reader can reach is not observability, and the same numbers are already reachable through `SearchDiagnostics`.
- Comment accuracy: "accumulate cumulative counters" and "Cumulative search failure counters across all run() calls" describe intent that the object lifetimes do not deliver.
- Latent-bug prevention: removing the unread accessor forces the stale binding at `scripts/rag/pipeline.py:135` / `:169` to be resolved explicitly rather than hidden.

## Implementation Intent
Owner decision first, then one of two shapes. Both shapes remove the lifecycle-level pair, because its accumulation is unreachable.

1. Option A - delete the counters (review recommendation):
   - Delete `scripts/rag/pipeline.py:110-112` (both fields and the comment) and the two writes at `:170-171`.
   - Delete `scripts/rag/stage_lifecycle.py:53-54` and the writes at `:152-153`, keeping the diagnostics save at `:151`.
   - Delete the growth assertions at `tests/rag/test_stage_lifecycle.py:168-174` and convert `tests/rag/test_diagnostics.py:251-262` into a reintroduction guard: keep the assertion that the names are absent from the payload and add `not hasattr(rag.pipeline, ...)`-style module-level assertions in the repository's removal-test convention (`tests/agent/test_rag_get_cfg.py:161-165`, `tests/audit_store/test_removed_audit_names.py`).
   - Keep `SearchDiagnostics` as the single source for these counts and state that in `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`.
2. Option B - make them real:
   - Add the two values to the diagnostics payload (`scripts/rag/diagnostics.py:24-28` inputs, `:59-70` output) as `cumulative_embed_failed` and `cumulative_fts_errors`, delete the exclusion test at `tests/rag/test_diagnostics.py:251-262`, and add a `reset_counters()` method on `RagPipeline` so a long-lived server can zero them.
   - Document the new keys in `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`, including that they are process-cumulative rather than per-run.
3. Independent of A or B, resolve the refiner diagnostics plumbing:
   - Either delete `AugmentRefiner.search_diagnostics` getter and setter (`scripts/rag/augment.py:74-80`) and pass diagnostics per call, or rebind it on every run from `RagPipeline` (`scripts/rag/pipeline.py:169` region) so the refiner never holds the constructor-time object. Option "delete the accessor pair and keep the constructor argument" is the smaller change and matches the fact that production never writes it.
   - Do not delete `AugmentRefiner.last_stage_results`'s setter without first checking whether `RagPipeline.augment()` should use it instead of reading and concatenating (`scripts/rag/pipeline.py:250-252`).

Option A and Option B must not be mixed: leaving the fields while not adding them to the payload re-creates the current state the review reports.

## Target Files or Areas
- `scripts/rag/pipeline.py` (`:110-112`, `:165-177`, `:269-285`)
- `scripts/rag/stage_lifecycle.py` (`:49-54`, `:150-153`)
- `scripts/rag/augment.py` (`:42-48`, `:58-60`, `:63-71`, `:74-80`)
- `scripts/rag/diagnostics.py` (`:24-28`, `:32-70`) only under Option B
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` (`:92`, `:115`, `:133-137`, `:174`, `:207`, `:236`) - read-only evidence for pipeline lifetime; touched only if Option B adds a reset call
- `tests/rag/test_stage_lifecycle.py` (`:168-174`), `tests/rag/test_diagnostics.py` (`:251-262`), `tests/rag/test_augment_refiner.py` (`:94-104`), `tests/rag/test_augment_integration.py` (`:87-94`)
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`

## Required Changes
- Under Option A, `tests/rag/test_diagnostics.py:251-262` must not simply be deleted: its assertion that the names are absent from the payload is the record of the decision, so convert it into a guard that names the removed attributes.
- Under Option B, the payload keys must be added in the same commit as the docs entry for them; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` is the page that lists the diagnostics keys, and an undocumented payload key is the drift this issue reports in reverse.
- Removing the lifecycle fields must keep `scripts/rag/stage_lifecycle.py:151` (`self.last_search_diagnostics = ctx.search_diagnostics`) intact, because `scripts/rag/pipeline.py:169` and `scripts/rag/diagnostics.py` depend on it.
- If the `AugmentRefiner` accessor pair is deleted, the two tests that exercise it (`tests/rag/test_augment_refiner.py:101-104`, `tests/rag/test_augment_integration.py:94`) must be re-pointed at the constructor path or removed alongside a guard assertion - coverage may not silently drop.
- `scripts/rag/pipeline.py:135` and `:276` both pass `self.last_search_diagnostics`; after any change here, re-verify that `get_diagnostics()` before a run still returns zero values, which `scripts/rag/pipeline.py:269-273` documents as safe behavior.

## Constraints
- Do not change `SearchDiagnostics`'s fields, its `to_dict()` shape, or the per-leg counting in `scripts/rag/stages/search.py`: the per-leg diagnostics design is settled by `issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md`.
- Do not add a process-wide registry, singleton, or metrics module for these counters; the owner decision is delete or expose, not a new layer.
- Do not change `reset_request_state()`'s "assigns fresh objects rather than clearing in place" contract (`scripts/rag/augment.py:63-71`), which exists so a previously handed-out list is not mutated.
- Do not touch `PipelineOutcome` derivation (`scripts/rag/pipeline.py:172-176`, `:253-256`) in the same commit; outcome derivation reads `last_*` fields, not the counters.
- Keep the `rag must not import from agent or mcp_servers` contract intact (`PYTHONPATH=scripts uv run lint-imports`).
- The memory-side equivalent problem (a `/stats`-style counter with no implementation) is already reported in `issues/20261214-192205_memrev005_address-stats-memory-counters.md`; do not restate it here.

## Acceptance Criteria
- After Option A: `rg -n "stat_search_embed_failed|stat_search_fts_errors" scripts` returns no match, and `rg -n "stat_search" tests` returns only guard assertions.
- After Option B: both values appear in `RagPipeline.get_diagnostics()` output, a reset path exists, a test proves the reset works, and `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` documents the keys and their cumulative scope.
- In either option: `rg -n "\.search_diagnostics" scripts/rag/augment.py scripts/rag/pipeline.py` shows no unread accessor pair - either the accessor is gone, or `RagPipeline` rebinds it every run.
- `uv run pytest tests/rag -q`, `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/check_module_size.py` stay green.

## Testing Expectations
- Before changing anything, capture the baseline: call `RagPipeline.get_diagnostics()` twice in one test and confirm the payload is identical apart from per-run fields, which demonstrates the counters are outside the observable surface (`tests/rag/test_diagnostics.py:251-262` already covers the negative half).
- Under Option A, run `uv run pytest tests/rag/test_diagnostics.py tests/rag/test_stage_lifecycle.py -q` after deletion and confirm the remaining suite count drops only by the removed growth test, not by any diagnostics test.
- Add one test that pins the invariant the counters pretended to provide: two consecutive `run()` calls on one pipeline instance must report per-run `embed_failed`/`fts_errors` correctly in `get_diagnostics()` (that is the observable behavior the counters duplicated).
- Under the refiner part, add a test that after `run()` the refiner's diagnostics are not the constructor-time object - either by asserting the accessor is gone, or by asserting the rebound object is the run's object.
- Impact set: `uv run pytest tests/rag/test_diagnostics.py tests/rag/test_stage_lifecycle.py tests/rag/test_augment_refiner.py tests/rag/test_augment_integration.py tests/rag/test_pipeline_refiner_fallback_counters.py tests/rag/test_rag_pipeline.py -q`.

## Documentation Impact
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`: state that per-run search failure counts are carried only by `SearchDiagnostics` (Option A), or add the two cumulative keys with their reset semantics (Option B). Under Option A the page must also record that the removed fields existed, in the inline style the repository already uses (for example `docs/21_rag/rag_04_dto-models-types.md:67-68`).
- No other page mentions the counters, and `docs/00_index.md`'s task-scope mapping applies to the `rag_03_03` page for this change.

## Out of Scope
- The per-leg `SearchDiagnostics` model and its counting behavior, settled by `issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md`.
- The `AugmentStage` output that no production code reads (`piprev001`), which is a different object in a different module (`scripts/rag/stages/augment.py`).
- The refiner diagnostics fallback records (`scripts/rag/augment.py` fallback stage records) that `tests/rag/test_pipeline_refiner_fallback_counters.py` exercises, except for the unread accessor pair.
- The memory-side counter reporting gap (`issues/20261214-192205_memrev005_address-stats-memory-counters.md`).
- Adding process-level metrics infrastructure.

## Dependencies
- `piprev001` edits `scripts/rag/pipeline.py:245-265` and `scripts/rag/stage_lifecycle.py:162-170`; both issues touch `scripts/rag/pipeline.py` and `scripts/rag/stage_lifecycle.py`, so land one first and re-verify line numbers for the second.
- `piprev003` (refiner concern split) also reorganizes refiner state in `scripts/rag/augment.py` and `scripts/rag/pipeline_refiner.py`; if `piprev003` lands first, re-verify this issue's `augment.py` line references before editing.
- Option B's payload change touches `scripts/rag/diagnostics.py`, which `piprev010` also reads (its `stage_name` asymmetry finding); keep the edits in separate commits.

## Unresolved Questions
- Whether the cross-run counters were built for a planned server-level stats endpoint that was never added, or for manual inspection in a REPL: `不明`. No document, ADR, or route mentions them.
- Whether the exclusion asserted by `tests/rag/test_diagnostics.py:251-262` was a decision about payload stability (external consumers parse the payload) or about the fields being unfinished: `不明`. The test's docstring states the fact, not the reason.
- Whether the rag-pipeline MCP server is expected to be long-lived enough that process-cumulative counters matter at all: `不明`. `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:115` builds one pipeline per process, but no document states the intended server lifetime or restart cadence.
- Whether `AugmentRefiner` should receive diagnostics per call instead of holding one: `不明`; that is a design decision about the refiner's ownership of diagnostics, and `piprev003`'s concern split may answer it.

## AI Implementation Instruction
Land Option A in two commits. Commit 1: delete the lifecycle-level fields and writes (`scripts/rag/stage_lifecycle.py:53-54`, `:152-153`) plus `scripts/rag/pipeline.py:110-112` and `:170-171`, then run `uv run mypy scripts` - mypy will report every remaining reference, which is the verification that no production reader exists. Commit 2: convert `tests/rag/test_diagnostics.py:251-262` into a reintroduction guard, drop `tests/rag/test_stage_lifecycle.py:168-174`, add the two-run invariant test, and update `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` in the same commit. Stop and ask the owner before choosing Option B: it adds payload keys and a reset path, which is a feature decision. Do not touch `scripts/rag/diagnostics.py` under Option A.

## Traceability
- Finding: write-only cumulative counters, unreachable accumulation, and an unread diagnostics accessor that conceals a stale binding.
- Evidence: `scripts/rag/pipeline.py:110-112,156-177,217,250-252,269-285`; `scripts/rag/stage_lifecycle.py:49-54,150-153`; `scripts/rag/augment.py:42-48,58-80`; `scripts/rag/diagnostics.py:24-28,32-70`; `scripts/rag/models_result.py:85-124`; `scripts/rag/stages/search.py`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:92,115,133-137,174,207,236`; `tests/rag/test_stage_lifecycle.py:168-174`; `tests/rag/test_diagnostics.py:251-262`; `tests/rag/test_augment_refiner.py:94-104`; `tests/rag/test_augment_integration.py:87-94`; `tests/agent/test_rag_get_cfg.py:161-165`; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`.
- Related done work: `issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md` (settled diagnostics model), `issues/done/20261108-131010_ragrev006_rrf-merge-drops-signals.md`.
- Related open issues: `piprev001`, `piprev003`, `piprev010`, `issues/20261214-192205_memrev005_address-stats-memory-counters.md`.
