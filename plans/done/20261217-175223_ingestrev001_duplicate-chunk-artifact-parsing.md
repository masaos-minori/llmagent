## Goal
- Make one `ingest_all` run read and validate each chunk file once: share one per-run memo of `read_chunk_json` results among the grouping stage, the group check, the embedding step and the failure-sidecar writer, and delete the one-line alias `RagIngester._read_chunk_json`, without changing any validation rule, rejection path or counter.

## Priority
High

## Scope
- **In-Scope**:
  - New `ChunkReadCache` in `scripts/rag/ingestion/pipeline_utils.py`: a thread-safe, run-scoped memo around the existing `read_chunk_json` keyed by path plus file identity, that also remembers a `ChunkFormatError` so a rejected file is not parsed again for its sidecar.
  - `ChunkGroupingStrategy`, `EmbeddingService` and `FileRouter` take the reader as an optional constructor argument (default: `read_chunk_json`), so every existing construction keeps working.
  - `RagIngester` builds one cache, passes it to the three collaborators, reads through it in `ingest_url_group`, clears it at the start and end of `ingest_all`, and no longer defines `_read_chunk_json`.
  - One statement of the chunk-index contiguity owner on the ingestion side, in the `ChunkGroupingStrategy.group` and `RagIngester.ingest_url_group` docstrings.
  - A counting regression test (new `tests/rag/ingestion/test_chunk_read_once.py`) and the re-pointing of the one test that calls `ingester._read_chunk_json`.
  - Intent-level updates of `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `rag_02_06_ingestion_pipeline-supporting-components.md` and `rag_02_07_ingestion_pipeline-utils.md`.
- **Out-of-Scope**: `read_chunk_json`'s strictness and the generation helpers (`validate_generation`, manifest and pointer lifecycle); `chunk_splitter.py`; the crawler modules; `scripts/db/`; the query-side pipeline; removing the contiguity rule itself; changing the signature of `ChunkGroupingStrategy.group` (Option A is not taken); `chunk_preparation.py`, which only forwards to `EmbeddingService.embed_and_store` and needs no change; the unreachable defensive branches in these modules (ingestrev008); where `.error.json` is written and whether its failure is observable (ingestrev009).
- **Dependencies**: should land before the unreachable-defensive-paths Plan (ingestrev008), which edits the same call boundaries; pairs with ingestrev009 on `FileRouter` (build-versus-write is settled there before the validated document feeds the sidecar); no dependency on `scripts/db/` or `scripts/mcp_servers/`. Related query-side pattern: piprev001 and piprev005 (an output no stage consumes).

## Background
`scripts/rag/ingestion/pipeline_utils.py` `read_chunk_json` (the strict reader: exact key set, envelope, per-field validation) is called from five production sites in the ingestion path at the evidence revision (the Issue names four; the fifth is the move-failure branch of `FileRouter.route`):
- `chunk_grouping.py` `ChunkGroupingStrategy.group`: one read per file, keeps only the `Path` in each group and discards the parsed `ChunkDocument`.
- `ingester.py` `RagIngester.ingest_url_group`: reads `chunk_files[0]`, then loops over all files and reads each again (N+1 reads) through the alias `_read_chunk_json`, and re-derives `ChunkGeneration` for each to compare with `first_key`.
- `embedding.py` `EmbeddingService.embed_and_store`: one read per file (called by `ChunkFactory.prepare`).
- `file_routing.py` `FileRouter.write_error_metadata`: one read per file routed to `failed/`; and `FileRouter.route`'s `shutil.move` failure branch reads the file once more to log its url.
- `pipeline_utils.py` `validate_generation` also reads each file, but it runs on the writer side (`chunk_splitter.py`) before the pointer flips, not in the ingestion path.

Step 2 corrections to the Issue's wording:
- Line numbers have drifted: `group` reads at `chunk_grouping.py:83`, the group check spans `ingester.py:330-377`, the alias is `ingester.py:468-470`, `embed_and_store` reads at `embedding.py:90`, `write_error_metadata` reads at `file_routing.py:279`.
- The Issue's call-site count (four) omits `file_routing.py:149`; the count of passes is `3N + 1` on the happy path as the Issue states.
- `chunk_preparation.py` has no read of its own (`ChunkFactory.prepare` only calls `EmbeddingService.embed_and_store`), so it is a reference row, not a target.
- `pipeline_utils.py` is a target here, not reference-only, because the cache belongs next to the reader it wraps.
- `RagIngester._read_chunk_json` has one non-test use set: the two reads in `ingest_url_group`; its one test caller is `tests/rag/ingestion/test_rag_ingester.py` (`test_a_read_is_not_refused_at_critical`), which calls it directly.
- The contiguity rule exists twice: `ingest_url_group` (`set(range(len(chunk_files)))`) and `validate_generation` (`sorted(indices) == list(range(len(indices)))`), the latter enforced on the writer side before the active pointer is switched, so a generation selected by `select_active_chunk_files` is already contiguous.
- `uv run mypy scripts` reports 503 source files and `tests/rag/ingestion` has 530 tests at HEAD `632771286`.

## Problem
- One `ingest_all` run performs `3N + 1` full read-and-validate passes for a group of N files, plus one more per rejected file for its sidecar and per failed move.
- The group re-check in `ingest_url_group` cannot answer differently from grouping for the production path (grouping keys by `ChunkGeneration`), so it only matters for callers that build groups themselves; it re-parses every file to learn it.
- Three call sites independently derive url, lang, etag, chunk_index and generation id from the same payload, so a change to the reader's contract is mirrored in each.
- `RagIngester._read_chunk_json` hides the shared reader behind a one-line alias that exists only for tests and the two reads.
- The contiguity rule has two owners and neither docstring says which stage enforces it on the ingestion side.

## Reason for Change
- Cost: JSON parse, envelope and field validation run several times per file over the whole `chunk/` directory.
- Drift: a change to the strict reader's contract must be mirrored at every re-read.
- Ownership: the stage that parses the artifact discards the result, so downstream stages have nothing validated to consume.
- Several unreachable defensive re-checks (ingestrev008) exist only because each stage re-parses; this Plan removes the cause first.

## Implementation Intent
Choose Option B of the Issue (a per-run read cache), recorded and taken in UNK-01, because it keeps `ChunkGroupingStrategy.group`'s return shape, `ingest_url_group`'s signature and `ChunkFactory`'s contract, so the five test modules that build groups from paths keep working. Add the cache next to `read_chunk_json`, wire it through the constructors with a default that preserves today's behavior, then delete the alias and add the counting test. The cache returns the same frozen `ChunkDocument` per file and re-raises a remembered `ChunkFormatError`, so rejection paths, reasons, warnings and sidecars are unchanged. The run owns the cache's lifetime: it is cleared at the start and end of `ingest_all`, so nothing outlives a run.

## Requirements
- `REQ-001`: Add `ChunkReadCache` to `scripts/rag/ingestion/pipeline_utils.py`: a callable that returns the same result as `read_chunk_json(path)`, parses a given file at most once per cache lifetime (keyed by path, `st_mtime_ns` and `st_size`, so an edited file is re-read), remembers a `ChunkFormatError` and re-raises it, is safe under the embedding thread pool (one lock around the memo), and offers `clear()`. It calls `read_chunk_json` by module-global name so a patch of `pipeline_utils.read_chunk_json` observes every parse.
- `REQ-002`: `ChunkGroupingStrategy`, `EmbeddingService` and `FileRouter` accept an optional `read_chunk` callable (default `read_chunk_json`) and use it at every read site, including `FileRouter.route`'s move-failure branch. Existing constructions with no argument behave exactly as today.
- `REQ-003`: `RagIngester` creates one `ChunkReadCache`, passes it to the three collaborators and reads through it in `ingest_url_group`; `RagIngester._read_chunk_json` is deleted; the cache is cleared at the start and at the end (including on error) of `ingest_all`.
- `REQ-004`: State on the ingestion side which stage owns chunk-index contiguity: `ingest_url_group` is the declared ingestion-side owner (it is the stage that sees a whole group and the only one callers outside grouping can reach); `validate_generation` is named as the writer-side check that makes the active generation contiguous before the pointer flips. The contiguity and group-consistency checks in `ingest_url_group` are kept (UNK-02) and gain a docstring sentence saying why grouping alone is not enough: the method is callable with groups built by other callers. No rule is removed.
- `REQ-005`: Behavior is unchanged: per-file `parse_failed` and `validation_failed` rejections still produce one `(path, reason)` entry, one per-file WARNING and one `failed/` move with a `.error.json` sidecar; `IngestionRunSummary` counters and `exit_code()` are identical; the unreadable-payload sidecar fallback survives; `read_chunk_json` is not weakened.
- `REQ-006`: A new test `tests/rag/ingestion/test_chunk_read_once.py` counts parses of `pipeline_utils.read_chunk_json` (patched with a delegating wrapper) for a two-file, one-URL group through `RagIngester.ingest_all` and asserts each file is parsed once; a second test asserts a rejected file is parsed once although both grouping and the sidecar need its result; a third asserts an edited file is re-read after the cache is cleared or its identity changes. The test that called `ingester._read_chunk_json` reads through the public path instead.
- `REQ-007`: Update the three docs intent-level: the stage sequence and what each stage receives (rag_02_04), the single validation point and the sidecar source (rag_02_06), which stages call the strict reader and the run-scoped memo (rag_02_07); remove the `RagIngester._read_chunk_json()` sentence from rag_02_04.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Add `ChunkReadCache` next to `read_chunk_json`; the cache is the one place a parse is memoized | REQ-001; AC-1, AC-2 | Verified: `read_chunk_json` at `pipeline_utils.py:240`; no cache exists; module is 18826 B under the 32768 B gate; `ChunkDocument` is a frozen dataclass (`scripts/rag/models_data.py:16`); the Issue lists this file as reference-only, which is corrected here (checked in Step 3) | `tests/rag/ingestion/test_chunk_read_once.py`, `tests/rag/ingestion/test_pipeline_utils_strict.py` | Verified |
| `scripts/rag/ingestion/chunk_grouping.py` | Modify | `ChunkGroupingStrategy` takes the reader; `group` reads through it; docstring states the contiguity ownership | REQ-002, REQ-004; AC-3, AC-5 | Verified: `ChunkGroupingStrategy` has no `__init__` and is built as `ChunkGroupingStrategy()` in `ingester.py:184` and in 20 test sites; `group` reads at `:83` (checked in Step 3) | `tests/rag/ingestion/test_chunk_grouping.py`, `tests/rag/ingestion/test_generation_lifecycle.py` | Verified |
| `scripts/rag/ingestion/file_routing.py` | Modify | `FileRouter` takes the reader; `write_error_metadata` and the move-failure branch of `route` read through it | REQ-002, REQ-005; AC-3, AC-5 | Verified: reads at `file_routing.py:149` (move failure) and `:279` (sidecar), both catch `ChunkFormatError`; the unreadable fallback stays (checked in Step 3) | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `scripts/rag/ingestion/embedding.py` | Modify | `EmbeddingService` takes the reader; `embed_and_store` reads through it | REQ-002, REQ-005; AC-3 | Verified: single read at `embedding.py:90`; `EmbeddingService` is built once in `ingester.py:181`; `embed_and_store` runs inside `ChunkFactory`'s thread pool, so the cache must be thread-safe (checked in Step 3) | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_chunk_read_once.py` | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify | Create and own the cache, wire it, delete `_read_chunk_json`, clear per run, state the contiguity owner in two docstrings | REQ-003, REQ-004, REQ-005; AC-3, AC-4, AC-5 | Verified: alias at `:468-470`, two reads in `ingest_url_group` (`:331`, `:342`), construction sites at `:181-185`, `ingest_all` at `:224`; `ingest_url_group` is `D (21)` by `radon cc` and must not grow; file is 26691 B under the gate (checked in Step 3) | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_rag_ingester_callback.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Verified |
| `tests/rag/ingestion/test_chunk_read_once.py` | New | Counting regression tests: one parse per file, one parse for a rejected file, re-read after the file changes | REQ-006; AC-1, AC-2 | No test counts parses today; `tests/rag/ingestion/test_chunk_grouping.py` and `test_rag_ingester.py` show the fixtures to reuse; the directory is not a classified taxonomy area (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_rag_ingester.py` | Modify | `test_a_read_is_not_refused_at_critical` calls the deleted `ingester._read_chunk_json`; it reads through `pipeline_utils.read_chunk_json` instead | REQ-003, REQ-006; AC-4 | Verified: the only direct test caller is at `test_rag_ingester.py:649`; `tests/rag/ingestion/test_ingester.py:5` mentions the name in a docstring (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Stage sequence: what each stage receives; remove the `RagIngester._read_chunk_json()` sentence | REQ-007; AC-6 | Verified: the sentence naming the wrapper is at `rag_02_04...md:46-48` (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | `FileRouter` sidecar source and the single validation point | REQ-007; AC-6 | Corrected 20261218 during procedure generation: the page is `ETagManager` + `config/ingester.toml` (`4.9`, `4.10`) and documents the freshness guard (`4.9.2`) but no `FileRouter` sentence today; the file is unchanged since the evidence revision `632771286`, so the frozen "the page documents FileRouter" claim was wrong. Decision: keep this row and add one intent-level sentence at the end of `4.9.2`, where stale-generation routing is already discussed | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | Which stages call the strict reader and the run-scoped memo | REQ-007; AC-6 | Verified: `read_chunk_json` is described at `rag_02_07...md:72-75` without its callers (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_preparation.py` | `ChunkFactory.prepare` only forwards to `EmbeddingService.embed_and_store`; it has no read of its own, so it needs no change (Issue correction) | REQ-002 |
| `scripts/rag/models_data.py` | `ChunkDocument` is a frozen dataclass, which is what makes sharing one instance across stages safe | REQ-001 |
| `tests/rag/ingestion/test_chunk_grouping.py` | Builds groups from paths and asserts rejection reasons and warnings; must pass with its `ChunkGroupingStrategy()` constructions unmodified | REQ-002, REQ-005 |
| `tests/rag/ingestion/test_generation_lifecycle.py` | Calls `ChunkGroupingStrategy().group` and `validate_generation` directly; confirms the writer-side contiguity check | REQ-004 |
| `tests/rag/ingestion/test_ingestion_summary.py` | Pins `IngestionRunSummary` counters through real `FileRouter` constructions | REQ-005 |
| `tests/integration/test_capacity_policy_invariant.py` | Constructs `RagIngester` directly; must stay green | REQ-003 |
| `pyproject.toml` | Coverage `omit` list: confirm which of the target modules `diff-cover` measures | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-006): the counting test shows `pipeline_utils.read_chunk_json` is called exactly once per chunk file for a two-file, one-URL group through `RagIngester.ingest_all`, where it was called `3N + 1` times before.
- `AC-2` (REQ-001, REQ-006): a rejected file is parsed once; an edited file (changed identity) is parsed again; `ChunkReadCache` is safe when `embed_and_store` runs in the thread pool.
- `AC-3` (REQ-002, REQ-003): `rg -n "read_chunk_json\(" scripts/rag/ingestion` reports the definition, the cache's one call, and `validate_generation`'s call only (writer side); the four ingestion call sites read through the injected callable.
- `AC-4` (REQ-003): `RagIngester` no longer defines `_read_chunk_json` (`rg -n "_read_chunk_json" scripts tests` finds no definition or caller); the cache is cleared at the start and end of `ingest_all`.
- `AC-5` (REQ-004, REQ-005): the rejection-path assertions (sidecar content, `failed/` destination, `rejected_files` entries), the counters and `exit_code()` tests pass unmodified; `ingest_url_group`'s docstring names the contiguity owner and why grouping alone is not enough; `ChunkGroupingStrategy.group`'s docstring points to it.
- `AC-6` (REQ-007): the three docs read back intent-level with no line number or private symbol; `rag_02_04` no longer names `RagIngester._read_chunk_json()`.
- `AC-7` (all): `uv run pytest tests/rag/ingestion -q` passes the 563 existing tests (one re-pointed; 530 at the evidence revision, the crawlrev batch added the rest) plus the new tests; `uv run mypy scripts` green at 500 files; `uv run ruff check`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `diff-cover --fail-under=90`.

## Tests
- `REQ-006`: new `tests/rag/ingestion/test_chunk_read_once.py` — (1) a two-file group through `RagIngester.ingest_all` with `pipeline_utils.read_chunk_json` patched by a counting wrapper that delegates to the real function: two parses, not `3N + 1`; (2) one malformed file: one parse for grouping plus its sidecar, one `.error.json` with the unreadable-payload `error` note, one `(path, parse_failed)` entry; (3) rewrite a file between two `ChunkReadCache` reads: second read returns the new content; (4) `ChunkReadCache.clear()` empties the memo.
- `REQ-005`: the existing rejection-path, sidecar-content, counter and `exit_code()` assertions in `test_chunk_grouping.py`, `test_file_routing.py`, `test_ingestion_summary.py`, `test_rag_ingester.py` and `test_rag_ingestion_pipeline.py` pass unmodified.
- `REQ-003`: `test_a_read_is_not_refused_at_critical` is re-pointed at `pipeline_utils.read_chunk_json`; same assertion on `document.url`.
- Mutation checks (recorded as validation evidence): make the cache never memoize — the counting test must fail; drop the `st_mtime_ns`/`st_size` key — the edited-file test must fail; stop re-raising a remembered `ChunkFormatError` — the rejected-file test must fail.
- Coverage: the target Python modules must meet the `rules/toolchain.md` section 7 threshold; `ingester.py`, `chunk_grouping.py`, `file_routing.py`, `embedding.py` and `pipeline_utils.py` are measured by `diff-cover`.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: the stage sequence and what each stage receives; delete the sentence that names `RagIngester._read_chunk_json()` (REQ-007).
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`: `FileRouter` builds its sidecar from the run's single validation of the file; the unreadable-payload fallback stays (REQ-007).
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`: which stages read through the strict reader and that the ingestion run memoizes it (REQ-007).
- Intent-level wording only, per the docs content policy: no line numbers and no private symbol detail beyond the existing reference style.

## Assumptions
- Option B is the smaller step and keeps the public shapes that ten test modules rely on; Option A (return validated documents from `group`) is recorded as rejected in UNK-01 with its reason.
- `ChunkDocument` is a frozen dataclass whose `code_blocks` list is not mutated by any ingestion consumer, so sharing one instance across stages is safe; the implementation must confirm no stage mutates `code_blocks` before relying on it (UNK-03).
- The file identity `(st_mtime_ns, st_size)` is a sufficient staleness test for a run-scoped memo; the memo is cleared at the start and end of every `ingest_all`, so no entry outlives a run.
- Step 8b overlap judgments are recorded after the freeze: the five ingestion modules are also targets of later ingestrev plans, judged in `Design`.
- Step 2/3 re-verification (20261218, per `rules/ai-execution.md` Adversarial Verification): the five code targets, `test_rag_ingester.py` and the three docs pages' cited passages are unchanged since the evidence revision `632771286`; the `check_evidence_freshness.py` `changed:` list (the crawlrev batch) touches only `rag_02_07` and crawler test files, and `rag_02_07:72` still describes `read_chunk_json` without naming its callers. Baseline counts drifted: `tests/rag/ingestion` is 563 today and `uv run mypy scripts` reports 500 files; `AC-7` is corrected to those values.
- Overlap judgments for this re-verification (extends the bullet above): `ingestrev008`/`009`/`010`/`012` declare `after` this Plan (a sequencing dependency, not a conflict); `ingestrev005` states either implementation order is safe on `EmbeddingService`; `ingestrev004` edits predicate statements at different lines (compatible); `chunkrev005`/`007`/`010`/`012` edit other definitions of `pipeline_utils.py` or other sentences of `rag_02_07` than this Plan (compatible).
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh` (`rules/skill-runtime.md` Change-impact table).
- `radon`, `vulture` and `bandit` baselines: `ingest_url_group` D (21), `_build_summary` C (19), `FileRouter.route` C (14), `TransactionManager.commit` C (12); `vulture --min-confidence 80` reports `chunk_japanese.py` and `document_manager.py` unused variables (not in this Plan); `bandit` reports no high-severity finding.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is a run-wide parse cache (Option B) acceptable, or must the validated document be part of `ChunkGroupingStrategy`'s public return (Option A)? | No document states a preference; ten test modules build groups from paths | Recommendation recorded and taken: Option B. Option A changes four signatures and every test that builds a group from paths; Option B changes constructors with defaults and keeps every shape. The explicit data flow of Option A can be revisited if a stage needs more than the document | False |
| UNK-02 | Must `ingest_url_group` stay callable with groups built by a caller other than `ChunkGroupingStrategy`? | Its tests (`test_rag_ingester.py`) pass hand-built path lists | Recommendation recorded and taken: yes, so the group-consistency and contiguity checks stay; they cost no parse once the memo holds the documents, and the docstring states why grouping alone is not enough | False |
| UNK-03 | Does any ingestion stage mutate `ChunkDocument.code_blocks` after reading it? | Not checked beyond the read sites | Resolution at implementation: `rg -n "code_blocks" scripts/rag/ingestion/embedding.py scripts/rag/ingestion/ingester.py scripts/rag/ingestion/chunk_preparation.py`; if a stage mutates it, copy at that stage. The class is frozen and a list mutation would already be a defect today | False |
| UNK-04 | Which stage is the declared ingestion-side owner of chunk-index contiguity? | Both `ingest_url_group` and `validate_generation` enforce it | Recommendation recorded and taken: `ingest_url_group` on the ingestion side (it sees a whole group and is reachable by other callers); `validate_generation` is named as the writer-side check that makes the active generation contiguous before the pointer flips. No rule is removed (the Issue's Out of Scope) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Medium: shared reader module, new class read by three stages | 3 | High (92% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_grouping.py` | Modify | Low: constructor default keeps callers | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/file_routing.py` | Modify | Medium: sidecar and move-failure reads change source | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/embedding.py` | Modify | Medium: read inside the thread pool | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Medium: owns the cache lifetime and the group check | 4 | High (98% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_read_once.py` | Create | Low: new test file | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/rag/ingestion/test_rag_ingester.py` | Modify | Low: one call re-pointed | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low: prose | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | Modify | Low: prose | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | Low: prose | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: nine target rows across ingestion stages, a new class in a shared module, and constructor contracts of three classes; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph (`tools/scan_import_graph.py`): the three collaborators and `ingester.py` already import `rag.ingestion.pipeline_utils`; the new class adds no import edge and no cycle; `lint-imports` contracts stay green (package-level, no contract names the new class).
- Consumer scan: `read_chunk_json` consumers are the five ingestion sites above, `validate_generation` and the tests listed; `ChunkGroupingStrategy()` is built without arguments in 20 test sites (default argument keeps them valid); `EmbeddingService`'s one production construction is `ingester.py:181`; `FileRouter` is built in `ingester.py:185` and in test files with two arguments.
- Data ownership: `ChunkReadCache` owns the parse memo and its lifetime; `RagIngester` owns when the memo starts and ends; each stage keeps its own decisions (grouping key, embedding, sidecar content).
- Error handling: a `ChunkFormatError` is stored and re-raised as the same exception object type with the same message, so every `except ChunkFormatError` site behaves as before; an `OSError` from `stat` or read propagates as today (not cached).
- Concurrency: `embed_and_store` runs in a thread pool; one `threading.Lock` guards the memo's dict access. Grouping fills the memo for every file of the run before the pool starts, so the pool normally reads hits; a miss (a caller that skipped grouping) parses outside the lock and stores the result, so two workers racing on one file may parse it twice but never corrupt the memo.
- Predictable fallout checks: module size under the gate for all five Python targets (`pipeline_utils.py` 18826 B plus the class); `ingest_url_group` is `D (21)`, the change removes two reads and the alias but adds none, so complexity must not grow; `vulture` reports nothing in these modules for the new names (they are used); no covered instruction file gains text; no pinned test count is asserted by a test.
- Persisted schema check: not applicable (no DDL, no schema version, no migration). Operational dependency inspection: not applicable (no socket, lock or dependency change).
- Release units: none; each phase leaves the suite green because the constructor defaults preserve every existing call.

## Implementation steps
1. **Phase 1: Cache and regression test**
   - [ ] Add `ChunkReadCache` to `scripts/rag/ingestion/pipeline_utils.py` and write `tests/rag/ingestion/test_chunk_read_once.py` (cache unit tests first; the end-to-end counting test is added once Phase 2 wires it, and is recorded failing against the unwired code) (REQ-001, REQ-006).
2. **Phase 2: Wire the three collaborators**
   - [ ] Give `ChunkGroupingStrategy` (`scripts/rag/ingestion/chunk_grouping.py`), `FileRouter` (`scripts/rag/ingestion/file_routing.py`) and `EmbeddingService` (`scripts/rag/ingestion/embedding.py`) the optional `read_chunk` argument and read through it; run `uv run pytest tests/rag/ingestion -q` (REQ-002, REQ-005).
3. **Phase 3: Wire the ingester and delete the alias**
   - [ ] In `scripts/rag/ingestion/ingester.py` create the cache, pass it to the collaborators, read through it in `ingest_url_group`, delete `_read_chunk_json`, clear the cache at the start and end of `ingest_all`; re-point `tests/rag/ingestion/test_rag_ingester.py`; run the counting test green and the mutation checks (REQ-003, REQ-006).
4. **Phase 4: Contiguity ownership statement**
   - [ ] Add the ownership sentence to `ChunkGroupingStrategy.group` and `RagIngester.ingest_url_group` docstrings (REQ-004; `scripts/rag/ingestion/chunk_grouping.py`, `scripts/rag/ingestion/ingester.py`).
5. **Phase 5: Documentation**
   - [ ] Update `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` and `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`; run the docs gates (REQ-007).
6. **Phase 6: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (AC-7).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: the change is committed and pushed first, and deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` and `docs/` whole (REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Unit tests of the cache | `uv run pytest tests/rag/ingestion/test_chunk_read_once.py tests/rag/ingestion/test_pipeline_utils_strict.py -q` | Green; memo hit, failure memo, identity change, clear |
| `scripts/rag/ingestion/chunk_grouping.py`, `file_routing.py`, `embedding.py` | Existing characterization | `uv run pytest tests/rag/ingestion/test_chunk_grouping.py tests/rag/ingestion/test_file_routing.py tests/rag/ingestion/test_ingestion_summary.py -q` | Green, unmodified |
| `scripts/rag/ingestion/ingester.py` | End-to-end counting plus pipeline tests | `uv run pytest tests/rag/ingestion/test_chunk_read_once.py tests/rag/ingestion/test_rag_ingester.py tests/rag/ingestion/test_rag_ingester_callback.py tests/rag/ingestion/test_rag_ingestion_pipeline.py -q` | Green; each file parsed once |
| Alias removal | Readback | `rg -n "_read_chunk_json" scripts tests` | No definition and no caller |
| Whole change | Type, lint, import contracts, size, coverage | `uv run mypy scripts`; `uv run ruff check`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green; threshold met |
| Docs | Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: a stale memo serves an old document after a file changed mid-run → **Mitigation**: the key includes `st_mtime_ns` and `st_size`, the cache is cleared at the start and end of `ingest_all`, and a test pins the edited-file case.
- **Risk**: the embedding thread pool races on the memo → **Mitigation**: one lock around the memo; grouping fills the memo before the pool starts, so the pool reads hits; a test runs `embed_and_store` through a pool.
- **Risk**: a remembered failure changes the number of per-file warnings → **Mitigation**: the warning is emitted by the calling stage at its `except` site, not by the cache; the existing warning-count assertions in `test_chunk_grouping.py` run unmodified.
- **Risk**: memory grows to hold all documents of a run → **Mitigation**: bounded by the `chunk/` directory contents as the Issue states; the cache is cleared at the end of the run and no second long-lived copy exists.
- **Risk**: the group re-check stays and a reader expects it to disappear → **Mitigation**: UNK-02 records why it stays; the docstring states the reason and the acceptance criterion accepts the documented-enforcement-point form.
- **Risk**: another ingestrev Plan edits the same call boundaries → **Mitigation**: ordering recorded in Scope; overlap judgments in Step 8b.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Cache and regression test | Completed | — | 20261218-134700 |  |
| 2 | Wire the three collaborators | Completed | — | 20261218-134700 |  |
| 3 | Wire the ingester and delete the alias | Completed | — | 20261218-134700 |  |
| 4 | Contiguity ownership statement | Completed | — | 20261218-134700 |  |
| 5 | Documentation | Completed | — | 20261218-134700 |  |
| 6 | Verification and deployment hand-off | Completed | — | 20261218-135127 | verification ran green: impact set plus tests/rag and full suite 20044 passed, CI mypy, ruff, lint-imports, check_module_size, diff-cover 100%; landed as commit c16f60dca; deploy hand-off: deploy.sh scripts/docs sync awaits the user's approval per the deploy skill gate |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-101924_01_scripts_rag_ingestion_pipeline_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-101924_02_scripts_rag_ingestion_chunk_grouping.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261218-101924_03_scripts_rag_ingestion_file_routing.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-101924_04_scripts_rag_ingestion_embedding.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-101924_05_scripts_rag_ingestion_ingester.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261218-101924_06_tests_rag_ingestion_test_chunk_read_once.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-101924_07_tests_rag_ingestion_test_rag_ingester.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-101924_08_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261218-101924_09_docs_21_rag_rag_02_06_ingestion_pipeline-supporting-components.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261218-101924_10_docs_21_rag_rag_02_07_ingestion_pipeline-utils.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-175223
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_grouping.py`, `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_chunk_read_once.py`, `tests/rag/ingestion/test_rag_ingester.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent Option B; confirmed at Step 2: five read sites, no cache | `scripts/rag/ingestion/pipeline_utils.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_read_once.py`, `tests/rag/ingestion/test_pipeline_utils_strict.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; confirmed: three collaborators read independently | `scripts/rag/ingestion/chunk_grouping.py` | 2, 4 | AC-3, AC-5 | `tests/rag/ingestion/test_chunk_grouping.py`, `tests/rag/ingestion/test_generation_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Implementation Intent (one owner of contiguity); confirmed: two enforcement points | `scripts/rag/ingestion/chunk_grouping.py` | 2, 4 | AC-3, AC-5 | `tests/rag/ingestion/test_chunk_grouping.py`, `tests/rag/ingestion/test_generation_lifecycle.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes; confirmed: three collaborators read independently | `scripts/rag/ingestion/file_routing.py` | 2 | AC-3, AC-5 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Confirmed by repository evidence |
| REQ-005 | Constraints; confirmed against rejection tests and counters | `scripts/rag/ingestion/file_routing.py` | 2 | AC-3, AC-5 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Explicit in issue |
| REQ-002 | Required Changes; confirmed: three collaborators read independently | `scripts/rag/ingestion/embedding.py` | 2 | AC-3 | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_chunk_read_once.py` | Confirmed by repository evidence |
| REQ-005 | Constraints; confirmed against rejection tests and counters | `scripts/rag/ingestion/embedding.py` | 2 | AC-3 | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_chunk_read_once.py` | Explicit in issue |
| REQ-003 | Required Changes (delete alias); confirmed: alias at ingester.py:468-470, one test caller | `scripts/rag/ingestion/ingester.py` | 3, 4 | AC-3, AC-4, AC-5 | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_rag_ingester_callback.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Confirmed by repository evidence |
| REQ-004 | Implementation Intent (one owner of contiguity); confirmed: two enforcement points | `scripts/rag/ingestion/ingester.py` | 3, 4 | AC-3, AC-4, AC-5 | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_rag_ingester_callback.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Derived from confirmed evidence |
| REQ-005 | Constraints; confirmed against rejection tests and counters | `scripts/rag/ingestion/ingester.py` | 3, 4 | AC-3, AC-4, AC-5 | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_rag_ingester_callback.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Explicit in issue |
| REQ-006 | Testing Expectations; confirmed: no test counts parses | `tests/rag/ingestion/test_chunk_read_once.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_read_once.py` | Explicit in issue |
| REQ-003 | Required Changes (delete alias); confirmed: alias at ingester.py:468-470, one test caller | `tests/rag/ingestion/test_rag_ingester.py` | 3 | AC-4 | `tests/rag/ingestion/test_rag_ingester.py` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; confirmed: no test counts parses | `tests/rag/ingestion/test_rag_ingester.py` | 3 | AC-4 | `tests/rag/ingestion/test_rag_ingester.py` | Explicit in issue |
| REQ-007 | Documentation Impact; confirmed: rag_02_04 names the alias | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 5 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; confirmed: rag_02_04 names the alias | `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md` | 5 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; confirmed: rag_02_04 names the alias | `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | 5 | AC-6 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-101924 -->
