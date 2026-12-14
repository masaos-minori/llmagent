# The RRF constant 60 is declared four times in the rag layer and only one of those declarations is reachable in production

## Priority
Medium

## Summary
The Reciprocal Rank Fusion constant `rrf_k` and its value `60` are declared in four places on the RAG side: the config-resolution default map (`scripts/rag/config_resolution.py:83`), the `FusionStage` module constant (`scripts/rag/stages/fusion.py:13`, used as the `__init__` default at `:19`), the `RagScorer.rrf_merge` parameter default (`scripts/rag/repository.py:224`), and the shipped configuration file (`config/rag_pipeline_mcp_server.toml:69`). Only the config-resolution default is reachable in production: the pipeline always passes the resolved value explicitly at each hop (`scripts/rag/stage_lifecycle.py:124`, `scripts/rag/stages/fusion.py:39`), so the two code-level defaults exist solely for direct-call and test paths. Nothing validates `rrf_k` in the RAG config path, so a negative value such as `-1` reaches `1.0 / (rrf_k + rank)` (`scripts/rag/repository.py:234`) and raises `ZeroDivisionError` at rank 1. This issue consolidates the rag-side value to one declared source and adds the missing validation; the memory-side pair is already reported and is out of scope.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

The four declarations:
- `scripts/rag/config_resolution.py:83` - `"rrf_k": 60` inside `_DEFAULTS_FOR_ALL` (`:72-103`), applied by `_apply_defaults` (`:145`) during `resolve_rag_config` (`:187-232`). This is the value a production run uses when the key is absent.
- `scripts/rag/stages/fusion.py:13` - `_DEFAULT_RRF_K = 60`, consumed only as the `FusionStage.__init__` parameter default (`:19`).
- `scripts/rag/repository.py:224` - `rrf_merge(results_list, rrf_k: int = 60)` parameter default on the static method (`:219-249`).
- `config/rag_pipeline_mcp_server.toml:64,69` - `use_rrf = true` and `rrf_k = 60`, i.e. the shipped configuration restates the same number the resolver would have supplied.

The production chain passes the value explicitly at every hop:
- `scripts/rag/pipeline.py:140-142` logs `use_rrf` and `rrf_k` from the resolved DTO; `:242` passes `"rrf_k": self._cfg.rrf_k` into the stage kwargs.
- `scripts/rag/stage_lifecycle.py:124` constructs `FusionStage(use_rrf=self._cfg.use_rrf, rrf_k=self._cfg.rrf_k)`, so the stage's own default is never used in production.
- `scripts/rag/stages/fusion.py:39` calls `RagScorer.rrf_merge(ctx.search_results, rrf_k=self._rrf_k)`, so the method default is never used in production either.
- `scripts/rag/models_config.py:24` carries `rrf_k: int` on `RagConfigImpl`; `scripts/rag/config_resolution.py:51` lists it in `_DTO_FIELDS`.

Which paths do use the unreachable defaults:
- `FusionStage()` with no arguments appears only in tests: `tests/rag/test_rag_stages.py:964,998,1009,1023,1038,1046`. Explicit constructions are `tests/rag/test_rag_stages.py:969,986` (`rrf_k=20`), `tests/rag/test_rag_pipeline_stage.py:249,259` (`rrf_k=60`), and `tests/rag/test_fusion_mode_diagnostics.py:68` (`use_rrf=False`).
- `RagScorer.rrf_merge` without `rrf_k` appears only in tests: `tests/rag/test_rag_repository.py:315,321,327,332,346,365`; explicit values are `:338,409` (`rrf_k=10`).
- The only production call site of `rrf_merge` in the repository is `scripts/rag/stages/fusion.py:39` (verified: `rg -n "RagScorer\.rrf_merge|rrf_merge\(" scripts` returns that call, the definition at `scripts/rag/repository.py:223`, a docstring reference at `scripts/rag/pipeline.py:9`, and the separate memory-layer function `scripts/agent/memory/rrf.py:12`).

Missing validation on the RAG side:
- `scripts/shared/config_validator.py` contains a `use_rrf` warning (`:67-69`, `:101-104`) and no `rrf_k` rule; `scripts/rag/config_resolution.py:167-186` (`_require_search_fields`) validates only `rag_db_path`, `llm_url`, and `embed_url`.
- `scripts/rag/repository.py:232` enumerates ranks with `start=1`, so `rrf_k = -1` yields `1.0 / 0` and `ZeroDivisionError` at the first item of the first list; `rrf_k = 0` is legal arithmetically but collapses the fusion to a pure reciprocal-of-rank weighting.
- The memory layer has the equivalent guard the rag layer lacks: `scripts/agent/memory/rrf.py:9,14` (`RRF_K = 60`, `k: int = RRF_K`) validated through `scripts/agent/config_dataclasses.py:247` and the memory validator chain recorded in `issues/20261214-192202_memrev002_fix-inert-memory-config.md:23`.

Documentation state:
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:51-52` gives the formula `score = sum(1 / (rrf_k + rank))` and says "`rrf_k` is configurable (`cfg.rrf_k`)"; `docs/21_rag/rag_03_01_query_pipeline-overview.md:39` repeats the formula.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:58` describes `rrf_merge` as the merge helper; `docs/21_rag/rag_05_01-configuration-reference.md:63` lists `rrf_k` among the configurable keys.
- No `docs/21_rag/` page states the numeric default `60` (`rg -n "rrf_k" docs/21_rag` returns five matches, none with a value), so the value a reader would use is only discoverable by reading three source files.

Contract manifest: `tools/_contract_manifests.py:96-124` declares `RagConfigImpl` (`scripts/rag/models_config.py`) as the `config/ingester.toml` DTO with `rrf_k` in `excluded_keys` (`:115`), and the header comment at `:95-96` states that "RagConfigImpl keys outside ingester.toml are supplied by resolve_rag_config layering (rag_pipeline_mcp_server.toml and built-in defaults)" - the manifest already recognizes the resolver as the layering owner.

Settled adjacent decision: `issues/done/20261108-131010_ragrev006_rrf-merge-drops-signals.md` resolved how `rrf_merge` combines `distance` and `bm25_score` signals across lists (`_min_signal`, `scripts/rag/repository.py:235-236`). This issue does not revisit signal merging, only the constant's ownership.

## Problem
- Four declarations of one number mean a tuning change must be applied in four places, and the two unreachable defaults silently keep the old value: a maintainer who edits `config/rag_pipeline_mcp_server.toml:69` to `30` leaves `scripts/rag/stages/fusion.py:13` and `scripts/rag/repository.py:224` at `60`, and any future caller that omits the argument gets `60` while the configured run gets `30`.
- The `FusionStage.__init__` default and the `rrf_merge` default are load-bearing only for tests (`tests/rag/test_rag_stages.py:964,998,1009,1023,1038,1046`; `tests/rag/test_rag_repository.py:315,321,327,332,346,365`), so they read as production configuration when nothing in production uses them.
- `rrf_k` is unvalidated in the RAG config path while `use_rrf` next to it has a validator warning, and a negative value is not a quiet misconfiguration: it raises `ZeroDivisionError` inside the fusion stage, which the stage lifecycle records as a stage failure rather than a configuration error.
- The value is invisible in documentation: three pages describe the formula and configurability, none state the default, so tuning the constant requires reading source code.
- The shipped config restating `60` (`config/rag_pipeline_mcp_server.toml:69`) makes it ambiguous whether the value is a deliberate tuned choice or the built-in default copied into the file.

## Reason for Change
- Single source of truth: a tunable constant should have exactly one declared owner in the layer that owns the behavior.
- Failure-mode honesty: an unvalidated negative `rrf_k` produces an arithmetic crash in the middle of a request instead of a configuration error at load time.
- Reviewability: a reader of `scripts/rag/stages/fusion.py` should be able to tell whether `60` is the configured value or a fallback, which the current shape does not reveal.

## Implementation Intent
One owner, two reachable values, one guard.

1. Declare the resolver as the single owner of the value.
   - Keep `scripts/rag/config_resolution.py:83` (`"rrf_k": 60` in `_DEFAULTS_FOR_ALL`) as the only place the number appears in code, and note it in the module docstring as the owner of the rag-side RRF constant.
   - `scripts/rag/stages/fusion.py`: drop `_DEFAULT_RRF_K` (`:13`) and make the parameter required - `def __init__(self, rrf_k: int, use_rrf: bool = True) -> None` - so the stage cannot be built with an implicit constant. Update the six `FusionStage()` test constructions to pass the value they actually mean (`FusionStage(rrf_k=60)` where the test asserts default behavior, `tests/rag/test_rag_stages.py:964,998,1009,1023,1038`).
   - `scripts/rag/repository.py:224`: either make `rrf_k` a required keyword (`def rrf_merge(results_list, *, rrf_k: int)`) or keep the default and document it as a test-only convenience. The review recommends making it required, because the only production caller already passes it (`scripts/rag/stages/fusion.py:39`) and the tests that omit it (`tests/rag/test_rag_repository.py:315,321,327,332,346,365`) each assert ordering, not the constant.
2. Keep the shipped config value, but say what it is.
   - Leave `config/rag_pipeline_mcp_server.toml:69 rrf_k = 60` in place and add a one-line comment stating that it matches the resolver default, so the reader knows whether the run is configured or defaulted.
3. Add the missing validation in the RAG path.
   - In `scripts/rag/config_resolution.py`, validate `rrf_k` after `_apply_defaults`: reject non-int and reject values below `1` with a `ValueError` naming the key and the offending value, in the same style as `_require_search_fields` (`:167-186`) and the `RagConfigValidator` warning path (`scripts/shared/config_validator.py:101-104`). Rejecting `< 1` removes the `ZeroDivisionError` path (`scripts/rag/repository.py:234`) at load time.
   - Prefer the validator class (`scripts/shared/config_validator.py`) for a warning-level rule and `config_resolution.py` for the hard rejection, so the two severities stay distinguishable.

Do not extract a cross-layer shared RRF implementation in this issue: the rag merge produces `MergedHit` with `distance`/`bm25_score`/`rrf_score` (`scripts/rag/repository.py:238-248`) while the memory merge (`scripts/agent/memory/rrf.py`) produces memory hit types, and the import contract forbids rag importing from agent (`PYTHONPATH=scripts uv run lint-imports`). A shared helper would be a `scripts/shared/` extraction with its own design decision.

## Target Files or Areas
- `scripts/rag/stages/fusion.py` (`:13`, `:19`, `:39`)
- `scripts/rag/repository.py` (`:219-249`, specifically `:224`)
- `scripts/rag/config_resolution.py` (`:72-103`, `:145-153`, `:167-186`, `:187-232`)
- `scripts/shared/config_validator.py` (`:67-69`, `:101-104`) for the warning-level rule
- `config/rag_pipeline_mcp_server.toml` (`:64,69`) comment only
- `tests/rag/test_rag_stages.py` (`:964,969,986,998,1009,1023,1038,1046`), `tests/rag/test_rag_repository.py` (`:313-412`), `tests/rag/test_rag_pipeline_stage.py` (`:249,259`), `tests/rag/test_fusion_mode_diagnostics.py` (`:68`)
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` (`:51-52`), `docs/21_rag/rag_03_01_query_pipeline-overview.md` (`:39`), `docs/21_rag/rag_05_01-configuration-reference.md` (`:63`)

## Required Changes
- `FusionStage` is constructed in exactly one production site (`scripts/rag/stage_lifecycle.py:124`), and that site already passes `rrf_k` explicitly, so making the parameter required is a source-compatible change for `scripts/`; the test call sites listed above must be updated in the same commit.
- Making `rrf_k` required on `RagScorer.rrf_merge` must preserve the current call form `rrf_merge(ctx.search_results, rrf_k=self._rrf_k)` (`scripts/rag/stages/fusion.py:39`); if the keyword-only form is chosen, keep the keyword name `rrf_k` unchanged.
- The new `rrf_k` validation must run for every resolution path that `_DEFAULTS_FOR_ALL` feeds (dict `cfg`, object `cfg`, `None` cfg with loader, and the `isinstance(cfg, RagConfigImpl)` early return at `scripts/rag/config_resolution.py:218`, which bypasses defaults and must therefore also be validated or explicitly exempted with a comment).
- The `tests/rag/test_config_resolution.py` suite is the existing home for resolution-level tests and is where the new `rrf_k` cases belong.
- Rejecting `rrf_k < 1` changes the accepted configuration domain, so the change must be recorded in `docs/21_rag/rag_05_01-configuration-reference.md` next to the `rrf_k` entry (`:63`) in the same commit.
- No `docs/21_rag/` page may keep the formula without the default after this change: `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:52` must state the owner and the default value.

## Constraints
- Do not change the value `60` itself in this issue: this is an ownership and validation change, not a tuning change. Any retuning needs benchmark data, and `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:75` already records that no quantitative RRF benchmark exists in this repository.
- Do not revisit `rrf_merge`'s signal combination (`_min_signal`, `scripts/rag/repository.py:235-236`) or its output type (`MergedHit`): settled by `issues/done/20261108-131010_ragrev006_rrf-merge-drops-signals.md`.
- Do not touch the memory-side constant (`scripts/agent/memory/rrf.py:9,14`, `scripts/agent/memory/retriever.py:262`, `scripts/agent/config_dataclasses.py:247`): it is reported in `issues/20261214-192202_memrev002_fix-inert-memory-config.md`.
- Do not create a `scripts/shared/` RRF helper in this issue; the rag and memory hit types differ and the layer contract forbids rag importing from agent.
- Do not add a new config key; `rrf_k` already exists (`config/rag_pipeline_mcp_server.toml:69`, `scripts/rag/models_config.py:24`).
- Keep `tools/_contract_manifests.py:96-124` consistent: `rrf_k` stays in `_DTO_FIELDS` (`scripts/rag/config_resolution.py:51`) and stays excluded from the `config/ingester.toml` DTO contract (`tools/_contract_manifests.py:115`) unless the manifest owner says otherwise.
- Keep the `rag must not import from agent or mcp_servers` contract intact (`PYTHONPATH=scripts uv run lint-imports`).

## Acceptance Criteria
- `rg -n "\b60\b" scripts/rag` returns the `rrf_k` default exactly once in the rag query-pipeline code (the `_DEFAULTS_FOR_ALL` entry at `scripts/rag/config_resolution.py:83`), and `rg -n "_DEFAULT_RRF_K" scripts tests` returns no match.
- `FusionStage` construction requires an explicit `rrf_k` (`rg -n "FusionStage\(\)" tests` returns no match), and `scripts/rag/stage_lifecycle.py:124` remains the only production construction.
- A configuration with `rrf_k = -1` fails at config resolution with a `ValueError` that names `rrf_k` and the value, and no request path can raise `ZeroDivisionError` from `scripts/rag/repository.py:234`.
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` and `docs/21_rag/rag_05_01-configuration-reference.md` both state the default value and the module that owns it.
- `uv run pytest tests/rag -q`, `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/check_module_size.py` stay green.

## Testing Expectations
- Add a config-resolution test for each rejected shape: `rrf_k = -1`, `rrf_k = 0`, `rrf_k = "60"`, and the accepted `rrf_k = 1` boundary. Follow the existing resolution-test style (`tests/rag/test_config_resolution.py` if present, otherwise the suite that covers `resolve_rag_config` defaults).
- Add one fusion test that asserts the stage raises immediately when constructed without `rrf_k`, so the removed default cannot return silently: `pytest.raises(TypeError)` on `FusionStage()` is sufficient and cheap.
- Add one regression test that reproduces the current failure mode against the fix: with `rrf_k = -1` the pipeline must fail at construction/resolution, not inside `RagScorer.rrf_merge`. Before the fix, record the actual `ZeroDivisionError` from `scripts/rag/repository.py:234` as the baseline evidence.
- Re-run the ordering-sensitive suites unchanged after the parameter becomes required: `tests/rag/test_rag_repository.py` (RRF block `:313-412`), `tests/rag/test_rag_stages.py` (fusion block `:960-1075`), `tests/rag/test_rag_pipeline_stage.py:249-259`, and `tests/rag/test_rag_quality_regression.py:404`.
- Impact set: `uv run pytest tests/rag -q`, then `uv run pytest tests/agent/memory -q` to confirm the memory-side constant is untouched.

## Documentation Impact
- `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:51-52`: state the single owner (`rag.config_resolution._DEFAULTS_FOR_ALL`) and the default value `60`, keeping the formula sentence.
- `docs/21_rag/rag_03_01_query_pipeline-overview.md:39`: keep the formula, add "(default 60)" so the overview page is not vaguer than the stage page.
- `docs/21_rag/rag_05_01-configuration-reference.md:63`: add the accepted range (`>= 1`) and the default for `rrf_k`, and note that out-of-range values fail at config resolution.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:58`: state that `rrf_k` must be supplied by the caller.
- Applies under the `docs/00_index.md` task-scope mapping for the `docs/21_rag/rag_03_*` and `rag_05_01` pages.

## Out of Scope
- The memory-side RRF constant pair (`scripts/agent/memory/rrf.py:9,14` and `scripts/agent/config_dataclasses.py:247`), reported in `issues/20261214-192202_memrev002_fix-inert-memory-config.md`.
- Extracting a shared RRF implementation into `scripts/shared/`.
- `rrf_merge`'s signal merging and output shape, settled by `issues/done/20261108-131010_ragrev006_rrf-merge-drops-signals.md`.
- The `use_rrf=False` dedup-only mode and its warning (`scripts/shared/config_validator.py:101-104`), which is behavior, not a constant.
- Other rag config defaults that overlap other modules (`sqlite_vec_so`, `sqlite_timeout`, `sqlite_busy_timeout_ms`, `refiner_*`), which are `piprev009` and `piprev003`.

## Dependencies
- `piprev009` (rag config defaults for sqlite and refiner keys) edits the same `_DEFAULTS_FOR_ALL` block (`scripts/rag/config_resolution.py:72-103`); land one before the other and re-verify line numbers, or land them as one config-defaults commit if the owner prefers a single change.
- `piprev003` (refiner concern split and crossed refiner defaults) also edits `docs/21_rag/rag_03_*` pages; keep the page edits in separate commits.
- `tools/_contract_manifests.py:96-124` must stay consistent with whatever `RagConfigImpl` field set survives `piprev004` and `piprev009`; the manifest is owned by the config-ownership tooling, not by this issue.

## Unresolved Questions
- Whether `config/rag_pipeline_mcp_server.toml:69 rrf_k = 60` is a deliberate tuned value or a copy of the built-in default: `不明`. No ADR or comment distinguishes them.
- Whether `rrf_k = 0` should be rejected as well as negative values: `不明`. `0` is arithmetically safe (`scripts/rag/repository.py:232` starts ranks at 1) but is a degenerate weighting, and no document says whether it is meaningful.
- Whether the repository wants the hard rejection in `scripts/rag/config_resolution.py` or in `scripts/shared/config_validator.py` as an error rather than a warning: `不明`. Both severities exist in the codebase (`config_resolution.py:232` raises `ValueError`; `config_validator.py:67-69` collects warnings), and no rule states which layer owns RAG value bounds.
- Whether making `RagScorer.rrf_merge`'s `rrf_k` required is acceptable for any out-of-repo caller: `不明`. No generated API manifest lists `RagScorer` (`registry/manifests/` contains `agent_api.yaml` and `eventbus_api.yaml`; `rg -n "rrf_k" tools/_contract_manifests.py` shows only the config-DTO contract at `:120`).

## AI Implementation Instruction
Land this in three commits. Commit 1: add the `rrf_k` validation to `scripts/rag/config_resolution.py` with its tests, and prove the current crash first by running a short reproduction that passes `rrf_k=-1` through `resolve_rag_config` and then `RagScorer.rrf_merge`, recording the `ZeroDivisionError` from `scripts/rag/repository.py:234` in the commit message. Commit 2: remove `_DEFAULT_RRF_K` from `scripts/rag/stages/fusion.py` and make `rrf_k` required, then update the six `FusionStage()` test call sites and run `uv run mypy scripts` - mypy is the check that finds every construction site, so do it before running tests. Commit 3: make `rrf_k` required on `RagScorer.rrf_merge` and update the six `tests/rag/test_rag_repository.py` call sites. Update the four documentation pages in commit 1 (the validation) and commit 2 (the owner statement). Do not change the number `60`, and do not touch `scripts/agent/memory/rrf.py` in any commit.

## Traceability
- Finding: one tunable constant declared in four places on the rag side, two of them unreachable, with no validation on the value.
- Evidence: `scripts/rag/config_resolution.py:51,72-103,83,145-153,167-186,216-232`; `scripts/rag/stages/fusion.py:13,19,39`; `scripts/rag/repository.py:219-249,224,232,234-236`; `scripts/rag/stage_lifecycle.py:124`; `scripts/rag/pipeline.py:9,140-142,242`; `scripts/rag/models_config.py:24`; `scripts/shared/config_validator.py:67-69,101-104`; `config/rag_pipeline_mcp_server.toml:64,69`; `tests/rag/test_rag_stages.py:964,969,986,998,1009,1023,1038,1046`; `tests/rag/test_rag_repository.py:313-412,315,321,327,332,338,346,365,409`; `tests/rag/test_rag_pipeline_stage.py:249,259`; `tests/rag/test_fusion_mode_diagnostics.py:68`; `tools/_contract_manifests.py:95-124`; `docs/21_rag/rag_03_01_query_pipeline-overview.md:39`; `docs/21_rag/rag_03_04_query_pipeline-search-stages.md:51,52,75`; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:58`; `docs/21_rag/rag_05_01-configuration-reference.md:63`; `scripts/agent/memory/rrf.py:9,14`; `scripts/agent/memory/retriever.py:262,331`.
- Related done work: `issues/done/20261108-131010_ragrev006_rrf-merge-drops-signals.md` (settled merge semantics), `issues/done/20260825_config_validators_duplicate_range_checks_issue.md` (validator duplication precedent).
- Related open issues: `issues/20261214-192202_memrev002_fix-inert-memory-config.md` (memory-side constant), `piprev003`, `piprev009`.
