# The rag layer's SQLite connection defaults contradict the db layer and every shipped config file, and RagConfigImpl carries two fields no query-path code reads

## Priority
Medium

## Summary
`scripts/rag/config_resolution.py:92-94` resolves `sqlite_vec_so`, `sqlite_timeout`, and `sqlite_busy_timeout_ms` to `/opt/llm/sqlite-vec/vec0.so`, `5`, and `5000`, while the db layer that actually opens the connection uses `30` and `30000` (`scripts/db/config.py:46-47`, `scripts/db/helper.py:95-96`) and every shipped configuration file also states `30` and `30000` (`config/agent.toml:19-20`, `config/rag_pipeline_mcp_server.toml:51,54`, `config/ingester.toml:46,49`, `config/crawler.toml:43,46`). `scripts/rag/db_connection.py:25-27` repeats the same three rag-side values a third time as `RagDatabaseConnection` parameter defaults, and its only production caller passes all four values explicitly (`scripts/rag/pipeline.py:219-224`), so those defaults are reachable only from tests. Separately, `RagConfigImpl.embed_retry` and `.embed_workers` (`scripts/rag/models_config.py:36-37`) are declared, required by the `RagConfig` protocol (`scripts/shared/types.py:107-108`), resolved with defaults (`scripts/rag/config_resolution.py:95-96`), and never read as attributes anywhere: ingestion reads the same two keys from a raw dict (`scripts/rag/ingestion/ingester.py:169-170`), and the query-side embedding client contains no retry or worker-count logic at all (`scripts/rag/llm_client.py` has zero matches for `retry` or `workers`). This issue consolidates the rag-side connection defaults and decides the ownership of the two inert fields.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

The three declarations of the connection values:
- `scripts/rag/config_resolution.py:92-94` (inside `_DEFAULTS_FOR_ALL`, `:72-103`): `"sqlite_vec_so": "/opt/llm/sqlite-vec/vec0.so"`, `"sqlite_timeout": 5`, `"sqlite_busy_timeout_ms": 5000`. The three keys are also listed in `_DTO_FIELDS` (`:60-62`).
- `scripts/rag/db_connection.py:25-27`: `RagDatabaseConnection.__init__` parameters `sqlite_vec_so: str = "/opt/llm/sqlite-vec/vec0.so"`, `sqlite_timeout: int = 5`, `sqlite_busy_timeout_ms: int = 5000`. `rg -n "vec0\.so" scripts tools` returns exactly these two matches, so the path literal is hardcoded twice in the whole repository.
- db layer: `scripts/db/config.py:45-47` - `sqlite_vec_so: str = ""` (with `build_db_config` rejecting an empty value at `:222-225` and defaulting the timeouts at `:238-240` to `30` and `30000`), and `scripts/db/helper.py:94-96` - `SQLiteHelper.__init__` parameters `sqlite_vec_so: str = ""`, `sqlite_timeout: int = 30`, `sqlite_busy_timeout_ms: int = 30000`.

What the shipped configuration says:
- `config/agent.toml:12,19,20` - `/opt/llm/sqlite-vec/vec0.so`, `30`, `30000`.
- `config/rag_pipeline_mcp_server.toml:48,51,54` - the same three values.
- `config/ingester.toml:43,46,49` - the same three values.
- `config/crawler.toml:43,46` - `30` and `30000` for the timeouts.
- Consequence: in every production run the rag pipeline resolves `30`/`30000` from the config file, and the `5`/`5000` code defaults are a fallback that no shipped configuration exercises. `docs/21_rag/rag_05_01-configuration-reference.md:68` records the validation minimums (`sqlite_busy_timeout_ms` must be an integer of at least 0) but no page states any default value for these three keys (`rg -n "5000|30000" docs/21_rag` returns no match).

Which defaults are reachable:
- `scripts/rag/pipeline.py:123-127` copies the four resolved values into `self._rag_db_path`, `self._sqlite_vec_so`, `self._sqlite_timeout`, `self._sqlite_busy_timeout_ms` with the comment "DB settings stored for augment(); used when db_path is provided explicitly", and `augment()` passes all four to `RagDatabaseConnection` (`:219-224`).
- `scripts/rag/pipeline.py:219` is the only production construction of `RagDatabaseConnection` (`rg -n "RagDatabaseConnection\(" scripts` returns that one match); the remaining matches are `tests/rag/test_db_connection.py:29,46,55,63,71,90,103,106,118,130` and a patch target in `tests/rag/test_pipeline_refiner_fallback_counters.py:72`.
- Therefore `scripts/rag/db_connection.py:25-27`'s defaults are exercised only by tests, and they disagree with the db layer the same way `config_resolution.py` does.
- `RagDatabaseConnection.__enter__` (`scripts/rag/db_connection.py:45-50`) raises `ValueError` when neither `rag_db_path` nor `db_config` is supplied, with the docstring note at `:31-36` that the class "resolves no configuration file" - the class's design intent is that the owning process supplies the values.

The two inert fields:
- `scripts/rag/models_config.py:36-37` - `embed_retry: int`, `embed_workers: int` on `RagConfigImpl`; `scripts/shared/types.py:107-108` requires them on the `RagConfig` protocol; `scripts/rag/config_resolution.py:95-96` supplies defaults `3` and `4`.
- Attribute reads (`rg -n "\.embed_retry|\.embed_workers" scripts`) return nothing; the only production reads are dict reads in ingestion: `scripts/rag/ingestion/ingester.py:169` `int(cfg["embed_retry"])` and `:170` `int(cfg.get("embed_workers", 4))`, used at `:181` and `:403`.
- `scripts/rag/llm_client.py` - zero matches for `retry` or `workers`: the query pipeline's embedding path (`get_embedding`, called from `scripts/rag/stages/search.py`) has no retry policy and no concurrency of its own; the search stage's fan-out concurrency is a module constant, `scripts/rag/stages/search.py:28 _EMBED_CONCURRENCY = 8`.
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:72-73` carries `embed_retry: int = 3` and `embed_workers: int = 4` on the MCP-side `RagPipelineConfig`, and `config/rag_pipeline_mcp_server.toml` contains neither key, so on the query side these fields travel from the DTO default through `resolve_rag_config` into `RagConfigImpl` and are read by nobody.
- `scripts/shared/config_validator.py:34-35` validates both keys with a minimum of `1`, and `config/ingester.toml:53-54` sets `embed_retry = 3`, `embed_workers = 1` - a shipped value that differs from both built-in defaults.
- `tools/_contract_manifests.py:96-124` pins `RagConfigImpl` to `config/ingester.toml` and lists `embed_retry`/`embed_workers` as *not* excluded for that contract (they are excluded only for the `config/rag_pipeline_mcp_server.toml` contract at `:100`), which is the tooling's statement that these two keys belong to the ingestion DTO.

Cross-boundary check: `scripts/agent/production_config_validator.py:278-283` already hard-requires a non-empty `sqlite_vec_so` for processes that open the rag or session databases, so the vec path has a validator but the rag-side resolver still falls back to a hardcoded literal instead of failing.

## Problem
- Three numbers are declared twice inside the rag layer with values that contradict the db layer that consumes them: `5`/`5000` at `scripts/rag/config_resolution.py:93-94` and `scripts/rag/db_connection.py:26-27`, versus `30`/`30000` at `scripts/db/config.py:46-47` and `scripts/db/helper.py:95-96`. A run whose config omits the keys silently gets a 6x shorter busy timeout than every shipped deployment, and nothing warns about the difference.
- The duplication is invisible in documentation: `docs/21_rag/rag_05_01-configuration-reference.md:68` states the accepted ranges but no page states a default, so a maintainer comparing two processes has no documented number to compare against.
- `RagDatabaseConnection`'s defaults are dead weight in production and misleading in review: the class's docstring (`scripts/rag/db_connection.py:31-36`) says the owning process supplies the values, and the only production caller does exactly that, yet the signature advertises rag-specific fallbacks that no caller uses.
- `RagPipeline` keeps four connection fields (`scripts/rag/pipeline.py:123-127`) purely to re-pass what it already holds in `self._cfg`, which makes the pipeline a second carrier of configuration it does not own.
- The two embedding fields present a false API: the protocol requires `embed_retry` and `embed_workers` on every rag config object, the query pipeline carries them into `RagConfigImpl`, and the query pipeline has no retry or worker-count behavior to use them, while the ingestion pipeline reads the same keys from a dict and bypasses the typed object entirely. A reader cannot tell which layer owns embedding retry.
- `config/ingester.toml:54 embed_workers = 1` differs from the `4` used by `scripts/rag/config_resolution.py:96`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:73`, and the ingestion fallback at `scripts/rag/ingestion/ingester.py:170` - four places holding a concurrency default where only one is authoritative.

## Reason for Change
- Behavior consistency: identical processes should not depend on which of two contradictory fallback sets a config file happens to omit.
- Layer ownership: connection tuning belongs to the db layer (`scripts/db/`), and embedding retry belongs to whichever pipeline actually implements retry.
- API honesty: protocol-required fields that no implementation reads are the same failure mode this batch reports elsewhere (`piprev004`).

## Implementation Intent
Three decisions, ordered by independence.

1. Connection defaults in the rag layer - make one owner (recommended: no rag-side fallback at all).
   - Option A (recommended): remove `sqlite_timeout` and `sqlite_busy_timeout_ms` from `_DEFAULTS_FOR_ALL` (`scripts/rag/config_resolution.py:93-94`) and require them the way `scripts/rag/config_resolution.py:167-186` requires `rag_db_path`, `llm_url`, and `embed_url`, so a missing key fails at load with the key name rather than resolving a value that contradicts the db layer. All four shipped config files already supply both keys, so no production behavior changes.
   - Option B: keep fallbacks but align them to the db layer's values (`30`, `30000`) by importing them from `scripts/db/config.py` rather than restating them, so the numbers cannot drift again.
   - Option C: keep the rag-side values and document them as an intentional difference; this requires a written reason, which does not exist today (`不明`, see Unresolved Questions).
2. `RagDatabaseConnection` signature (`scripts/rag/db_connection.py:22-29`):
   - Make `rag_db_path`, `sqlite_vec_so`, `sqlite_timeout`, `sqlite_busy_timeout_ms` required keyword arguments (the production caller already passes all four, `scripts/rag/pipeline.py:219-224`), or drop the four parameters in favor of a single `db_config`-style value object. Update the tests that rely on the defaults (`tests/rag/test_db_connection.py:29,46,90,103,106,118,130`) to pass explicit values in the same commit.
   - Keep the "resolves no configuration file" behavior and the `ValueError` at `:45-50`; that contract is tested at `tests/rag/test_db_connection.py:63`.
   - `scripts/rag/pipeline.py:123-127` may then read the values straight from `self._cfg` at the call site instead of caching four fields; that is a reduction, not a requirement of this issue.
3. The two embedding fields - owner decision:
   - Option A (recommended): keep them as ingestion-owned keys and remove them from the query-side surface - delete `embed_retry`/`embed_workers` from the `RagConfig` protocol (`scripts/shared/types.py:107-108`) and from `RagConfigImpl` (`scripts/rag/models_config.py:36-37`) and their resolver defaults (`scripts/rag/config_resolution.py:95-96`), leaving ingestion's dict reads (`scripts/rag/ingestion/ingester.py:169-170`) and the `RagPipelineConfig` fields (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:72-73`) - the latter must then also be deleted or documented as unused, because carrying them from the MCP config into the pipeline DTO would otherwise be pointless. This crosses the mcp_servers boundary, so it needs the same explicit approval as the `scripts/db` part.
   - Option B: wire them - make the query-side embedding path actually honor `embed_retry` (retry with exponential backoff, matching `docs/21_rag/rag_05_01-configuration-reference.md:54`'s description of "embedding retry (exponential backoff)") and replace `scripts/rag/stages/search.py:28 _EMBED_CONCURRENCY = 8` with the configured `embed_workers`. Wiring changes production behavior for every query and needs a benchmark or an explicit decision about why 8 becomes 4 (or 1, as `config/ingester.toml:54` ships).
   - Do not half-implement: keeping the fields while wiring nothing keeps the false API, and wiring only the retry while `_EMBED_CONCURRENCY` stays a constant leaves two owners of concurrency.

## Target Files or Areas
- `scripts/rag/config_resolution.py` (`:60-62`, `:72-103`, `:92-94`, `:95-96`, `:167-186`)
- `scripts/rag/db_connection.py` (`:22-29`, `:31-36`, `:45-50`)
- `scripts/rag/pipeline.py` (`:123-127`, `:219-224`)
- `scripts/rag/models_config.py` (`:36-37`), `scripts/shared/types.py` (`:107-108`) - embedding-field decision only
- `scripts/rag/ingestion/ingester.py` (`:169-170`, `:181`, `:403`) - read-only evidence; touched only under the embedding-field Option A/B
- `scripts/rag/stages/search.py` (`:28`) - touched only under embedding-field Option B
- `scripts/db/config.py` (`:45-47`, `:222-225`, `:238-240`), `scripts/db/helper.py` (`:88-98`) - read-only evidence; any change here crosses the `scripts/db` boundary and requires explicit owner approval
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` (`:72-73`) and `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` - only under the embedding-field decision
- `tests/rag/test_db_connection.py` (`:29,46,55,63,71,90,103,106,118,130`), `tests/rag/test_pipeline_refiner_fallback_counters.py` (`:72`), `tests/rag/test_rag_pipeline_stage.py` (`:42-43,71-72`), `tests/agent/test_rag_get_cfg.py` (`:34-35`), plus the suite that covers `resolve_rag_config` (`tests/rag/test_config_resolution.py`)
- `tools/_contract_manifests.py` (`:96-124`) - consistency check, edited only if the field set changes
- `docs/21_rag/rag_05_01-configuration-reference.md` (`:54`, `:68`)

## Required Changes
- Changes to `scripts/db/config.py` or `scripts/db/helper.py` are outside this issue's default blast radius: the rag review must obtain explicit owner approval before touching the `scripts/db` boundary, because agent, session, workflow, and crawler processes share those defaults.
- Under Option A for the connection keys, `_DTO_FIELDS` (`scripts/rag/config_resolution.py:60-62`) and the `RagConfig` protocol keep the fields; only the built-in fallbacks disappear, so the change is "missing key now raises" rather than "field removed".
- `tools/_contract_manifests.py:96-124` and `tools/check_contract_drift.py` must stay green after any field removal: the manifest lists `RagConfigImpl` keys against `config/ingester.toml`, and deleting `embed_retry`/`embed_workers` from the DTO while `config/ingester.toml:53-54` still ships them will fail that check unless the keys move into `excluded_keys`.
- Under the connection-key Option A, the error message must name the missing key and the config file, matching the style of `scripts/rag/config_resolution.py:181-186` and `scripts/db/config.py:222-225`.
- `docs/21_rag/rag_05_01-configuration-reference.md:68` must state the new behavior (required key versus default) and the effective value in the same commit as the code change.

## Constraints
- Do not change the effective production values: `30` and `30000` come from the shipped TOML files, and this issue must not alter those lines.
- Do not restate the `vec0.so` path a third time; if a shared constant is introduced it belongs in `scripts/db/` (owner approval) or in `scripts/shared/`, not in two rag modules.
- Do not change `SQLiteHelper`'s `check_same_thread` parameter or its row factory behavior (`scripts/db/helper.py:88-98`, `scripts/rag/db_connection.py:52-59`).
- Do not change `RagDatabaseConnection`'s "reads no configuration file" contract (`scripts/rag/db_connection.py:31-36`, `:45-50`), which `tests/rag/test_db_connection.py:63` pins.
- Do not retune `_EMBED_CONCURRENCY` in this issue without the wiring decision; it is the query pipeline's only concurrency control today (`scripts/rag/stages/search.py:28`).
- Keep the `rag must not import from agent or mcp_servers` contract intact (`PYTHONPATH=scripts uv run lint-imports`), and note that Option B's import of db-layer constants is inside the contract because `rag` already imports `db.config` and `db.helper` (`scripts/rag/db_connection.py:9-10`).

## Acceptance Criteria
- `rg -n "vec0\.so" scripts tools` returns at most one match, and `rg -n "sqlite_timeout: int = |sqlite_busy_timeout_ms: int = " scripts/rag` returns no match.
- After the chosen option, either `resolve_rag_config` raises a named-key `ValueError` when a shipped key is absent (Option A) or the rag layer imports the db-layer values instead of restating them (Option B); a test proves whichever behavior is chosen.
- `RagDatabaseConnection.__init__` no longer advertises rag-specific numeric fallbacks that no production caller uses, and `tests/rag/test_db_connection.py` passes with explicit values.
- The `embed_retry`/`embed_workers` decision is recorded: either the names are gone from `scripts/shared/types.py` and `scripts/rag/models_config.py` with the manifest updated, or `scripts/rag/llm_client.py` contains a retry implementation that reads `cfg.embed_retry` and a search stage that reads `cfg.embed_workers`.
- `uv run pytest tests/rag tests/agent/test_rag_get_cfg.py -q`, `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_contract_drift.py`, and `uv run python tools/check_module_size.py` stay green.

## Testing Expectations
- Before editing, write a probe test that calls `resolve_rag_config({})` and records the current resolved values (`5`, `5000`) as the documented baseline, so the change from a silent fallback to a named error is visible in the diff.
- Add the negative test for the chosen behavior: missing `sqlite_timeout` and missing `sqlite_busy_timeout_ms` each raise with the key name in the message (Option A), or a test asserting the resolved values equal the db-layer constants (Option B).
- Re-run `tests/rag/test_db_connection.py` unchanged in assertion count after making parameters required: 11 construction sites currently rely on defaults and each must gain explicit values, not be deleted.
- Under the embedding-field Option A, add a guard test in the repository's removal style (`tests/agent/test_rag_get_cfg.py:161-165`) asserting `embed_retry` is not an attribute of `rag.models_config.RagConfigImpl`, and confirm `tools/check_contract_drift.py` reports the new exclusion rather than a drift failure.
- Impact set: `uv run pytest tests/rag/test_db_connection.py tests/rag/test_config_resolution.py tests/rag/test_rag_pipeline.py tests/agent/test_rag_get_cfg.py tests/tools/test_check_contract_drift.py -q`.

## Documentation Impact
- `docs/21_rag/rag_05_01-configuration-reference.md:68`: state whether `sqlite_timeout` and `sqlite_busy_timeout_ms` are required keys or defaulted, and give the effective value; state the same for `sqlite_vec_so` next to its existing startup-requirement description.
- `docs/21_rag/rag_05_01-configuration-reference.md:54`: only under the embedding-field decision - the page currently describes embedding retry and `embed_workers` as ingestion keys, which is correct today; if the fields are removed from the query-side DTO the page must say so explicitly, and if they are wired the page must name the query-side consumer.
- `docs/21_rag/rag_01_system_overview.md:135,149`: only the wording that ties `sqlite_vec_so` to `config/ingester.toml` needs widening if the rag-side fallback is removed; the missing-file behavior description stays.
- Applies under the `docs/00_index.md` task-scope mapping for the `docs/21_rag/rag_05_01` and `rag_01` pages.

## Out of Scope
- The `rrf_k` constant's ownership and validation (`piprev007`).
- The refiner defaults that cross between `scripts/rag/pipeline_refiner.py:40-42` and `scripts/rag/config_resolution.py:86-88` (`piprev003`).
- The unused DTO and enum declarations (`piprev004`) - `embed_retry`/`embed_workers` are dataclass fields on a live class, not dead declarations.
- Changes to `scripts/db/` defaults themselves, which need separate owner approval for agent, session, workflow, and crawler processes.
- `_EMBED_CONCURRENCY`'s value (only its ownership changes under Option B).

## Dependencies
- `piprev003` (refiner defaults `refiner_max_tokens`/`refiner_max_chars_per_chunk`/`refiner_timeout` at `scripts/rag/config_resolution.py:86-88`) and `piprev007` (`rrf_k` at `:83`) both edit the same `_DEFAULTS_FOR_ALL` block; land these config-default issues as adjacent commits and re-verify line numbers before each edit, or fold them into one config-defaults commit if the owner prefers.
- `piprev004` may delete `RagConfigImpl`-adjacent DTOs in `scripts/rag/models_result.py` and `scripts/rag/models_data.py`; keep the deletions and this issue's field changes in separate commits so `tools/check_contract_drift.py` failures are attributable.
- `tools/_contract_manifests.py` is shared with the config-ownership tooling; coordinate the `excluded_keys` change with the owner of `tools/check_contract_drift.py`.
- The query-side `RagPipelineConfig` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:72-73`) belongs to the mcp_servers layer reviewed in the `mcpsrvrev*` batch; if those issues also touch these fields, sequence one before the other.

## Unresolved Questions
- Why the rag layer's fallbacks are `5`/`5000` while the db layer and every shipped config use `30`/`30000`: `不明`. No comment, ADR, or document explains the smaller values, and no test asserts them.
- Whether the query pipeline is meant to have embedding retry at all: `不明`. `docs/21_rag/rag_05_01-configuration-reference.md:54` describes retry with exponential backoff as an ingestion feature, and `scripts/rag/llm_client.py` has no retry code, while `scripts/shared/config_validator.py:34-35` validates the keys for every process.
- Whether `config/ingester.toml:54 embed_workers = 1` is a deliberate production setting or a stale value: `不明`. It contradicts the `4` used in three code locations.
- Whether the owner will approve changes to `scripts/db/config.py` / `scripts/db/helper.py` for Option B's shared constants: `不明`; those files are shared by agent, session, workflow, and crawler paths, so the review records them as requiring explicit approval rather than proposing an edit.

## AI Implementation Instruction
Do the `RagDatabaseConnection` part first, because it is contained inside `scripts/rag/`: make the four parameters required, update `tests/rag/test_db_connection.py` to pass explicit values, and verify with `uv run mypy scripts` (mypy reports every remaining construction that relied on a default) followed by `uv run pytest tests/rag/test_db_connection.py -q`. Then handle the `_DEFAULTS_FOR_ALL` block in a separate commit: implement Option A (remove `sqlite_timeout`/`sqlite_busy_timeout_ms` fallbacks, add the named-key error near `scripts/rag/config_resolution.py:167-186`), and run `uv run pytest tests/rag -q tests/agent -q` to confirm no test relied on the silent `5`/`5000` values. Stop and ask the owner before touching `scripts/db/`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, or the embedding-field question; the embedding-field decision changes a protocol used across layers and must not be inferred.

## Traceability
- Finding: duplicated and contradictory connection defaults inside the rag layer, plus protocol-required config fields no query-path code reads.
- Evidence: `scripts/rag/config_resolution.py:60-62,72-103,83,92-96,167-186`; `scripts/rag/db_connection.py:22-29,31-36,45-50,52-59`; `scripts/rag/pipeline.py:123-127,219-224`; `scripts/rag/models_config.py:36-37`; `scripts/shared/types.py:107-108`; `scripts/rag/ingestion/ingester.py:169-170,181,403`; `scripts/rag/stages/search.py:28`; `scripts/rag/llm_client.py` (zero `retry`/`workers` matches); `scripts/shared/config_validator.py:34-35`; `scripts/db/config.py:45-47,222-225,237-240`; `scripts/db/helper.py:88-98`; `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:72-73`; `scripts/agent/production_config_validator.py:278-283`; `config/agent.toml:12,19-20`; `config/rag_pipeline_mcp_server.toml:48,51,54`; `config/ingester.toml:43,46,49,53-54`; `config/crawler.toml:43,46`; `tools/_contract_manifests.py:96-124`; `tests/rag/test_db_connection.py:29,46,55,63,71,90,103,106,118,130`; `tests/rag/test_pipeline_refiner_fallback_counters.py:72`; `tests/agent/test_rag_get_cfg.py:34-35,161-165`; `docs/21_rag/rag_05_01-configuration-reference.md:54,68`; `docs/21_rag/rag_01_system_overview.md:135,149`.
- Related done work: `issues/done/20260926-072314_rewrite_dto_models_config_to_document_RagConfigImpl.md` (documents `RagConfigImpl` as the layered DTO), `issues/done/20260825_config_validators_duplicate_range_checks_issue.md` (validator duplication precedent).
- Related open issues: `piprev003`, `piprev004`, `piprev007`, `piprev014`.
