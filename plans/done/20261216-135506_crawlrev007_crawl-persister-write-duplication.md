# Issue 221007: `CrawlPersister` writes the same crawl payload twice and keeps import state nothing reads

**Type**: Internal improvement
**Path**: B

## Goal

- Make `CrawlPersister` build and write a crawl artifact in exactly one place, so the payload shape, the serialization option, the output-directory creation, and the structured log exist once, and delete the class attribute and the function-level import that no line reads.

## Priority

Medium

## Scope

- **In-Scope**:
  - `scripts/rag/ingestion/crawl_persister.py`: one private payload builder that holds the single 12-key literal, and one private write method that does the output-directory creation, the filename selection, the `orjson.dumps(..., option=orjson.OPT_INDENT_2)` call, and the `extra={"url", "source_type": ...}` log.
  - The deletions in the same file: the `self.CrawlJsonPayload` assignment, the three import-placement comments (`scripts/rag/ingestion/crawl_persister.py:22`, `scripts/rag/ingestion/crawl_persister.py:31`, `scripts/rag/ingestion/crawl_persister.py:52`), and the function-level `pipeline_utils` import. The third comment is the one that states the lazy import, so it is deleted with the import it describes; `tools/check_docstrings.py` is green for this file only through its existing baseline row.
  - Import placement: the four envelope constants move to the module-level first-party import block; `CrawlJsonPayload` stays in the `TYPE_CHECKING` block because it is annotation-only and the module already declares `from __future__ import annotations`.
  - The `.py`-as-code-block split, computed once in `save()` and reused by the payload.
  - The filename-timestamp decision, taken as `datetime.now(UTC)`, recorded as its own commit.
  - `tools/_contract_manifests.py`: the crawl artifact pair must name the builder as its `writer_symbol`, because `tools/check_contract_drift.py` extracts the writer keys only from a dict literal inside the mapped symbol.
  - `tests/rag/ingestion/test_crawl_persister_lang.py`: the characterization tests written before the refactor, the single-write-path routing test, and the timestamp test.
- **Out-of-Scope**:
  - The inline `frozenset({"en", "ja"})` copies in this file and the `auto` resolution rule — language-whitelist duplication (crawlrev002) owns both.
  - The `file://` prefix construction — already filed as ingestrev004.
  - Merging `content_extractor.py` and `language_resolver.py` — crawlrev011.
  - Chunk-side artifact naming, manifests, and generation pointers in `scripts/rag/ingestion/pipeline_utils.py`.
  - Which layer owns `save_http`'s `fetched_at` fallback — recorded under the crawl-session parameter-plumbing issue (crawlrev009).
  - `save`'s two guard branches (missing file, unreadable file): they stay in `save()`, and this Plan adds no tests for them.
- **Dependencies**: lands after the dead-`E402`-suppressions plan (crawlrev005), which already decided this file's import placement and does not touch the function-level `pipeline_utils` import; feeds crawlrev009, where a single write path is the natural place to pass a per-crawl timestamp; crawlrev012 owns the same filename claim in `scripts/rag/ingestion/crawler.py`'s module docstring, its argparse description, and the two documentation pages.
  - **Depends on**: `plans/20261216-071041_crawlrev005_dead-e402-suppressions.md` | phase all | that Plan's row for `scripts/rag/ingestion/crawl_persister.py` moves the first-party imports to the top block and deletes this file's two `# noqa: E402` pragmas and its false "avoid circular imports" comments; this Plan adds the four envelope constants to the same block, so the two rows must not be executed against each other's expected file state.

## Background

`CrawlPersister` is the module that writes the crawl artifact the chunk stage reads. Its two public save methods, `save()` for local files and `save_http()` for HTTP pages, each carry their own copy of the 12-key payload literal, the output-directory creation, the serialization call, and the structured log. The envelope helper `_crawl_envelope()` exists but both call sites still hand-copy its four keys into their own literal, so the helper removes no duplication. The class also assigns `self.CrawlJsonPayload` once, and no line in `scripts/` or `tests/` reads it. `_crawl_envelope()` re-imports four module objects on every saved page, justified by a comment claiming a circular import the import graph does not contain.

## Problem

- A change to the artifact payload — a new envelope key, a new content field, a serialization option — has to be applied to two literals, while the shape the reviewer reads is the `CrawlJsonPayload` TypedDict in `scripts/rag/ingestion/pipeline_utils.py`, so the code and the documented contract can drift apart.
- The four envelope keys are written twice inside one module even though the envelope helper exists.
- `self.CrawlJsonPayload` is dead state on a public class, and its name shadows the `CrawlJsonPayload` type, so a reader cannot tell whether the class exposes the payload type as a public surface.
- The function-level import is justified by a rationale the import graph disproves: `scan_import_graph.py` reports `rag.ingestion.crawl_persister` fan-in 2, fan-out 2, and no cycle touching the named modules, and `pipeline_utils.py` imports only `shared.logger` plus `rag.exceptions`, `rag.models_data`, and `rag.models_result`. There is no cycle to avoid.
- The `.py`-as-code-block rule is applied three times inside `save()`, on the envelope call and twice again in the payload literal, and the payload pair is the pair that decides what the artifact stores.
- The filename timestamp is naive and host-timezone dependent while the payload's `fetched_at` is UTC. The filename prefix is a de facto ordering key: `build_manifest()` sorts entries by `p.name`, and the chunk stage consumes that order, so two hosts (or a DST boundary) can produce filenames whose order does not match their recorded `fetched_at` order.
- `tools/check_contract_drift.py` resolves the crawl artifact contract from the dict literal inside the mapped `writer_symbol`. Moving the literal into a private builder without moving the mapped symbol leaves the writer key set empty, which is a drift finding and fails `test_main_returns_0_for_live_repository`.

## Reason for Change

- The ingestion batch handed the crawl-side cleanup of the module that actually writes the crawl artifact to this batch, so a later module merge does not carry two payload literals into a bigger file.
- The dead-`E402`-suppressions plan (crawlrev005) established the import-graph evidence that this module's two comments contradict; the comments and the function-level import are one decision, taken once.
- The payload-shape drift is the same class of problem as the docstring-versus-contract finding in ingestrev011: the contract a reviewer reads is not the thing the code enforces.

## Implementation Intent

- Keep the two public signatures, the skip guards, the log messages and levels, and both return types exactly as they are; the change is structural inside one class.
- Add a private builder that returns the single payload dict, and a private writer that takes the built payload plus the message and `source_type` the log needs, then does the directory creation, filename selection, serialization, and log, and returns the `Path`.
- Take the deletions before the extraction, as the issue's implementation instruction states, and run the ingestion test suite after each.
- Record the filename-timestamp decision as its own commit, separate from the write-path merge.

## Requirements

- `REQ-001`: Exactly one place in the crawler package writes a crawl artifact file (output-directory creation, filename selection, serialization, structured log), and both public save methods call it.
- `REQ-002`: The four envelope keys appear in one list, not in two copies of the 12-key payload literal.
- `REQ-003`: `tools/check_contract_drift.py` still resolves the crawl artifact writer keys, so the crawl pair's `writer_symbol` names the single builder.
- `REQ-004`: No `self.CrawlJsonPayload` assignment remains, no function-level `from rag.ingestion.pipeline_utils import` remains in `scripts/rag/ingestion/crawl_persister.py`, and the three false import-placement comments are deleted.
- `REQ-005`: The `.py`-as-code-block split is computed once in `save()` and the payload uses the computed values.
- `REQ-006`: The module uses one datetime idiom for "now", chosen deliberately, and the file-mtime conversion stays commented as what it is.
- `REQ-007`: Behavior is preserved at the artifact level: the written JSON keys, the filename format `yyyymmddhhmmss-{slug}-{hash8}.json`, both return types, the silent-and-zero / silent-and-None skip branches, the log messages and levels, and the `extra` fields.
- `REQ-008`: The payload shape is characterized by tests before the refactor, and a test proves both save methods route through the private writer.

## Implementation Target Files

**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Modify | Add the characterization tests that compare the full written JSON object key-by-key for both save methods and pin the two log records, then the routing test that asserts both `save()` and `save_http()` call the private writer, then the timestamp test for the taken filename convention. | `REQ-006`, `REQ-007`, `REQ-008` / AC-6, AC-7, AC-8 | Read in Step 2: the file has no `caplog` usage, so the two log messages and levels are not pinned by any test; the named tests that must stay unmodified are `test_written_envelope_keys_come_from_the_canonical_constants` and `test_long_prefix_urls_produce_distinct_paths`, and `test_simulated_save_writes_one_file_per_url` also stays unmodified; `test_long_prefix_urls_produce_distinct_paths` asserts path inequality and the `.json` suffix only, so a UTC prefix does not change it; no test in the repository asserts the filename length or the prefix digits. | `itself`; the impact set in Tests | Verified |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Delete `self.CrawlJsonPayload` and the three import-placement comments, move the four envelope constants to the module-level first-party block, fold `_crawl_envelope()` into one private builder holding the single 12-key literal, extract the private write method called by both save methods, compute the `.py` split once, and take the UTC filename timestamp. | `REQ-001`, `REQ-002`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007` / AC-1, AC-2, AC-4, AC-5, AC-6 | Read in full in this cycle at the current HEAD: `self.CrawlJsonPayload` is at `scripts/rag/ingestion/crawl_persister.py:55`, the import it shadows is at `scripts/rag/ingestion/crawl_persister.py:53`, the function-level `pipeline_utils` import is at `scripts/rag/ingestion/crawl_persister.py:32-37`, and the three import-placement comments are at `scripts/rag/ingestion/crawl_persister.py:22`, `scripts/rag/ingestion/crawl_persister.py:31`, `scripts/rag/ingestion/crawl_persister.py:52`; the payload annotations resolve through the `TYPE_CHECKING` import at `scripts/rag/ingestion/crawl_persister.py:18` because the module declares `from __future__ import annotations`; the duplicated blocks are measured as 2 `orjson.dumps`, 2 `mkdir(parents=True`, and 3 lines carrying `if is_python else`; `scan_import_graph.py` reports fan-in 2, fan-out 2, and no cycle touching the named modules, so the function-level import is not load-bearing; the module writes no manifest, so the manifest responsibility stays with `pipeline_utils.py`; the file is 6778 B, under the 32768 B gate, and has no row in `tools/check_module_size_baseline.txt`; its `tools/check_docstrings_baseline.txt:207` row is the module docstring's missing em-dash separator, which this change does not touch. | `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `tools/_contract_manifests.py` | Modify | Point the crawl artifact pair's `writer_symbol` at the private builder, which collapses the two crawl rows into one row. | `REQ-003` / AC-3 | `tools/check_contract_drift.py` reads the writer keys only from a dict literal inside the mapped symbol or from a `**` expansion of a parameter annotated with a TypedDict defined in the same module; an experiment at HEAD moved the crawl payload literal into a private builder and the checker reported all twelve required keys as missing for `save` and `save_http`, while naming the builder resolved all twelve; the live-repository test `test_main_returns_0_for_live_repository` is the enforcement. `tools/generate_reference_table.py` imports only the shared helpers from this module, not the artifact pairs, so no generated block changes. | `tests/tools/test_check_contract_drift.py` | Verified |

## Reference Files

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Owns `ENVELOPE_SCHEMA_VERSION`, `ARTIFACT_TYPE_CRAWL`, `CREATED_BY_BY_TYPE`, `compute_crawl_generation_id`, `CrawlJsonPayload`, and `build_manifest()`'s sort by `p.name`; the envelope constants are imported, never redefined, and `_digest16()` is private, so the builder must call the public `compute_crawl_generation_id()` rather than the private digest. | `REQ-002`, `REQ-006` |
| `scripts/rag/ingestion/crawler.py` | `crawl_file()` propagates `save()`'s int, which pins `save()`'s return type. | `REQ-007` |
| `scripts/rag/ingestion/orchestrator.py` | `crawl_site()` uses `save_http()`'s returned `Path` and passes its own `fetched_at`, which pins the second return type and the caller-supplied value. | `REQ-007` |
| `tools/check_contract_drift.py` | Defines the static key extraction the manifest row must satisfy; the writer keys come from a dict literal inside the mapped symbol. | `REQ-003` |
| `tests/rag/ingestion/test_ingestion_freshness.py` | Parses the written crawl payload with `orjson.loads()` and asserts `etag` and `last_modified`, so it is the consumer of the unchanged payload shape; it does not use `read_crawl_json()`, which is used in `tests/rag/ingestion/test_crawl_persister_lang.py` and `tests/rag/ingestion/test_pipeline_utils_strict.py`. | `REQ-007` |
| `tests/rag/ingestion/test_crawler_targets_file.py` | Read-back only: it exercises `parse_targets_file()` and the file-to-`crawl_file` dispatch with a patched `crawl_file`, so no assertion in it depends on `save()`'s return value or on the filename. | `REQ-007` |
| `docs/21_rag/rag_01_system_overview.md` | Carries the artifact-name claim without `-hash8`; read-back only, the correction belongs to crawlrev012. | `REQ-007` |
| `docs/21_rag/rag_05_03-logging.md` | States the structured fields attached through `extra=`; it documents `source_type` only for the chunk stage with the value `file`, so `http` is not a documented value. | `REQ-007` |

## Acceptance Criteria

- `AC-1` (`REQ-001`): `rg -c "orjson.dumps" scripts/rag/ingestion/crawl_persister.py` is `1` and `rg -c "mkdir(parents=True" scripts/rag/ingestion/crawl_persister.py` is `1`.
- `AC-2` (`REQ-002`): the four envelope keys appear once in the file, so `rg -c '"schema_version"' scripts/rag/ingestion/crawl_persister.py` is `1`.
- `AC-3` (`REQ-003`): `uv run python tools/check_contract_drift.py` exits `0`, and `uv run pytest tests/tools/test_check_contract_drift.py -q` is green.
- `AC-4` (`REQ-004`): `rg -n "self\.CrawlJsonPayload" scripts` returns no hit, and `rg -n "CrawlJsonPayload" scripts/rag/ingestion/crawl_persister.py` shows one `TYPE_CHECKING` import plus two annotation uses with no `self.` assignment; no function-level `from rag.ingestion.pipeline_utils import` remains in the file.
- `AC-5` (`REQ-005`): `rg -c "if is_python else" scripts/rag/ingestion/crawl_persister.py` is `0`, and the payload uses the values computed once.
- `AC-6` (`REQ-006`): the module has one `datetime.now(` call, it is tz-aware, and the mtime conversion is commented as a `stat()` conversion.
- `AC-7` (`REQ-007`): `test_written_envelope_keys_come_from_the_canonical_constants`, `test_long_prefix_urls_produce_distinct_paths`, `test_simulated_save_writes_one_file_per_url`, `test_skip_branches_return_none_and_write_nothing`, and `test_normal_path_returns_existing_path` pass unmodified; `uv run pytest tests/rag/ingestion -q` is green and `uv run pytest tests/rag -q` matches the 1050 passed baseline recorded at HEAD.
- `AC-8` (`REQ-008`): the new characterization tests pass, and the mutation check that deletes the `hash8` suffix makes `test_long_prefix_urls_produce_distinct_paths` fail.
- `AC-9`: `uv run mypy scripts` is green at 512 source files (the baseline at HEAD; the issue's 516 is stale), `uv run ruff check` is green with no new suppression, and `PYTHONPATH=scripts uv run lint-imports` keeps the 10 contracts.
- `AC-10`: `diff-cover` reports at least 90 percent on the changed lines of `scripts/rag/ingestion/crawl_persister.py`; the file's 92 percent baseline with the two uncovered `save()` guard branches is unchanged by this Plan, which adds no test for those branches.

## Tests

- `REQ-008`: before any behavior-bearing change, add to `tests/rag/ingestion/test_crawl_persister_lang.py` two tests that capture the full written JSON object and compare it key-by-key, one per save method, and two `caplog` assertions that pin the message text and level of the `saved local file` and `saved` records with the `url` and `source_type` fields. These are the characterization of the current behavior; they run against the unmodified file first.
- `REQ-001`: add one test that monkeypatches `CrawlPersister._write_crawl_payload` and asserts both `save()` and `save_http()` route through it; this is the assertion that stops a third copy from appearing later.
- `REQ-006`: add one test that patches the module's `datetime` to a fixed tz-aware value in a non-UTC offset and asserts the filename prefix is the UTC rendering; it is added in the timestamp commit, not in the merge commit.
- `REQ-003`: `uv run pytest tests/tools/test_check_contract_drift.py -q`, which contains the live-repository exit-code test that fails if the payload literal moves without the manifest row.
- `REQ-007`: keep the named tests unmodified; the mutation check on `hash8` confirms the filename contract is tested before the timestamp decision is made.
- Impact set from the consumer scan (testmon recorded candidates that execute the module): `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_crawler_config_validation.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_retry_boundary.py`, `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_ingestion_freshness.py`, `tests/rag/ingestion/test_robots.py`.
- `REQ-006`: because the prefix change moves file names, run `uv run pytest tests/rag -q`, not only `tests/rag/ingestion`, since `tests/rag/ingestion/test_ingestion_freshness.py` and the chunk-stage tests consume artifact filenames end to end.

## Documentation Impact

- No `docs/*.md` change in this Plan. The artifact-name statements that omit `-hash8` are already collected by crawlrev012, whose scope covers the module docstring, the argparse description, and the two documentation pages; this Plan hands them over rather than editing them, so the docstring, the CLI description, and the documentation pages are corrected in one place.
- One clause is added by crawlrev012, not here: the artifact-name statement must name the timezone of the `yyyymmddhhmmss` prefix, because this Plan records the prefix as a UTC value. The task row in `docs/00_index.md` "Document References by Task" that owns this is the `scripts/rag/ingestion/crawler.py` changes / API reference row.
- `docs/21_rag/rag_05_03-logging.md` read-back: `source_type` is documented only as the chunk-stage field with the value `file`; the crawler's `http` value is not documented, so no documentation statement is changed by this Plan. `REQ-007` keeps the fields unchanged.

## Assumptions

- The two public return conventions stay: `save()` returns `int` because `crawl_file()` propagates it, and `save_http()` returns `Path | None` because `crawl_site()` uses the path.
- No repository-external script reads `CrawlPersister.CrawlJsonPayload`; this is an assumption, not a verified fact, and it is the basis for the deletion (`REQ-004`).
- The filename prefix is treated as an ordering key, on the evidence that `build_manifest()` sorts by `p.name` and the chunk stage consumes that order (`REQ-006`).
- The `.py`-as-code-block rule stays independent of the chunker's code detection; the crawler decides the representation, the chunker applies code chunking.
- Step 8b judgments for the two post-freeze overlap findings: both are compatible, so the table stays `Frozen`. On `scripts/rag/ingestion/crawl_persister.py`, the four Plans change different parts of the same module: the language-whitelist plan reads the imported constant inside the two skip guards and keeps the `WARNING` messages, the return values, and the skip contract, which `REQ-007` pins and which this Plan leaves in the public methods; the dead-config-parse-duplication plan changes only how `rag_src_dir` reaches the instance, and this Plan's write path reads that same instance state; the dead-`E402`-suppressions plan owns the import block, which is the recorded dependency. On `tests/rag/ingestion/test_crawl_persister_lang.py`, the language-whitelist plan and this Plan both add tests without modifying existing ones, and the config-parse plan changes only the five `CrawlPersister({...})` call shapes with the values unchanged, so the three change sets do not contradict each other; the tests this Plan adds must use the construction form that plan defines, which is why the ordering is recorded as a dependency rather than as a conflict.
- No plan in this batch writes a manifest for the crawl artifact, so `REQ-001`'s single write path covers the artifact file only; the issue's sentence about moving the manifest write is not applicable to this module, which contains no manifest code.
- Step 3a cycle findings (this cycle):
  - `Source issue` corrected to `issues/done/20261214-221007_crawlrev007_crawl-persister-write-duplication.md`, the path the file is at now.
  - Re-verified against source at the current HEAD `d7e99d625b023b0a8c60392fed650058afff1efb`, while the recorded evidence revision is `5cd716dbeaf52aa531244ef5fe6a1c0f700a29c1`: the file is 177 lines and 6778 B, `self.CrawlJsonPayload` is at `scripts/rag/ingestion/crawl_persister.py:55` with its comment at `scripts/rag/ingestion/crawl_persister.py:52`, the function-level `pipeline_utils` import is at `scripts/rag/ingestion/crawl_persister.py:32-37`, the `TYPE_CHECKING` import is at `scripts/rag/ingestion/crawl_persister.py:18`, and the module declares `from __future__ import annotations` at `scripts/rag/ingestion/crawl_persister.py:7`. `scan_import_graph.py` prints fan-in 2, fan-out 2, and no cycle, so the lazy import is not load-bearing.
  - Corrected claim: the plan named two import-placement comments; there are three. The third is `scripts/rag/ingestion/crawl_persister.py:31`, which states that `pipeline_utils` is imported lazily, so it is deleted together with the import it describes. The inline `# noqa: E402` comments at `scripts/rag/ingestion/crawl_persister.py:24` and `scripts/rag/ingestion/crawl_persister.py:25` belong to the archived dead-`E402`-suppressions plan and are not re-done here.
  - Measured `rg` counts at HEAD, before the change: `orjson.dumps` 2, `mkdir(parents=True` 2, `"schema_version"` 3, `if is_python else` on three lines (`scripts/rag/ingestion/crawl_persister.py:92`, `scripts/rag/ingestion/crawl_persister.py:99`, `scripts/rag/ingestion/crawl_persister.py:100`), and two `datetime.now(` calls with three datetime idioms counting the `stat()` conversion at `scripts/rag/ingestion/crawl_persister.py:85`. The acceptance-criteria counts are post-change expectations, so they are consistent with the measurements.
  - Corrected claim: `tests/rag/ingestion/test_ingestion_freshness.py` does not read the artifact through `read_crawl_json()`; it parses the written file with `orjson.loads()` at `tests/rag/ingestion/test_ingestion_freshness.py:90` and asserts `etag` and `last_modified` at `tests/rag/ingestion/test_ingestion_freshness.py:92` and `tests/rag/ingestion/test_ingestion_freshness.py:93`. `read_crawl_json()` is used in `tests/rag/ingestion/test_crawl_persister_lang.py:85` and `tests/rag/ingestion/test_pipeline_utils_strict.py`.
  - Corrected claim: `tests/rag/ingestion/test_crawler_targets_file.py` calls `parse_targets_file()`, not `parse_targets()`, and its dispatch test patches `crawl_file`, which confirms the plan's read-only judgment for that module.
  - Corrected claim: the `ast-grep` reading recorded one instantiation plus six constructions in tests. Measured at HEAD there are 6 `CrawlPersister(` constructions in total: `scripts/rag/ingestion/crawler.py:112` plus five in `tests/rag/ingestion/test_crawl_persister_lang.py`, which is the count the config-parse plan's five call shapes refers to.
  - Corrected claim: `vulture --min-confidence 60` reports three items for this module, the class and both save methods, not only `save`. `--min-confidence 80` reports nothing, as recorded.
  - Re-verified gates at the current HEAD: `uv run pytest tests/rag/ingestion -q` is 514 passed, `uv run mypy scripts` is green at 512 source files, `PYTHONPATH=scripts uv run lint-imports` keeps 10 contracts, `uv run bandit -c pyproject.toml -q -r scripts/rag/ingestion/crawl_persister.py` reports 0 findings, `uv run radon cc -s -a` matches the recorded grades, `tests/rag/ingestion/test_crawl_persister_lang.py` has no `caplog` usage, no test in the repository asserts the two log messages, the filename length, or the prefix digits, `url_to_slug()` truncates at 80 characters with no direct test anywhere, `tools/check_module_size_baseline.txt` has no row for this file, `tools/check_docstrings_baseline.txt:207` is its `missing separator` row, `tools/generate_reference_table.py` imports only the shared helpers of `tools/_contract_manifests.py`, no test asserts the pair count, `.importlinter` names no contract covering `pipeline_utils`, and its contracts are package-level forbidden contracts. Not re-measured this cycle: `uv run pytest tests/rag -q` at 1050 and the file's 92 percent coverage, which require a full-suite and coverage run; they are carried as recorded measurements.
  - Citation correction from this cycle's `tools/check_plan_citations.py` run: the `test_ingestion_freshness.py` line cited for `orjson.loads()` was `:87`, which is `assert len(files) == 1`; the parsing call is at `tests/rag/ingestion/test_ingestion_freshness.py:90`. The corrected citations above are the ones the generated documents use. All other cited lines read back as claimed.
  - `AC-5` form note: `rg -c "if is_python else"` is `3` at HEAD and the acceptance criterion expects `0` after the change, so the single computation cannot be written as one ternary, which would still match the pattern. `REQ-005` is satisfiable only by computing the pair once through an `if`/`else` statement and using the computed values in the payload; the generated procedure states this form explicitly.
  - Impact-set count verified: the eight modules listed in Tests are eight modules at HEAD, two importing `scripts/rag/ingestion/crawl_persister.py` directly (`tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_crawler_integration.py`) and six reaching it through `scripts/rag/ingestion/crawler.py` or `scripts/rag/ingestion/orchestrator.py`, which is the basis for the Medium blast radius in Affected areas.
  - Re-measured `uv run pytest tests/rag -q` at the current HEAD: 1050 passed, matching the recorded baseline. The file's 92 percent coverage figure was not re-measured this cycle because it needs a full coverage run; it is carried as a recorded measurement.
  - `uv run ruff format --check` at the current HEAD reported one file, `tests/tools/test_append_plan_work_items.py`, which is the previous cycle's tool-test change and not a target row of this Plan; the formatted file is green now. This Plan's two code rows are unaffected.
  - Confirmed read-only documentation claims: `docs/21_rag/rag_01_system_overview.md` states the artifact name without `-hash8` at `docs/21_rag/rag_01_system_overview.md:56` and `docs/21_rag/rag_01_system_overview.md:83`, which crawlrev012 owns; `docs/00_index.md` "Document References by Task" does contain the `crawler.py` changes / API reference row that the Documentation Impact section names; `docs/21_rag/rag_05_03-logging.md` documents `source_type` only as the chunk-stage field with the value `file` at `docs/21_rag/rag_05_03-logging.md:42`, so the crawler's `http` value recorded by `scripts/rag/ingestion/crawl_persister.py:175` is not a documented value and no documentation statement changes.
  - Structural correction for the step-to-row mapping: `tools/append_plan_work_items.py` counts citations from `## Implementation steps` body lines only, and Phase 4 named no path while Phase 7 named this manifest path only as a deploy note, so the plan cited row 3 in step 7 alone, outside the release unit's `Phases: 3, 4`, which the tool reported as a finding. Phase 4's body line now names `tools/_contract_manifests.py`, and Phase 7's hand-off line names the row instead of the path, so the mapping reads steps 1 and 3 for row 1 and row 2's document and step 4 for row 3. Steps 2 and 5 name the rows in their headings only, so the tool's Work Items rows do not list them; both carry out file modifications and are recorded `In Progress`.
  - Overlap re-run at the current HEAD reports one finding for this plan, `scripts/rag/ingestion/crawl_persister.py` against `crawlrev011`. The two recorded findings name plans now in `plans/done/` whose procedure documents have not been executed, so those judgments stay in force. New judgment for `crawlrev011`: its row for this file changes only the `auto` branch, which is a different region from the builder and the write path, so the two designs are compatible; `crawlrev011` lists `tests/rag/ingestion/test_crawl_persister_lang.py` as read-only evidence, so no test-file overlap remains.
  - `check_evidence_freshness.py` reports two uncommitted files this plan cites, the archived `crawlrev005` plan and `tools/TOOL_DESCRIPTIONS.md`; both are pending-commit artifacts of the previous cycle and clear at commit. No cited claim drifted.

## Unknowns

| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False unless noted) |
|---|---|---|---|---|
| UNK-01 | Is the `yyyymmddhhmmss` filename prefix meant to be a sort key at all, given that nothing parses it? | No document records the intent; the code stores no timezone with it | Recommendation recorded and taken: treat it as a sort key and use `datetime.now(UTC)`, because `build_manifest()` sorts by `p.name` and the payload's `fetched_at` is already UTC. Compatibility impact of the alternative (keep naive local time with a comment): file names sort by host timezone while the recorded `fetched_at` does not, so a manifest built from two hosts can order entries differently from their own timestamps | False |
| UNK-02 | Is `self.CrawlJsonPayload` intended to expose the payload type as a public attribute for external scripts? | No caller reads it inside the repository; no document states a public surface | Recommendation recorded and taken: delete it (`REQ-004`). Compatibility impact of the alternative: an external script that reads the attribute breaks, and the attribute name shadows the `CrawlJsonPayload` type | False |
| UNK-03 | Should the two save methods converge on one return type? | No document states the CLI exit-code meaning of `save()`'s `int` | Recommendation recorded and taken: keep both types (`REQ-007`), because `crawl_file()` propagates the `int` and `crawl_site()` uses the `Path`. Compatibility impact of the alternative: `tests/rag/ingestion/test_crawler_targets_file.py` and the CLI exit-code meaning change, which is a behavior change this Plan excludes | False |
| UNK-04 | Should `save()` compute the `.py`-as-code-block split with the helper the chunk stage uses? | No document states whether the crawler's rule is intentionally independent | Recommendation recorded and taken: keep it independent (`REQ-005` computes it once inside `save()` only). Compatibility impact of the alternative: the crawler's representation decision would depend on the chunker's code detection, which is a cross-stage coupling the consumer scan does not show | False |
| UNK-05 | Does the payload literal's move to a private builder require the manifest row, or should the writer symbols stay on the two public methods? | The checker resolves keys only inside the mapped symbol, so the choice is decided by the tool rather than by a document | Recommendation recorded and taken: move the mapped symbol to the builder (`REQ-003`), because keeping the public symbols while the literal moves fails the live-repository test. Compatibility impact of the alternative: keeping the literal in both public methods contradicts `REQ-002` | False |

## Affected areas

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/_contract_manifests.py` | Modify | Low | 2 | High (100% single author) | not applicable (not rsynced) |

Blast radius basis (author judgment, supplied to `tools/fill_affected_areas.py --blast` in this cycle): the module row is Medium because two production callers reach it and 8 test modules execute it through testmon; the two other rows are Low because one carries test-only additions and the other changes a mapped symbol value without changing the checker's logic. Churn and Bus Factor are the tool's mechanical columns, measured at HEAD `5cd716dbeaf52aa531244ef5fe6a1c0f700a29c1`. Module size measured against the 32768 B gate: `scripts/rag/ingestion/crawl_persister.py` is 6778 B with 25990 B of headroom, so no split row is required. `tools/` is not rsynced by `deploy/deploy.sh`, so the manifest row needs no deploy action; `scripts/` and `tests/` are rsynced as a whole and no `cp` line changes.

## Design

- Single write path (`REQ-001`): one private method owns the output-directory creation, the filename selection through `make_crawl_filepath()`, the serialization, and the structured log. It takes the built payload plus the log message and `source_type`, because the two public methods keep different message text (`saved local file` and `saved`) and different `source_type` values, and those are the values the record carries. The `WARNING` logs in the two skip guards stay with their guards in the public methods, because a skipped page writes no file and therefore does not reach the write path.
- Single payload builder (`REQ-002`): the issue's Option A is taken, with the builder holding the dict literal rather than receiving it as an argument. The reason is `tools/check_contract_drift.py`: it collects the writer key set from a dict literal inside the mapped `writer_symbol`, or from a `**` expansion whose operand is a parameter annotated with a TypedDict defined in the same module. Spreading `_crawl_envelope()`'s `dict[str, str]` result is not resolvable by the checker, so the shape requirement and the contract check can only both hold when the literal lives in one function and the manifest names that function.
- `CrawlJsonPayload` stays annotation-only in the `TYPE_CHECKING` block; the four envelope constants become module-level runtime imports. The import-graph evidence (`scan_import_graph.py`: fan-in 2, fan-out 2, no cycle) shows the lazy import is not required, and no `.importlinter` contract covers `pipeline_utils`; the ten contracts are all package-level forbidden contracts, so moving the import to the top block cannot break one.
- `save()` keeps its two guard branches and the mtime conversion, with the comment corrected to name the conversion as what it is (`REQ-006`); `save_http()` is converted first because its body is the simpler one, as the issue's instruction states.
- Call-graph tooling: `pyan3` produced no edges for this module or for `pipeline_utils.py`, and `pydeps` returned an empty dependency map for the single-file target, so the import graph from `scan_import_graph.py` and the `rg` consumer scan are the recorded evidence. `universal-ctags` is not installed, so the symbol index was not run; `ast-grep --pattern 'CrawlPersister($$$)'` found one instantiation, `crawler.py`, plus six constructions in tests.
- Predictable fallout check: module size 6778 B, under the 32768 B gate, so no split row; no covered instruction file gains text, so no skill-size row; no pinned count found — `tools/_contract_manifests.py` has no test asserting its pair count, and no test asserts a filename length; no tool is added or removed, so `tools/TOOL_DESCRIPTIONS.md` is unchanged; no generated-reference block changes, because `tools/generate_reference_table.py` reads only the shared helpers of the manifest module. `tests/` taxonomy: `tools/check_test_taxonomy.py` classifies only `tests/agent` and `tests/shared`, so `tests/rag/ingestion/` needs no baseline entry.
- Validation quality baseline at the current HEAD: `radon cc` reports `save()` at B (10), `save_http()` at B (6), the class at A (5), `_crawl_envelope()` at A (1); `vulture --min-confidence 80` reports nothing for the module, which disconfirms any expectation that the tool flags the function-level import, and `--min-confidence 60` reports three items, the class plus both save methods, which is the call-graph limit of the tool, not a dead symbol; `bandit -c pyproject.toml` reports 0 findings for the single file.

## Implementation steps

1. **Phase 1: Characterization before the refactor** (`tests/rag/ingestion/test_crawl_persister_lang.py`, row 1)
   - [ ] Add the two full-payload key-by-key comparison tests, one per save method, and the two `caplog` assertions that pin the message text, level, `url`, and `source_type` for the file and HTTP records (`REQ-007`, `REQ-008`). Run them against the unmodified `scripts/rag/ingestion/crawl_persister.py` and record the result as the locked behavior.
2. **Phase 2: Deletions** (`scripts/rag/ingestion/crawl_persister.py`, row 2)
   - [ ] Delete the `self.CrawlJsonPayload` assignment and its comment, and delete the three import-placement comments (`REQ-004`). Run `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` after the deletion.
   - [ ] Move the four envelope constants to the module-level first-party import block, keep `CrawlJsonPayload` in the `TYPE_CHECKING` block, and delete the function-level import (`REQ-004`). Run the same test module again.
3. **Phase 3: Single write path** (rows 1 and 2)
   - [ ] Add the private builder holding the single 12-key literal and the private write method in `scripts/rag/ingestion/crawl_persister.py` (row 2), convert `save_http()` first, then `save()`, and compute the `.py` split once inside `save()` (`REQ-001`, `REQ-002`, `REQ-005`).
   - [ ] Add the routing test that asserts both save methods call the private writer in `tests/rag/ingestion/test_crawl_persister_lang.py` (row 1, `REQ-008`) and run `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q`.
4. **Phase 4: Contract manifest row** (row 3: `tools/_contract_manifests.py`)
   - [ ] Point `tools/_contract_manifests.py`'s crawl artifact pair's `writer_symbol` at the builder and collapse the two crawl rows into one (`REQ-003`), committed together with Phase 3 as the release unit below.
   - [ ] Run `uv run python tools/check_contract_drift.py` and `uv run pytest tests/tools/test_check_contract_drift.py -q`.
5. **Phase 5: Filename timestamp decision** (rows 1 and 2)
   - [ ] Take the decision as its own commit, not as part of the write-path merge: use `datetime.now(UTC)` for the filename prefix, and comment the `stat()`-based value as the file-mtime conversion it is (`REQ-006`).
   - [ ] Add the fixed-offset timestamp test (`REQ-006`) and run `uv run pytest tests/rag -q`.
6. **Phase 6: Verification** (rows 1, 2 and 3)
   - [ ] Run `uv run ruff format --check`, `uv run ruff check`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`, and `uv run python tools/check_contract_drift.py`.
   - [ ] Run the impact set listed in Tests, the mutation check on `hash8`, then the full-suite coverage run and `diff-cover` with `--fail-under=90` (`AC-10`).
   - [ ] Read back the acceptance-criteria `rg` counts (`AC-1`, `AC-2`, `AC-4`, `AC-5`, `AC-6`) and confirm `docs/21_rag/rag_05_03-logging.md`'s `source_type` statement is still true.
7. **Phase 7: Deployment hand-off** (rows 1, 2 and 3)
      - [ ] Hand off to `skills/deploy/SKILL.md`: `scripts/` is rsynced as a whole, `tools/` and `tests/` are not deployed by `deploy/deploy.sh`, and the manifest module in row 3 is used by the repository-side checker only, so no `cp` line changes. A `scripts/` change reaches the running ingestion path only after `tools/manage_binaries.py check` and the rebuild or process restart the skill requires; the freshness check is run before deploy. No persisted state is touched. The prerequisite is that the change is committed and pushed first, and deploying is the user's decision.
   - [ ] Record in the commit messages the option taken (Option A with the builder holding the literal), the manifest `writer_symbol` move, and the UTC filename decision, which is its own commit.

### Release units

**Unit**: the single write path and its contract manifest row | **Phases**: 3, 4 | **Reason**: `tests/tools/test_check_contract_drift.py`'s live-repository test resolves the crawl writer keys only inside the mapped `writer_symbol`, so Phase 3 alone leaves the writer key set empty and Phase 4 alone names a symbol that does not exist yet; neither phase passes validation on its own. Phase 1, 2, 5, 6, and 7 can be validated on their own.

## Validation plan

| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/crawl_persister.py` | Unit: full-payload key-by-key characterization, routing test, timestamp test | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q` | Green; the named tests pass unmodified |
| `scripts/rag/ingestion/crawl_persister.py` | Static shape checks | `rg -c "orjson.dumps"`, `rg -c "mkdir(parents=True"`, `rg -c '"schema_version"'`, `rg -c "if is_python else"`, `rg -n "self\.CrawlJsonPayload"` | `1`, `1`, `1`, `0`, no hit |
| `scripts/rag/ingestion/crawl_persister.py` | Type and lint gates | `uv run mypy scripts`, `uv run ruff check` | Green at 512 source files, no new suppression |
| `tools/_contract_manifests.py` | Live-repository contract check | `uv run python tools/check_contract_drift.py`, `uv run pytest tests/tools/test_check_contract_drift.py -q` | Exit `0`; the writer key set resolves against the builder |
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Mutation check | Delete the `hash8` suffix, run `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py -q`, restore | `test_long_prefix_urls_produce_distinct_paths` fails, proving the filename contract is tested |
| Consumer set | Impact-based execution | `uv run pytest tests/rag/ingestion -q`, then `uv run pytest tests/rag -q` | 514 passed and 1050 passed baselines hold |
| `scripts/rag/ingestion/crawl_persister.py` | Diff-scoped coverage | `uv run tox -e cov -- tests/`, then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | At least 90 percent on changed lines |

## Risks

- **Risk**: the payload literal is the risky half of the refactor, and a missing key surfaces as a characterization-test failure rather than as a type error. → **Mitigation**: Phase 1 writes the full-payload comparison before the refactor, and Phase 3 converts the simpler `save_http()` body first, stopping at the first failure.
- **Risk**: moving the literal into a private builder breaks the artifact contract check if the manifest row is missed. → **Mitigation**: the manifest row is in the same commit as the extraction, and `tests/tools/test_check_contract_drift.py`'s live-repository test is run at the end of Phase 3.
- **Risk**: the log fields and message text have no test coverage at HEAD, so the merge can silently change them. → **Mitigation**: Phase 1 adds `caplog` assertions before the log moves into the private method.
- **Risk**: the UTC filename prefix changes file names on non-UTC hosts and mixes conventions with artifacts already written. → **Mitigation**: the decision is its own commit, the affected files are new artifacts only, and the plan states the change as a visible artifact change rather than a side effect; documentation state is handled by crawlrev012.
- **Risk**: this Plan and the dead-`E402`-suppressions plan edit the same import block of the same file. → **Mitigation**: recorded as a sequencing dependency; this Plan adds the four constants and does not re-do the pragma deletions.
- **Risk**: `save()`'s guard branches stay uncovered at 92 percent, so a refactor that moves them is not detected by coverage. → **Mitigation**: the guards stay in `save()` and are not part of the changed-line set; the diff-cover gate covers the moved lines, and the plan adds no test for the guards by scope decision.
- **Risk**: `test_long_prefix_urls_produce_distinct_paths` depends on `url_to_slug()`'s 80-character truncation, which has no direct test anywhere. → **Mitigation**: the mutation check on `hash8` is run in Phase 5; the missing direct test is recorded here for the owner rather than added by this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: characterization tests in `tests/rag/ingestion/test_crawl_persister_lang.py` | Completed | — | — | Executed. Findings at HEAD, plan row 1 has no procedure document in this batch, so the test additions were executed from row 2's Companion test files section. Characterization tests ran against the unmodified file first and read 19 passed, recorded as the locked behavior. Baselines read back 530 for tests/rag/ingestion and 1112 for tests/rag against the recorded 514 and 1050. |
| 2 | Phase 2: deletions in `scripts/rag/ingestion/crawl_persister.py` | Completed | — | — | Executed. Finding, only one import-placement comment remains at crawl_persister.py line 27, so REQ-004's three comments read as one at execution, the other two having been deleted by crawlrev005 at 20fadc05c, which also moved the first-party block to the top. PLC0415 read 2 findings before the deletion and 0 after. |
| 3 | Phase 3: single write path and the routing test (release unit member) | Completed | — | — | Executed, save_http converted first. Finding, the three counted lines carry four ternary expressions, both on the envelope call line, so the single computation replaced four uses. The routing test is green and the builder is module-level, which is what lets the checker resolve the literal. |
| 4 | Phase 4: `tools/_contract_manifests.py` `writer_symbol` row (release unit member) | Completed | — | — | Executed in the same commit as the extraction, as the release unit requires. The crawl pairs are at tools/_contract_manifests.py lines 148-160 at HEAD, not 145-157. Before the change the checker reported 24 findings matching the recorded experiment, after it exits 0, and tests/tools/test_check_contract_drift.py reads 11 passed, matching the recorded baseline. |
| 5 | Phase 5: filename timestamp decision, its own commit | Completed | — | — | Executed as its own commit. Conflict recorded against AC-6, save_http's payload fallback stays by this plan's own decision, so the read-back shows 2 datetime.now calls, both tz-aware, not one. Taken reading is that no naive call remains. AC-10 read back 88.9 percent before the extra test recorded in row 2, then 100 percent, because the py split lines are inside the changed-line set and no test in the impact set writes a py file. |
| 6 | Phase 6: verification, mutation check, diff-cover | Completed | — | — | Executed. Gate green for the three changed files, ruff and format check, mypy 507 source files against the recorded 512, tests/rag/ingestion 533, tests/rag 1116, full filtered suite 19893 passed and 1 skipped, diff-cover 100 percent on the changed lines, lint-imports 10 contracts kept, bandit 0, check_docstrings 249 grandfathered with the crawl_persister row at line 204 not 207, file 6530 B not 6778 B. Mutation check on hash8 failed the named test as stated, then restored. AC-1, AC-2, AC-4, AC-5 read back as the criteria state, AC-6 as recorded above, and rag_05_03-logging.md still documents source_type for the chunk stage only, so the http value stays undocumented. |
| 7 | Phase 7: deployment hand-off | Completed | — | — | Not executed, deployment modifies shared infrastructure and needs user confirmation. Recorded for the hand-off, scripts is rsynced as a whole and tools is not deployed, so row 3 has no deploy action, and the change is committed and pushed before any deploy decision.; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-001605_02_scripts_rag_ingestion_crawl_persister.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261217-001605_03_tools__contract_manifests.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/done/20261214-221007_crawlrev007_crawl-persister-write-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-135506
- **Evidence revision**: 5cd716dbeaf52aa531244ef5fe6a1c0f700a29c1
- **Related target files**: `tests/rag/ingestion/test_crawl_persister_lang.py`, `scripts/rag/ingestion/crawl_persister.py`, `tools/_contract_manifests.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and AI Instruction step 3; the two duplicated directory-creation, serialization, and log blocks in `scripts/rag/ingestion/crawl_persister.py` were read in Step 2 | `scripts/rag/ingestion/crawl_persister.py` | 3 | AC-1 | the routing test in `tests/rag/ingestion/test_crawl_persister_lang.py`, `rg -c` read-back | Confirmed by repository evidence |
| REQ-002 | Required Changes and AI Instruction step 2; `_crawl_envelope()` exists but both call sites hand-copy its four keys | `scripts/rag/ingestion/crawl_persister.py` | 3 | AC-2 | the full-payload comparison in `tests/rag/ingestion/test_crawl_persister_lang.py`, `uv run python tools/check_contract_drift.py` | Confirmed by repository evidence |
| REQ-003 | Step 2 experiment: `tools/check_contract_drift.py` resolves writer keys only from a dict literal inside the mapped `writer_symbol`, and the experiment reported all twelve keys missing when the literal moved | `tools/_contract_manifests.py` | 4 | AC-3 | `uv run pytest tests/tools/test_check_contract_drift.py -q` | Derived from confirmed evidence |
| REQ-004 | Required Changes and AI Instruction step 1; `self.CrawlJsonPayload` is written once and never read in `scripts/` or `tests/`, and the import graph reports no cycle touching the named modules | `scripts/rag/ingestion/crawl_persister.py` | 2 | AC-4 | `tests/rag/ingestion/test_crawl_persister_lang.py`, the `rg` read-back | Confirmed by repository evidence |
| REQ-005 | Required Changes and AI Instruction step 4; the `.py` split is written twice inside `save()` | `scripts/rag/ingestion/crawl_persister.py` | 3 | AC-5 | `rg -c "if is_python else"` read-back, the existing file-branch tests in `tests/rag/ingestion/test_crawl_persister_lang.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes and AI Instruction step 5; the three datetime idioms in the file were read in Step 2, and `build_manifest()` sorts by `p.name` | `scripts/rag/ingestion/crawl_persister.py` | 5 | AC-6 | `rg -n "datetime.now("` read-back, `tests/rag/ingestion/test_crawl_persister_lang.py` | Confirmed by repository evidence |
| REQ-007 | Constraints; the log message text and level had no test at HEAD, so Step 1 read the file's assertions and found no `caplog` usage | `scripts/rag/ingestion/crawl_persister.py` | 1 | AC-7 | the characterization tests plus `uv run pytest tests/rag -q` against the 1050 passed baseline | Confirmed by repository evidence |
| REQ-008 | AI Instruction step 5, which orders the characterization tests before the refactor | `tests/rag/ingestion/test_crawl_persister_lang.py` | 1, 3 | AC-8 | the full-payload comparison, the routing test, the `hash8` mutation check | Explicit in issue |
| REQ-006 | Constraints, which keep the filename format unchanged; the timestamp test is the assertion of the taken convention | `tests/rag/ingestion/test_crawl_persister_lang.py` | 5 | AC-6 | the fixed-offset timestamp test | Derived from confirmed evidence |
| REQ-007 | Constraints; the named tests that must pass unmodified were read in Step 2, including `test_normal_path_returns_existing_path`'s `result.parent` assertion | `tests/rag/ingestion/test_crawl_persister_lang.py` | 1 | AC-7 | the named tests run unmodified | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-001605 -->
