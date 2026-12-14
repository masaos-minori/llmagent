# PipelineStageName has six values and only REFINER is used, while every other stage record is named by class name

## Priority
Medium

## Summary
`PipelineStageName` (`scripts/rag/enums.py:11-19`) declares six stage names - `MQE`, `SEARCH`, `FUSION`, `RERANK`, `AUGMENT`, `REFINER` - and the only member any code reads is `REFINER`: `scripts/rag/augment.py:106` writes `PipelineStageName.REFINER.value` into a `StageResult`, and `scripts/rag/diagnostics.py:42` filters on the same expression. Every other `StageResult` in the pipeline is named by the stage object's class name (`scripts/rag/stage_lifecycle.py:76` writes `stage.__class__.__name__`, and `:73` keys timings the same way), so the `stage_name` field carries two different vocabularies in one list, and one diagnostics counter depends on the refiner side of that split. `StageResult.stage_name` is typed `str` (`scripts/rag/stage.py:34`), so nothing in the type system keeps the two vocabularies consistent. `docs/21_rag/rag_04_dto-models-types.md:99` already documents the mixed convention as intended behavior, which makes this a vocabulary-ownership decision rather than an oversight: the enum's five unused values and the string-literal coupling between `augment.py` and `diagnostics.py` are what remain to settle.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

The enum (`scripts/rag/enums.py:11-19`):
- `MQE = "mqe"`, `SEARCH = "search"`, `FUSION = "fusion"`, `RERANK = "rerank"`, `AUGMENT = "augment"`, `REFINER = "refiner"`.
- `rg -n "PipelineStageName" scripts tests` returns 11 matches: the declaration, the two production uses of `.REFINER` (`scripts/rag/augment.py:21,106`; `scripts/rag/diagnostics.py:10,42`), and test uses that also only touch `.REFINER` (`tests/rag/test_rag_quality_regression.py:13,264,305,346`, `tests/rag/test_diagnostics.py:385,386,393`). No code anywhere reads `MQE`, `SEARCH`, `FUSION`, `RERANK`, or `AUGMENT`.

The other vocabulary - stage class names:
- `scripts/rag/stage_lifecycle.py:73` records timings with `self.last_timings[stage.__class__.__name__] = elapsed`.
- `scripts/rag/stage_lifecycle.py:76` records the result with `stage_name=stage.__class__.__name__`.
- `scripts/rag/stage_lifecycle.py:99` logs failures with `stage.__class__.__name__`, and `:141` names a skipped dependency the same way.
- `scripts/rag/stage_lifecycle.py:159` renders degraded stages as `f"{r['stage_name']}({r['fallback_reason']})"`, which is where the two vocabularies appear side by side in one log line: `SearchStage(...)` from the lifecycle path and `refiner(...)` from the refiner record.
- The stage objects the lifecycle builds are `MqeStage`, `SearchStage`, `FusionStage`, `RerankStage`, `AugmentStage` (`scripts/rag/stage_lifecycle.py:119-127`), whose class names are `MqeStage`, `SearchStage`, `FusionStage`, `RerankStage`, `AugmentStage` - none of which equals any `PipelineStageName` value.

The type does not enforce either vocabulary:
- `StageResult` is a `TypedDict` with `stage_name: str` (`scripts/rag/stage.py:28-37`), not `PipelineStageName` and not a `Literal` set, so any string is accepted.
- The lifecycle's `StageResult` list and the refiner's `StageResult` list are merged in `RagPipeline.augment()`: `self.last_stage_results = self.last_stage_results + tuple(self._augment_refiner.last_stage_results)` (`scripts/rag/pipeline.py:250-252`), which is where one list ends up containing both `"AugmentStage"`-style names and `"refiner"`.

The coupling that depends on the split:
- `scripts/rag/diagnostics.py:41-45` selects refiner records with `r.get("stage_name") == PipelineStageName.REFINER.value` and then counts three fallback classes: `refiner_returned_empty` (`:47-49`), `refiner_exception:*` (`:50-52`), and the total (`:46`). If the refiner record were ever written with a class name (`AugmentRefiner`) instead of the enum value, all three counters would silently report zero: nothing raises, and the payload simply omits them.
- `scripts/rag/augment.py:106` is the only writer of that value, in a different module from the reader at `scripts/rag/diagnostics.py:42`; the two agree only because both spell the same enum member.
- `tests/rag/test_diagnostics.py:385-393` asserts the counter matches `PipelineStageName.REFINER.value`, i.e. the test pins the coupling rather than the vocabulary choice.
- `docs/21_rag/rag_05_04-error-handling-reference.md:139` describes the lifecycle's skipped-dependency reason as `dependency_failed:<failed stage class name>`, confirming that class-name vocabulary is part of the documented payload.

Documentation state:
- `docs/21_rag/rag_04_dto-models-types.md:99` states the mixed convention as designed: "`stage_name` is the stage class name for a stage object and the `PipelineStageName` value for the refiner record."
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` describes the diagnostics payload that carries these records, and `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` names the stage classes.

Sibling vocabulary is live and untouched: `PipelineOutcome` (`scripts/rag/enums.py:22-28`) and `StageStatus` (`:31-37`) in the same module, and the live `IngestionFailureReason` StrEnum that sits in `scripts/rag/exceptions.py:51` rather than in `enums.py` - a split `piprev013` addresses; `HitKind`, `SearchBackend`, and `MqeStatus` in the same file are fully unused and are handled by `piprev004`.

## Problem
- Five of six enum values are unused, so `PipelineStageName` cannot be read as the pipeline's stage vocabulary: a maintainer adding a stage cannot tell whether to add an enum member or rely on the class name, and the enum's name promises a coverage it does not have.
- One list carries two vocabularies. Any consumer of `stage_results` in the diagnostics payload must know that `"refiner"` is not a class name and `"AugmentStage"` is not an enum value, and that knowledge lives in one docs sentence (`docs/21_rag/rag_04_dto-models-types.md:99`).
- The refiner counters depend on an invisible cross-module string match (`scripts/rag/augment.py:106` against `scripts/rag/diagnostics.py:42`): a rename of `AugmentRefiner`, or routing the refiner through the same recording path as the other stages, silently zeroes three diagnostics counters instead of failing.
- `StageResult.stage_name: str` accepts anything, so the split cannot be validated statically; `mypy` cannot catch a stage record written with a typo such as `"Refiner"`.
- `scripts/rag/stage_lifecycle.py:159` interleaves the two vocabularies in a single log line, which is the place an operator actually reads stage names.

## Reason for Change
- Vocabulary ownership: one field should have one name source, and the enum should either cover the pipeline's stages or not exist.
- Silent-failure removal: the refiner fallback counters are the pipeline's only refiner observability, and today their correctness depends on a string match spread across two modules.
- Reviewability: an enum with 1 of 6 members used is a recurring review finding, and this repository already removes unused vocabulary rather than keeping it (`piprev004`, `issues/20261214-192210_memrev010_drop-unused-memory-vocabulary.md`).

## Implementation Intent
Owner decision, with one part that is independent of the decision.

1. Independent part - remove the cross-module string coupling:
   - Introduce one module-level constant or single enum member that both the writer and the reader use, for example `REFINER_STAGE_NAME` in `scripts/rag/enums.py` (or keep `PipelineStageName.REFINER` and import it in both places, which `scripts/rag/diagnostics.py:10` and `scripts/rag/augment.py:21` already do) and make the comparison at `scripts/rag/diagnostics.py:42` and the writer at `scripts/rag/augment.py:106` reference the same declared name. The point is to make the coupling a declared shared name rather than a coincidental match, and to add a test that a class-named refiner record is still counted or explicitly rejected.
2. Decision A - shrink the enum to what is used (review recommendation):
   - Keep `PipelineStageName` with only `REFINER`, rename it to something honest such as `RefinerStageName`, and record in `docs/21_rag/rag_04_dto-models-types.md:99` that stage records are named by class name while the refiner record uses this constant.
   - If the owner prefers no enum at all, move the single value into `scripts/rag/stage.py` next to `StageResult` and delete the class, keeping the guard convention.
3. Decision B - make the enum the single vocabulary for all stage records:
   - Add `MQE`/`SEARCH`/`FUSION`/`RERANK`/`AUGMENT` usage by recording enum values instead of `stage.__class__.__name__` (`scripts/rag/stage_lifecycle.py:73,76,99,141`), and add the enum values to the timings keys.
   - This is a payload-visible change: `stage_results[].stage_name` and `timings` keys change from `MqeStage` to `mqe` and so on, and `docs/21_rag/rag_05_04-error-handling-reference.md:139` documents `dependency_failed:<failed stage class name>`, so Decision B requires the owner to accept a documented payload change and to update the tests that assert class names.
4. Decision C - keep both vocabularies and document the reservation:
   - Keep the five unused members only if the owner states they are reserved, and record that reservation in `docs/21_rag/rag_04_dto-models-types.md`; the review does not recommend keeping members with no consumer and no written intent.

Do not implement Decision B by guessing: it changes observable payload values.

## Target Files or Areas
- `scripts/rag/enums.py` (`:11-19`)
- `scripts/rag/diagnostics.py` (`:10`, `:41-52`)
- `scripts/rag/augment.py` (`:21`, `:100-110`)
- `scripts/rag/stage.py` (`:28-37`) - typing of `stage_name` under Decision A or B
- `scripts/rag/stage_lifecycle.py` (`:73`, `:76`, `:99`, `:141`, `:159`) - Decision B only
- `scripts/rag/pipeline.py` (`:250-252`) - the merge point, read-only under A and C
- `tests/rag/test_diagnostics.py` (`:385-393`), `tests/rag/test_rag_quality_regression.py` (`:13,264,305,346`), `tests/rag/test_stage_lifecycle.py` and `tests/rag/test_rag_pipeline.py` (class-name assertions), `tests/rag/test_stage_observability.py`
- `docs/21_rag/rag_04_dto-models-types.md` (`:99`), `docs/21_rag/rag_05_04-error-handling-reference.md` (`:139`), `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`

## Required Changes
- Under Decision A the enum shrink must land in one commit together with the writer (`scripts/rag/augment.py:106`), the reader (`scripts/rag/diagnostics.py:42`), the tests that reference the removed members, and the `docs/21_rag/rag_04_dto-models-types.md:99` sentence; a shrink that leaves the docs describing six values recreates the drift.
- Under Decision B the payload change must be recorded in `docs/21_rag/rag_05_04-error-handling-reference.md:139` and in the diagnostics page in the same commit as the recording change, and any consumer that matches stage names in the payload must be found first: `rg -n "stage_name" scripts tests docs`.
- Typing tightening must be decided with the vocabulary: if `StageResult.stage_name` (`scripts/rag/stage.py:34`) becomes `PipelineStageName` or a `Literal`, every writer of a class name fails type checking, so the typing change and the vocabulary decision cannot be separated.
- `scripts/rag/stage_lifecycle.py:159`'s degraded-stage rendering must keep producing non-empty reasons under whichever decision is taken; a test that asserts the rendered string exists for a degraded refiner and a degraded retrieval stage is the cheapest guard against a silent vocabulary change.

## Constraints
- Do not change the `StageStatus` values, `PipelineOutcome` values, or `IngestionFailureReason`: they are live and separately reviewed vocabulary.
- Do not delete `HitKind`, `SearchBackend`, or `MqeStatus` in this issue: they belong to `piprev004`.
- Do not change the refiner fallback reason strings (`refiner_returned_empty`, `refiner_exception:*`, `scripts/rag/augment.py:100-110` and `scripts/rag/diagnostics.py:47-52`): the payload's `fallback_reason` values are documented observability, and `tests/rag/test_pipeline_refiner_fallback_counters.py` pins them.
- Do not merge `scripts/rag/enums.py` with other small rag modules in this issue; module consolidation is `piprev013`.
- Keep the `rag must not import from agent or mcp_servers` contract intact (`PYTHONPATH=scripts uv run lint-imports`).
- The memory-side analogue (a stage-name/budget vocabulary that production does not reach) is already reported in `issues/20261214-192208_memrev008_address-unreachable-budget-stage.md`; do not restate it.

## Acceptance Criteria
- After Decision A: `rg -n "PipelineStageName\.|RefinerStageName" scripts` shows only the refiner name in both the writer and the reader, and `PipelineStageName.MQE`, `.SEARCH`, `.FUSION`, `.RERANK`, `.AUGMENT` no longer exist.
- After Decision B: `rg -n "__class__.__name__" scripts/rag/stage_lifecycle.py` returns no match, every `stage_name` in the payload is an enum value, and the two docs pages state the new values.
- In every option: the writer and the reader of the refiner stage name reference one declared symbol, and a test proves that a mismatched stage name is either counted or raises - not silently counted as zero.
- `uv run pytest tests/rag -q`, `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run python tools/check_module_size.py` stay green.

## Testing Expectations
- Add a test that constructs a `StageResult` list containing both a class-named stage record and the refiner record and asserts `PipelineDiagnostics.to_dict()` reports the expected `refiner_fallback_count`, which is the invariant the current coupling protects (`tests/rag/test_diagnostics.py:385-393` covers only the matching half).
- Add a negative test that a record whose `stage_name` is `"AugmentRefiner"` (the class name) does not produce a refiner fallback count today, so the silent-zero failure mode is recorded as behavior before any fix removes it.
- Under Decision A, add a reintroduction guard in the repository's removal style (`tests/agent/test_rag_get_cfg.py:161-165`) asserting the removed members are absent from `rag.enums`.
- Under Decision B, run the payload-sensitive suites together: `uv run pytest tests/rag/test_diagnostics.py tests/rag/test_stage_lifecycle.py tests/rag/test_stage_observability.py tests/rag/test_rag_pipeline.py tests/rag/test_rag_quality_regression.py -q`, and confirm every stage-name assertion changes rather than disappears.
- Impact set: `uv run pytest tests/rag -q` for the whole batch.

## Documentation Impact
- `docs/21_rag/rag_04_dto-models-types.md:99`: restate the final single vocabulary (Decision A: class names plus one declared refiner constant; Decision B: enum values for all records). The current sentence documents the split, so it must change in the same commit as the code.
- `docs/21_rag/rag_05_04-error-handling-reference.md:139`: under Decision B, replace `dependency_failed:<failed stage class name>` with the enum-value wording; under Decision A leave it as is.
- `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`: state which vocabulary `stage_results[].stage_name` carries, so a payload consumer does not have to read source.
- Applies under the `docs/00_index.md` task-scope mapping for the `docs/21_rag/rag_04` and `rag_05_04` pages.

## Out of Scope
- `HitKind`, `SearchBackend`, `MqeStatus`, and the dead DTOs in the same module family (`piprev004`).
- The refiner's own module split and its unreachable defaults (`piprev003`).
- The `AugmentStage` output that production does not read (`piprev001`).
- The diagnostics payload's refiner counter design itself, which is settled by `issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md`.
- Merging small rag modules (`piprev013`).

## Dependencies
- `piprev004` also edits `scripts/rag/enums.py` (removing `HitKind`, `SearchBackend`, `MqeStatus`); land `piprev004` first so this issue's line references (`:11-19`) are re-verified against the shrunken file, or land them as one enum commit.
- `piprev008` changes diagnostics plumbing in `scripts/rag/diagnostics.py` and `scripts/rag/pipeline.py`; keep the two edits in separate commits and re-verify line numbers for the second.
- `piprev013` may merge `scripts/rag/enums.py` with `scripts/rag/exceptions.py`; the guard tests added here must name the surviving module.

## Unresolved Questions
- Whether `MQE`, `SEARCH`, `FUSION`, `RERANK`, and `AUGMENT` are reserved for a planned uniform stage vocabulary or are leftovers from an earlier design: `不明`. No document, comment, or ADR states a reservation, and `docs/21_rag/rag_04_dto-models-types.md:99` documents the split rather than a plan to close it.
- Whether any external consumer reads `stage_results[].stage_name` and depends on class names: `不明`. `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:49` records that the pipeline's structured result is not exposed on an HTTP endpoint, but `RagPipeline.get_diagnostics()` is a public method whose output callers may serialize.
- Whether the owner will accept a payload-visible stage-name change (Decision B): `不明`. The review does not recommend it without that approval.
- Whether `StageResult.stage_name` should be tightened to a `Literal` union or the enum type regardless of the vocabulary decision: `不明`; the answer depends on the decision above.

## AI Implementation Instruction
Do the coupling part first and separately: make `scripts/rag/augment.py:106` and `scripts/rag/diagnostics.py:42` reference one declared symbol and add the two tests described above (the mixed-vocabulary test and the silent-zero baseline test). Then stop and ask the owner which of Decision A, B, or C they want, because Decision B changes payload values the docs describe and Decision C is a documentation-only outcome. Under Decision A, land the enum shrink and the `docs/21_rag/rag_04_dto-models-types.md:99` rewrite in one commit, then run `uv run mypy scripts` to prove no remaining reference to a removed member. Do not touch `scripts/rag/stage_lifecycle.py` under Decision A or C.

## Traceability
- Finding: a stage-name enum whose members are 5/6 unused, one field carrying two vocabularies, and a cross-module string match that three diagnostics counters depend on.
- Evidence: `scripts/rag/enums.py:11-19`; `scripts/rag/stage.py:28-37`; `scripts/rag/diagnostics.py:10,41-52`; `scripts/rag/augment.py:21,100-110`; `scripts/rag/stage_lifecycle.py:73,76,99,119-127,141,159`; `scripts/rag/pipeline.py:250-252`; `tests/rag/test_diagnostics.py:385-393`; `tests/rag/test_rag_quality_regression.py:13,264,305,346`; `tests/agent/test_rag_get_cfg.py:161-165`; `docs/21_rag/rag_04_dto-models-types.md:99`; `docs/21_rag/rag_05_04-error-handling-reference.md:139`; `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md:49`.
- Related done work: `issues/done/20261110-170709_rmcompat002_rag-diagnostics-model.md`, `issues/done/20260825_config_validators_duplicate_range_checks_issue.md`.
- Related open issues: `piprev001`, `piprev003`, `piprev004`, `piprev008`, `piprev013`, `issues/20261214-192210_memrev010_drop-unused-memory-vocabulary.md`.
