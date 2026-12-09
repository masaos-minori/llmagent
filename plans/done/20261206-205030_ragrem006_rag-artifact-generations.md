## Goal
Give crawl and chunk artifacts one strictly validated envelope that carries a generation id, group all chunks of one document generation together regardless of chunk type, and make a generation activatable atomically through a pointer so a failed forced rebuild leaves the previous generation usable.

## Priority
High

## Scope
- **In-Scope**: envelope validation on read and envelope writing on the crawl side; removal of `chunk_type` from the grouping key with `generation_id` added; chunk-index continuity validation across text and code chunks of one generation; generation-scoped file naming in `chunk/` with a manifest, pre-activation validation, atomic pointer activation, and post-activation cleanup; integer `chunk_index` in error sidecars; failure-injection and regression tests; documentation of the envelope and the generation lifecycle.
- **Out-of-Scope**: ingestion exit codes and routing recovery (issue `20261125-093152_ragrem007_rag-ingest-exit-routing.md`, blocks on this Plan); embedding validation (issue `20261125-093154_ragrem009_rag-embedding-validation.md`, blocks on this Plan); DB schema changes; a migration reader for legacy artifacts (resolved this cycle: none exist, see Unknowns); the flat-directory decision is fixed by the owner and not reopened here.
- **Dependencies**: none upstream. This Plan blocks the ingest-exit-routing and embedding-validation issues, so its rows must be implemented before the plans generated from those issues touch the same modules.
  - **Depends on**: N/A: none (this Plan is the upstream node of that dependency chain)

## Background
Verified against the evidence revision `e1f441e4220edb2f322db9dc63819d84c816e23e`:

- Confirmed: the writer emits `schema_version`, `artifact_type`, and `created_by` (`scripts/rag/ingestion/chunk_splitter.py:596-598`), while `read_chunk_json()` accepts them as extra keys without validating their values (`scripts/rag/ingestion/pipeline_utils.py:180`); no `generation_id` exists anywhere under `scripts/rag/ingestion` (grep: zero matches). The crawl persister writes no envelope at all (`scripts/rag/ingestion/crawl_persister.py:73-84`, payload keys `url`..`last_modified`).
- Confirmed: `chunk_type` is part of the grouping key `ChunkGeneration` (`scripts/rag/ingestion/chunk_grouping.py:44,58`), so text and code chunks of one document fall into different groups.
- Confirmed: a forced rebuild prunes the previous chunk files before writing the new ones (`scripts/rag/ingestion/chunk_splitter.py:293-297`, `_prune_stale_chunk_files` before `_write_chunk_files`), and a per-file prune failure is only logged (`scripts/rag/ingestion/chunk_splitter.py:336-341`).
- Resolved this cycle (issue "Not verified"): chunk indices are one sequence — `_write_chunk_files` enumerates a single text+code list (`scripts/rag/ingestion/chunk_splitter.py:531-533`), so continuity is per file-name sequence and is broken only when grouping splits the set; and the error sidecar writes `chunk_index` as a string (`scripts/rag/ingestion/file_routing.py:145`, `str(chunk_index_raw)`), which contradicts the integer requirement.
- Resolved this cycle (issue Unresolved Questions, owner decision): the on-disk layout stays flat `chunk/` with the generation id embedded in file names and a pointer file resolving the active generation; no directory-per-generation layout. Legacy artifacts do not exist in production: `/opt/llm/rag-src/` contains zero JSON files and `rag.sqlite` `documents`/`chunks` hold zero rows, so no migration reader is required.

## Problem
Valid code chunks can be rejected or split by grouping, incompatible artifact versions are accepted, generations of one URL can mix, and the last good generation is destroyed before its replacement is complete: the prune-then-write order leaves consumers with a partial or empty set when a rebuild fails.

## Reason for Change
Ingestion correctness and recoverability depend on consumers seeing either the previous or the new complete generation, not a mixture or a partial set.

## Implementation Intent
Define one envelope (`schema_version`, `artifact_type`, `created_by`, `generation_id`) validated on read and written by both persisters; drop `chunk_type` from the grouping key while keeping it per chunk; write each generation under a generation-scoped name in the flat `chunk/` directory with a manifest; validate the complete generation before activation; switch the active-generation pointer atomically with `os.replace`; delete the old generation only after activation succeeds.

## Requirements
- `REQ-001`: One canonical envelope (`schema_version`, `artifact_type`, `created_by`, `generation_id`) validated on read for both artifact types — presence, type, allowed values, and version rejection for unknown future versions; cross-artifact-type reads are rejected; the crawl persister writes the full envelope. No migration reader.
- `REQ-002`: Remove `chunk_type` from the grouping key and add `generation_id`; validate chunk-index continuity across text and code chunks of one generation before the group is accepted.
- `REQ-003`: Generation-scoped write path in the flat `chunk/` directory: generation id embedded in every file name, a manifest recording generation id, expected count, file names, and content hashes; pre-activation validation of the complete set; atomic activation by renaming the pointer file; post-activation cleanup of the previous generation only.
- `REQ-004`: Error sidecars keep `chunk_index` as an integer.
- `REQ-005`: Tests cover each acceptance criterion, including failure injection at activation, hash mismatch, missing files, cross-type grouping, and index continuity, plus ingestion regression tests.
- `REQ-006`: Document the artifact envelope and the generation lifecycle in the task-mapped ingestion documents.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed: every row `Verified`,
paths audited by `finalize_plan.py`; see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).
Amended 2026-12-09 (fallout): added scripts/rag/models_data.py — ChunkGeneration.from_document(data: ChunkDocument) is the only source of the grouping key, so generation_id (REQ-002) must reach it through the DTO; the Plan's earlier statement that no DTO field is added cannot hold. Execute this row first: rows 1 and 2 read the new field
Amended 2026-12-09 (fallout): added tests/rag/ingestion/test_rag_ingestion_pipeline.py — The strict reader rejects payloads without the envelope, and the crawl-shaped fixture _make_chunk_json carries artifact_type chunk, which the cross-artifact-type rule rejects; the whole lifecycle test module writes both shapes through the real readers

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Envelope constants and strict envelope validation in `read_chunk_json()` / `read_crawl_json()` (value validation, version rejection, cross-artifact-type rejection); manifest read and pre-activation validation helper (expected count, file names, hashes, index continuity); active-generation resolution helper for consumers | Extra envelope keys are accepted unvalidated (`scripts/rag/ingestion/pipeline_utils.py:180`); there is no manifest or pointer concept to validate today | REQ-001, REQ-002, REQ-003, AC-2, AC-3 | Module read this cycle | `tests/rag/ingestion/test_pipeline_utils_strict.py` | Verified |
| `scripts/rag/ingestion/chunk_grouping.py` | Drop `chunk_type` from `ChunkGeneration` and add `generation_id`; keep `chunk_type` per chunk; reject a group whose chunk indices are not contiguous within the generation | Key fields at `chunk_grouping.py:44,58` include `chunk_type`; `from_document` maps it (`:47-60`) | REQ-002, AC-1 | Class and `group()` read this cycle | `tests/rag/ingestion/test_chunk_grouping.py`, `tests/rag/ingestion/test_rag_ingester.py` | Verified |
| `scripts/rag/ingestion/chunk_splitter.py` | Generation-scoped file naming in `chunk/`; write the manifest; validate the complete generation through the helper before activation; activate the pointer with `os.replace`; move the prune step to post-activation cleanup of the previous generation only | Current order prunes before writing (`chunk_splitter.py:293-297`); envelope keys are written at `:596-598`; publish uses `os.replace` on `.tmp` pairs (`:512-559`), the pattern the activation reuses | REQ-003, REQ-001, AC-3 | Methods read this cycle | `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/ingestion/test_generation_lifecycle.py` | Verified |
| `scripts/rag/ingestion/crawl_persister.py` | Write the full envelope on crawl artifacts, including `generation_id` | The written payload has no envelope keys (`scripts/rag/ingestion/crawl_persister.py:73-84`) | REQ-001, AC-2 | Method read this cycle | `tests/rag/ingestion/test_crawl_persister_lang.py` | Verified |
| `scripts/rag/ingestion/file_routing.py` | Write `chunk_index` as an integer in the error sidecar; preserve generation-scoped file names when moving files to `failed/` | `file_routing.py:145` stringifies `chunk_index_raw`; routing renames nothing today | REQ-004, AC-3 | Module read this cycle | `tests/rag/ingestion/test_ingester.py` | Verified |
| `scripts/rag/ingestion/ingester.py` | Consume only the active generation resolved through the pointer instead of globbing `chunk/*.json`; keep per-group defense-in-depth checks consistent with the new key | `ingester.py:190` globs all `chunk/*.json`; `ingest_url_group` compares the grouping key (`:241`, D(21)) | REQ-002, REQ-003, AC-1, AC-3 | Methods read this cycle | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Verified |
| `tests/rag/ingestion/test_generation_lifecycle.py` | Create: generation lifecycle and failure-injection tests — activation failure keeps the previous pointer, hash mismatch or missing file invalidates before activation, consumers never see a partial generation, cross-type grouping keeps one group, index continuity across text and code | No activation/failure-injection tests exist; current pins cover grouping keys and prune behavior only | REQ-003, REQ-005, AC-1, AC-3 | New file | `tests/rag/ingestion/test_generation_lifecycle.py` | Verified |
| `tests/rag/ingestion/test_pipeline_utils_strict.py` | Update the envelope pins: the extra-key test becomes envelope validation with value checks, version rejection, and cross-artifact-type rejection | `tests/rag/ingestion/test_pipeline_utils_strict.py:182` pins "extra key raises" with the three envelope keys exempted | REQ-001, REQ-005, AC-2 | Lines read this cycle | `tests/rag/ingestion/test_pipeline_utils_strict.py` | Verified |
| `tests/rag/ingestion/test_chunk_grouping.py` | Update the grouping pins for the key without `chunk_type` plus `generation_id`; add text/code grouping and continuity cases | Payload pins at `tests/rag/ingestion/test_chunk_grouping.py:48-60`, key construction at `:232-250` pin the current field set | REQ-002, REQ-005, AC-1 | Lines read this cycle | `tests/rag/ingestion/test_chunk_grouping.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Update the writer-output pins for generation-scoped names and the manifest; keep the publish-order pins; add pre-activation validation cases | Key-contract pins at `tests/rag/ingestion/test_chunk_splitter.py:967-1005`; prune pins at `:1255-1365`; sentinel pins at `:278` (source) rely on name shape | REQ-003, REQ-005, AC-3 | Lines read this cycle | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Add the crawl-envelope shape test on the written payload | Existing pins assert only per-field values of the written payload (`tests/rag/ingestion/test_crawl_persister_lang.py:55-83`), no envelope keys | REQ-001, REQ-005, AC-2 | Lines read this cycle | `tests/rag/ingestion/test_crawl_persister_lang.py` | Verified |
| `tests/rag/ingestion/test_ingester.py` | Update sidecar pins for integer `chunk_index` and add active-generation resolution pins | Sidecar read helper and pins at `tests/rag/ingestion/test_ingester.py:187-190`, `:850`, `:905-907` | REQ-004, REQ-005, AC-3 | Lines read this cycle | `tests/rag/ingestion/test_ingester.py` | Verified |
| `tests/rag/ingestion/test_rag_ingester.py` | Update the grouping-key construction pins for the new key shape | `_group_key` constructs `ChunkGeneration` at `tests/rag/ingestion/test_rag_ingester.py:83-95` | REQ-002, REQ-005, AC-1 | Lines read this cycle | `tests/rag/ingestion/test_rag_ingester.py` | Verified |
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | Document the generation-scoped file naming, the manifest, and the pointer-based activation lifecycle | `:35` pins the current `chunk/{stem}-{idx:04d}.json` naming and the move-out behavior | REQ-003, REQ-006, AC-4 | Line read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Document the validated envelope as required keys, the version rejection rule, and the post-activation prune order | `:129-131` pins "accepts but does not validate" the envelope keys | REQ-001, REQ-003, REQ-006, AC-2, AC-4 | Lines read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Document active-generation resolution and cross-artifact-type rejection at the canonical reader | `:40-42` pin `read_chunk_json()` as the canonical reader; the current glob behavior is described in the same section | REQ-002, REQ-003, REQ-006, AC-1, AC-4 | Lines read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Document the manifest and pointer validation helpers and the envelope contract | `:71` describes the two reader/validator pairs that become envelope-validated | REQ-001, REQ-003, REQ-006, AC-2, AC-4 | Line read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_04_dto-models-types.md` | Keep the `ChunkDocument`/`CrawlDocument` null-conversion wording accurate under the new envelope fields | `:43` pins the null-to-`""` conversion through the canonical readers | REQ-001, REQ-006, AC-4 | Line read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Add the envelope-validation and generation-validation failure rows and keep the `chunk_index` integer row consistent with the sidecar change | `:64` and `:81` pin the validation-error table for the canonical readers | REQ-001, REQ-004, REQ-006, AC-3, AC-4 | Lines read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_05_05-constraints-reference.md` | Record the envelope field constraints and the allowed version values as code-grounded constraints | `:36` names the validator definitions as the constraint source | REQ-001, REQ-006, AC-4 | Line read this cycle | N/A: documentation row | Verified |
| `scripts/rag/models_data.py` | Modify: add generation_id to ChunkDocument (default empty string, last field) | ChunkGeneration.from_document(data: ChunkDocument) is the only source of the grouping key, so generation_id (REQ-002) must reach it through the DTO; the Plan's earlier statement that no DTO field is added cannot hold. Execute this row first: rows 1 and 2 read the new field | REQ-002 / AC-1 | `scripts/rag/ingestion/chunk_grouping.py:47-60` builds the key only from `ChunkDocument` attributes; `scripts/rag/models_data.py:22-37` has no generation field; constructors at `scripts/rag/ingestion/pipeline_utils.py:200`, `scripts/rag/ingestion/chunk_splitter.py:50`, `tests/rag/ingestion/test_chunk_splitter.py:118` keep working with a defaulted field | `tests/rag/ingestion/test_chunk_grouping.py` | Verified |
| `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Modify: give the chunk and crawl fixtures the validated envelope and generation_id | The strict reader rejects payloads without the envelope, and the crawl-shaped fixture _make_chunk_json carries artifact_type chunk, which the cross-artifact-type rule rejects; the whole lifecycle test module writes both shapes through the real readers | REQ-005 / AC-4 | `tests/rag/ingestion/test_rag_ingestion_pipeline.py:95-146` builds `_make_chunk_json` (crawl-shaped, `artifact_type: chunk`) and `_make_chunk_output_json` (no envelope keys), used at `:165`, `:216`, `:263`, `:404`, `:505`, `:568`, `:603`, `:638`, `:672`, `:734`, `:745`, `:762` | `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/exceptions.py` | `ChunkFormatError` and `IngestionFailureReason` are the existing classes the envelope and generation validation raise; no new exception class is created | REQ-001, REQ-002 |
| `scripts/rag/ingestion/embedding.py` | Non-target consumer of `read_chunk_json()` (`:78`) that receives file paths from the consumer row; must keep working unchanged | REQ-003 |
| `scripts/rag/ingestion/document_persistence.py` | Non-target consumer that reads crawl payloads; adding envelope keys must not break its pins | REQ-001 |
| `config/chunk_splitter.toml`, `config/crawler.toml`, `config/ingester.toml` | All three point at the same `rag_src_dir`; the naming change must not need a new configuration key | REQ-003, operational dependency inspection |
| `docs/00_index.md` | The task-scope mapping read for Documentation Impact; its existing rows already cover this scope | REQ-006 |

## Acceptance Criteria
- AC-1: A document with text and several code blocks stores every chunk with contiguous indices across types, and generations of one URL never mix in a group (REQ-002).
- AC-2: A chunk reader rejects a crawl artifact, a crawl reader rejects a chunk artifact, and both reject an unsupported `schema_version`; every accepted payload has a `generation_id` (REQ-001).
- AC-3: A failed forced rebuild leaves the previous generation usable; a missing, corrupted, or hash-mismatched file invalidates the new generation before activation; consumers never see a partial generation; error sidecars carry integer `chunk_index` (REQ-003, REQ-004).
- AC-4: Tests exist for each acceptance item, including failure injection, and the whole suite plus the changed-path gates pass (REQ-005).
- AC-5: The ingestion documents state the envelope contract and the generation lifecycle, and the docs-index task mapping covers this scope (REQ-006).

## Tests
- Generation-lifecycle and failure-injection tests in `tests/rag/ingestion/test_generation_lifecycle.py` (REQ-003, REQ-005, AC-3): activation failure keeps the previous pointer; hash mismatch, missing file, and count mismatch invalidate before activation; consumers never observe a partial generation; cross-type grouping and index continuity (REQ-002, AC-1).
- Envelope validation cases in `tests/rag/ingestion/test_pipeline_utils_strict.py` (REQ-001, REQ-005, AC-2).
- Grouping key and continuity updates in `tests/rag/ingestion/test_chunk_grouping.py` (REQ-002, REQ-005, AC-1).
- Writer, manifest, and activation pins in `tests/rag/ingestion/test_chunk_splitter.py` (REQ-003, REQ-005, AC-3).
- Crawl envelope shape in `tests/rag/ingestion/test_crawl_persister_lang.py` (REQ-001, REQ-005, AC-2).
- Sidecar integer and active-generation pins in `tests/rag/ingestion/test_ingester.py`; grouping-key construction pins in `tests/rag/ingestion/test_rag_ingester.py` (REQ-002, REQ-004, REQ-005, AC-1, AC-3).
- Ingestion regression tests: existing `tests/rag/ingestion/` suite plus `tests/integration/test_ingestion_e2e.py`; whole-suite run and changed-path gates per `rules/toolchain.md`.

## Documentation Impact
Per `docs/00_index.md` "Document References by Task": the task rows "Ingestion pipeline run
(execute commands, file lifecycle)", "chunk_splitter.py changes / API reference", and
"ingester.py changes / API reference" (`docs/00_index.md:184-187`) already map the
documentation rows of this Plan, so no new mapping row is required. The pinned claims to
update are `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md:35` (file lifecycle),
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:129-131` (unvalidated envelope
keys), `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:40-42` (canonical reader),
`docs/21_rag/rag_02_07_ingestion_pipeline-utils.md:71`, `docs/21_rag/rag_04_dto-models-types.md:43`,
`docs/21_rag/rag_05_04-error-handling-reference.md:64,81`, and
`docs/21_rag/rag_05_05-constraints-reference.md:36` (REQ-006, AC-5).

## Assumptions
- The generation id is a deterministic lowercase hex digest (first 16 hex chars of SHA-256) over the canonical grouping-key fields in fixed field order plus the ordered chunk content hashes, so a rebuild of identical content produces the same id and a regenerated manifest; alternative considered: timestamp-based id — rejected because it makes activation comparisons non-reproducible across a rerun.
- Corrected at procedure generation (20261209): the pointer is per source document, not one file for the directory, because `chunk/` holds the chunks of every source document and one pointer cannot resolve many generations. The pointer is `chunk/{stem}.active` (no `.json` suffix, so the `chunk/*.json` glob at `scripts/rag/ingestion/ingester.py:190` never reads it) containing the active generation id; activation writes `{stem}.active.tmp` and `os.replace`s it onto `{stem}.active` (atomic within one directory). Generation-scoped chunk files are `chunk/{stem}-{generation_id}-{idx:04d}.json` and the manifest is `chunk/{stem}-{generation_id}.manifest` (JSON content, no `.json` suffix). Consumers resolve active files by the pointer value plus that file-name pattern.
- Corrected (20261209): the "already chunked" skip (`scripts/rag/ingestion/chunk_splitter.py:278-279`, sentinel `{stem}-0000.json`) cannot name a generation-scoped file before the chunks are built, so the skip rule becomes: not forced and `{stem}.active` exists and the manifest it names validates. A forced run rebuilds; when the new generation id equals the active one (identical content) the files are rewritten in place and the post-activation cleanup removes nothing.
- Corrected (20261209): `ChunkGeneration.from_document` reads only `ChunkDocument` attributes (`scripts/rag/ingestion/chunk_grouping.py:47-60`), so `generation_id` reaches the key through a new defaulted last field `ChunkDocument.generation_id` in `scripts/rag/models_data.py` (added as a fallout row); `CrawlDocument` gets no field. Crawl artifacts carry their own `generation_id`, the first 16 hex characters of SHA-256 over the url and the content digest (`etag`) written by `scripts/rag/ingestion/crawl_persister.py`.
- Corrected (20261209): the ingester's per-group check compares nine fields (`scripts/rag/ingestion/ingester.py:282-292`, `:302-312`) and the continuity check `chunk_indices != set(range(len(chunk_files)))` (`:329`) already holds for one mixed text+code sequence once `chunk_type` leaves the key, so no new continuity code is needed in the ingester; pre-activation validation in `pipeline_utils.py` checks the same on the splitter side. `chunk_files = sorted(..., key=lambda p: p.stem)` (`:273`) stays correct because the zero-padded index is the last name component of one generation.
- Corrected (20261209): the strict reader rejects every payload without the envelope, so every test fixture that writes chunk or crawl JSON through the real readers must carry it; `tests/rag/ingestion/test_rag_ingestion_pipeline.py` was added as a fallout row (its crawl-shaped `_make_chunk_json` also carries `artifact_type: chunk`, which the cross-artifact-type rule rejects). The `tests/integration/test_ingestion_e2e.py` dummy payloads never reach the readers (the group step is mocked) and are not targets.
- Corrected (20261209): `FileRouter.write_error_metadata` builds `metadata` as a string dict (`scripts/rag/ingestion/file_routing.py:132-137`); writing the integer needs `dict[str, object]`.
- Pre-activation validation reads files from disk through the envelope-validated reader, so the manifest hash check and the reader validation share one code path in `scripts/rag/ingestion/pipeline_utils.py` rather than duplicating validation logic in the splitter.
- The DB commit remains the transaction boundary for a generation; activation of the pointer happens before the group is committed, and post-activation cleanup removes only the previous generation's files, per the issue's instruction not to delete before activation succeeds.
- Adding envelope keys to crawl payloads does not break consumers that read only named fields; the only pinned crawl-payload shape is `tests/rag/ingestion/test_crawl_persister_lang.py`'s field checks, which is a target row.
- No legacy artifacts exist in production, so the strict reader rejecting a pre-envelope payload with a clear `ChunkFormatError` message satisfies the constraint "processable or fail with a clear message" without a migration reader.
- Post-freeze overlap check (`finalize_plan.py --stage post-freeze`, 2 findings, both judged
  compatible here): the pipeline-outcomes plan (issue `20261125-093149_ragrem004_rag-pipeline-outcomes`)
  also targets `docs/21_rag/rag_04_dto-models-types.md` and
  `docs/21_rag/rag_05_04-error-handling-reference.md`. Its rows change the query-side outcome
  vocabulary (`StageResult`, `SearchDiagnostics`) and the service-boundary error propagation; this
  Plan's rows add the ingestion-side artifact-envelope and generation-validation entries and keep the
  existing integer `chunk_index` rule consistent. Different paragraphs of the same documents, additive
  in both directions — no contradiction. The rerank-context-trust plan (issue
  `20261125-093150_ragrem005_rag-rerank-context-trust`) shares `docs/21_rag/rag_04_dto-models-types.md`
  through its `SanitizeResult` fields only, which this Plan does not touch.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether legacy artifacts exist in production that need a migration reader (issue Unresolved Question) | None remaining: `/opt/llm/rag-src/` has zero JSON files, `rag.sqlite` `documents`/`chunks` have zero rows; production readers currently accept no pre-envelope payload | Resolved this cycle: no migration reader; strict validation rejects pre-envelope artifacts with a clear error message | False |
| UNK-02 | The preferred on-disk layout for the active-generation pointer (issue Unresolved Question) | None remaining: owner decision this cycle — flat `chunk/`, generation id in file names, pointer file resolves the active generation | Resolved this cycle; recorded as D1 and the naming assumption | False |
| UNK-03 | Whether the error-sidecar `chunk_index` was intended to stay an integer (issue "Not verified") | None remaining: `scripts/rag/ingestion/file_routing.py:145` stringifies it; chunk indices are one enumerated sequence (`scripts/rag/ingestion/chunk_splitter.py:531-533`) | Resolved this cycle; REQ-004 fixes the sidecar type | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Consumers: `chunk_grouping.py`, `embedding.py`, `file_routing.py`, `ingester.py` (all canonical reader call sites) | 3 | High (91% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_grouping.py` | Modify | Consumers: `ingester.py` import at `:26`; pins in `tests/rag/ingestion/test_chunk_grouping.py` and `test_rag_ingester.py` | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | CLI entry `main()`; pins in `tests/rag/ingestion/test_chunk_splitter.py`; file-name shape observed by `ingester.py` glob | 10 | High (94% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | Consumers: crawl pipeline; pins in `tests/rag/ingestion/test_crawl_persister_lang.py`; field readers in `document_persistence.py` unaffected by added keys | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/file_routing.py` | Modify | Consumers: `ingester.py`; sidecar consumers are ops tooling and docs (`rag_02_01:35`, `rag_05_04`) | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | CLI entry `main()`; MCP ingestion path; pins in `tests/rag/ingestion/test_ingester.py` | 7 | High (97% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_generation_lifecycle.py` | Create | Test-only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/rag/ingestion/test_pipeline_utils_strict.py` | Modify | Test-only | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_grouping.py` | Modify | Test-only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Test-only | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Modify | Test-only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester.py` | Modify | Test-only | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_rag_ingester.py` | Modify | Test-only | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | Modify | Docs consistency gates | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Docs consistency gates | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Docs consistency gates | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | Docs consistency gates | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify | Docs consistency gates | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Modify | Docs consistency gates | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_05-constraints-reference.md` | Modify | Docs consistency gates | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/models_data.py` | Modify | Not assessed (amendment 2026-12-09) | N/A | N/A | Not assessed (amendment 2026-12-09) |
| `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Modify | Not assessed (amendment 2026-12-09) | N/A | N/A | Not assessed (amendment 2026-12-09) |

## Design
Path B classification: the envelope contract is read by four ingestion modules, the MCP
ingestion path, pinned tests, and seven documentation claims, and the generation lifecycle
changes the observable file-name shape that consumers glob, so full inspection was performed.

Architecture: the envelope and the manifest/pointer validation live in
`scripts/rag/ingestion/pipeline_utils.py` because it is already the single canonical
validation seam for both artifact types; the splitter only orchestrates write-validate-activate
around it, grouping keeps only key-shape logic, and routing keeps file movement. No new
module is added; no import cycle is introduced (`pipeline_utils` is the deepest leaf of the
ingestion layer; `chunk_grouping` imports it, `ingester` imports both).

Design decisions (Path B, `skills/python-design/SKILL.md` narrow application):
- **D1 — Layout (owner decision this cycle)**: flat `chunk/` directory, generation id embedded
  in every file name, and a pointer file resolving the active generation. Alternatives
  considered: directory-per-generation with a pointer, and renaming the generation directory
  as the slot — both rejected by the owner's choice; the flat layout keeps every rename
  within one directory per the issue constraint.
- **D2 — Generation id**: deterministic hash of the canonical grouping-key fields plus
  ordered content hashes (see Assumptions); alternative rejected: wall-clock id, which makes
  a rerun produce a different manifest and breaks reproducibility of the validation.
- **D3 — Activation order**: write generation-scoped files under `.tmp`, build the manifest,
  validate the complete set through the canonical reader, then `os.replace` the pointer;
  cleanup of the previous generation runs only after activation succeeds. The current
  prune-before-write order is replaced by this sequence; alternative considered: write-ahead
  prune with rollback — rejected because rollback cannot restore a deleted generation.
- **D4 — Grouping key**: `chunk_type` is removed from `ChunkGeneration` and `generation_id`
  added; `chunk_type` remains a per-chunk field validated per the existing domain. Continuity
  is validated per generation at pre-activation validation, not inside `group()`, so grouping
  stays a pure key operation and validation stays in the shared seam.
- **D5 — Sidecar type**: `file_routing.py` writes `chunk_index` as the validated integer
  instead of `str(chunk_index_raw)`; alternative considered: coerce at read time — rejected
  because the sidecar is the observable artifact the requirement names.
- **D6 — No migration reader**: strict validation with a clear error message is the policy,
  per the resolved Unknown (zero artifacts in production).

Consumer scan results (`tools/scan_change_consumers.py`, seeds `ChunkGeneration`,
`read_chunk_json`):
- `ChunkGeneration`: consumers are `scripts/rag/ingestion/ingester.py` (`:26`, `:499`, target
  row) and the two test files `tests/rag/ingestion/test_chunk_grouping.py:234-250`,
  `tests/rag/ingestion/test_rag_ingester.py:83-95` (target rows).
- `read_chunk_json`: consumers `chunk_grouping.py` (target row), `file_routing.py` (target
  row), `ingester.py` (target row), `embedding.py:78` (non-target, behavior unchanged because
  the reader's returned DTO shape does not change), plus the documentation pins listed in
  Documentation Impact (target rows) and an ADR test citation in `docs/10_adr/adr_01_index.md`
  that names test method names, not the reader contract — `not affected`.
- Crawl payload shape: consumers are `tests/rag/ingestion/test_crawl_persister_lang.py`
  (target row) and field-only readers in `document_persistence.py` (non-target, `not affected`
  by added keys).

Predictable fallout check:
- Module size: all Python targets below the 32768 B gate (largest: `chunk_splitter.py`
  27925 B; adding manifest and activation logic must be watched against the gate —
  `check_module_size.py` is part of the validation plan).
- Skill size: no covered instruction file gains text — `not affected`.
- Pinned counts: grouping key construction pins (`test_chunk_grouping.py:48-60`, `:232-250`,
  `test_rag_ingester.py:83-95`), extra-key pin (`test_pipeline_utils_strict.py:182`), sentinel
  and file-name pins (`test_chunk_splitter.py`), sidecar pins (`test_ingester.py`) — all target
  rows updated in the same release unit.
- Tool inventory / generated blocks: no public tool name or input schema changes — `not affected`.
- Radon: targets are all grade A or B except `RagIngester.ingest_url_group` D(21) and
  `RagIngester.ingest_all` C(14); the pointer-resolution change in `ingester.py` is expected to
  stay flat, and the manifest/activation additions in `chunk_splitter.py` must not push
  `process_file` past grade B — validation plan runs `radon cc` on every changed path.

Operational dependency inspection: production `/opt/llm/rag-src/` has zero artifact files and
`rag.sqlite` has zero `documents`/`chunks` rows, so the naming change has no existing data to
migrate; the three configuration files (`chunk_splitter.toml`, `crawler.toml`, `ingester.toml`)
share one `rag_src_dir` and need no new key; `deploy.sh` rsyncs `scripts/` with no service or
entry change, so deployment impact is file sync only.

Historical: the grouping module and the canonical reader have single-owner stability pins in the
test suite; the prune-before-write order was an intentional earlier decision (the sentinel
`-0000` publish-last pattern at `test_chunk_splitter.py`) that this Plan preserves inside the new
activation order, so no behavior lock beyond the existing characterization tests is needed.

## Implementation steps
1. **Phase 1: Shared validation seam**
   - [ ] Envelope constants, strict envelope validation, version and cross-artifact-type rejection, manifest validation helper, active-generation resolution helper (REQ-001, REQ-002, REQ-003; `scripts/rag/ingestion/pipeline_utils.py`)
   - [ ] Grouping key change: drop `chunk_type`, add `generation_id` (REQ-002; `scripts/rag/ingestion/chunk_grouping.py`)
   - [ ] Modify: add generation_id to ChunkDocument (default empty string, last field) (REQ-002; `scripts/rag/models_data.py`) — amendment 2026-12-09
2. **Phase 2: Write and activation path**
   - [ ] Generation-scoped naming, manifest build, pre-activation validation, atomic pointer activation, post-activation cleanup (REQ-003; `scripts/rag/ingestion/chunk_splitter.py`)
   - [ ] Crawl envelope writing (REQ-001; `scripts/rag/ingestion/crawl_persister.py`)
   - [ ] Integer sidecar `chunk_index` and generation-scoped name preservation (REQ-004; `scripts/rag/ingestion/file_routing.py`)
   - [ ] Active-generation consumption in the ingester (REQ-002, REQ-003; `scripts/rag/ingestion/ingester.py`)
3. **Phase 3: Tests**
   - [ ] Create generation-lifecycle and failure-injection tests (REQ-005, AC-1, AC-3; `tests/rag/ingestion/test_generation_lifecycle.py`)
   - [ ] Update envelope pins, grouping pins, writer/manifest pins, crawl envelope shape pin, sidecar and resolution pins (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; `tests/rag/ingestion/test_pipeline_utils_strict.py`, `tests/rag/ingestion/test_chunk_grouping.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py`)
   - [ ] Modify: give the chunk and crawl fixtures the validated envelope and generation_id (REQ-005; `tests/rag/ingestion/test_rag_ingestion_pipeline.py`) — amendment 2026-12-09
4. **Phase 4: Documentation, deployment verification, and gates**
   - [ ] Update the file-lifecycle, envelope, reader, utils, DTO, error-handling, and constraints claims (REQ-006, AC-4, AC-5; `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`, `docs/21_rag/rag_04_dto-models-types.md`, `docs/21_rag/rag_05_04-error-handling-reference.md`, `docs/21_rag/rag_05_05-constraints-reference.md`)
   - [ ] Run the full validation sequence per `rules/toolchain.md` for every changed path, including the module-size gate on `scripts/rag/ingestion/chunk_splitter.py` and `radon cc`; deployment check: `deploy.sh` copies scripts to `/opt/llm/scripts/` with no entry or service change, and no existing `/opt/llm/rag-src/` artifact requires migration

### Release units
**Unit**: envelope contract with its pins | **Phases**: 1, 3, 4 | **Reason**: the reader becomes strict while the existing extra-key pin and the docs claim describe the permissive behavior; the phase cannot be validated alone until the pin and the documentation wording change in the same unit.

**Unit**: grouping key and continuity with the activation seam | **Phases**: 1, 2, 3, 4 | **Reason**: the grouping key reads `generation_id`, which only exists after the writer and the manifest write path land, and the continuity check is observable only through the new lifecycle tests; the key-shape pins break until the writer lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_grouping.py` | Unit, envelope validation and grouping key shape | `uv run pytest tests/rag/ingestion/test_pipeline_utils_strict.py tests/rag/ingestion/test_chunk_grouping.py` | Pass |
| `scripts/rag/ingestion/chunk_splitter.py` | Unit plus failure injection (activation failure, hash mismatch, missing file) | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/ingestion/test_generation_lifecycle.py` | Pass |
| `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/ingester.py` | Unit, envelope writing, sidecar integer, active-generation resolution | `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingester.py` | Pass |
| Ingestion integration | Regression, existing pins | `uv run pytest tests/integration/test_ingestion_e2e.py` | Pass |
| Non-target consumers | Regression | `uv run pytest tests/rag/ingestion/` | Pass |
| `docs/*.md` rows | Docs consistency gates | `uv run python tools/run_validation_gates.py` (docs checkers) | Pass |
| Whole suite + gates | Full sequence | `uv run python tools/run_validation_gates.py` (full mode) | Pass; diff-cover ≥ 90% on changed lines; module-size and radon gates pass on changed paths |

Coverage baseline (single full-suite run recorded once for this batch, per `rules/ai-execution.md` Tool Usage idempotency): whole `scripts/` total 96%; this cycle's Python targets — `scripts/rag/ingestion/chunk_grouping.py` 92%, `scripts/rag/ingestion/crawl_persister.py` 92%, `scripts/rag/ingestion/file_routing.py` 85%; `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/pipeline_utils.py`, and `scripts/rag/ingestion/ingester.py` are in the pyproject coverage `omit` list and are verified through their integration tests instead. The batch run reported 17651 passed, 4 skipped, 1 failed; the failure (`tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry`, `/memory` not registered) is pre-existing and unrelated to this Plan's scope. The Plan MUST raise coverage of changed lines to the `rules/toolchain.md` section 7 threshold of 90%. The Vulture run on the six Python targets reported no findings (exit 0); Bandit on `scripts/rag/ingestion/` reported only the pre-existing single low-severity finding recorded in the batch baseline.

## Risks
- **Risk**: The generation-scoped file-name shape changes an observable artifact layout, so any ops tooling that reads `chunk/` by the old `{stem}-{idx:04d}.json` pattern could stop finding files → **Mitigation**: production has zero artifacts in `chunk/` today; the naming pattern is documented in `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` in the same release unit, and no code outside the target rows globs `chunk/` this cycle.
- **Risk**: Strict envelope validation rejects previously-accepted artifacts, turning currently-processing runs into failures → **Mitigation**: intended behavior per the issue constraint (clear error message, no silent re-chunking); no legacy artifacts exist in production to be affected; the affected pins and docs claims are target rows.
- **Risk**: Pointer activation and the DB commit are two steps, so a crash between them leaves the pointer pointing at a generation whose rows are not committed → **Mitigation**: activation happens only after pre-activation validation and immediately before the existing per-group commit; failure-injection tests pin that a failed activation cannot move the pointer, and the pre-existing transient-error behavior keeps files in `chunk/` for rerun.
- **Risk**: `chunk_splitter.py` is close to the 32768 B module-size gate (27925 B), and the manifest plus activation code could push it over → **Mitigation**: the validation plan runs `check_module_size.py`; if the gate trips, the module is split with `split_module_nodes.py` before commit — the baseline file records the current size.
- **Risk**: `RagIngester.ingest_url_group` is already grade D(21) and the active-generation check could deepen it → **Mitigation**: resolution stays in the shared helper (Phase 1) and `ingester.py` only calls it; radon is re-run in the validation plan.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Shared validation seam | Completed | — | 20261209-104337 | rows 1-2 |
| 2 | Phase 2: Write and activation path | Completed | — | 20261209-104337 | rows 3-6 |
| 3 | Phase 3: Tests | Completed | — | 20261209-104337 | rows 7-13 |
| 4 | Phase 4: Documentation, deployment verification, and gates | Completed | — | 20261209-104337 | rows 14-21 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261209-101646_01_scripts_rag_ingestion_pipeline_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-101646_02_scripts_rag_ingestion_chunk_grouping.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-101646_03_scripts_rag_ingestion_chunk_splitter.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261209-101646_04_scripts_rag_ingestion_crawl_persister.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-101646_05_scripts_rag_ingestion_file_routing.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-101646_06_scripts_rag_ingestion_ingester.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-101646_07_tests_rag_ingestion_test_generation_lifecycle.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-101646_08_tests_rag_ingestion_test_pipeline_utils_strict.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-101646_09_tests_rag_ingestion_test_chunk_grouping.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-101646_10_tests_rag_ingestion_test_chunk_splitter.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-101646_11_tests_rag_ingestion_test_crawl_persister_lang.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-101646_12_tests_rag_ingestion_test_ingester.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-101646_13_tests_rag_ingestion_test_rag_ingester.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-101646_14_docs_21_rag_rag_02_01_ingestion_pipeline-overview.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-101646_15_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-101646_16_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-101646_17_docs_21_rag_rag_02_07_ingestion_pipeline-utils.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-101646_18_docs_21_rag_rag_04_dto-models-types.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-101646_19_docs_21_rag_rag_05_04-error-handling-reference.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-101646_20_docs_21_rag_rag_05_05-constraints-reference.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-101646_21_scripts_rag_models_data.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-101646_22_tests_rag_ingestion_test_rag_ingestion_pipeline.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-205030
- **Evidence revision**: `e1f441e4220edb2f322db9dc63819d84c816e23e` — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_grouping.py`, `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_generation_lifecycle.py`, `tests/rag/ingestion/test_pipeline_utils_strict.py`, `tests/rag/ingestion/test_chunk_grouping.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py`, `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`, `docs/21_rag/rag_04_dto-models-types.md`, `docs/21_rag/rag_05_04-error-handling-reference.md`, `docs/21_rag/rag_05_05-constraints-reference.md`, `scripts/rag/models_data.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (envelope definition and strict validation: presence, type, allowed values, reject unknown future versions); Background (confirmed): extra envelope keys accepted unvalidated (`scripts/rag/ingestion/pipeline_utils.py:180`); Acceptance Criteria (reader rejects an unsupported schema version) | `scripts/rag/ingestion/pipeline_utils.py` | 1 | AC-2, AC-3 | `tests/rag/ingestion/test_pipeline_utils_strict.py` | Explicit in issue |
| REQ-002 | Required Changes (validate chunk-index continuity across text and code together); evidence: the validation seam is the canonical reader, so continuity is checked in the pre-activation validation helper here (D4) | `scripts/rag/ingestion/pipeline_utils.py` | 1 | AC-2, AC-3 | `tests/rag/ingestion/test_pipeline_utils_strict.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (manifest, pre-activation validation); evidence: `pipeline_utils.py` is the single shared validation seam for both artifact types, so the manifest and pointer validation helpers live here (D3, architecture section) | `scripts/rag/ingestion/pipeline_utils.py` | 1 | AC-2, AC-3 | `tests/rag/ingestion/test_pipeline_utils_strict.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (remove `chunk_type` from the grouping key); Background (confirmed): `chunk_type` is part of `ChunkGeneration` (`scripts/rag/ingestion/chunk_grouping.py:44,58`) | `scripts/rag/ingestion/chunk_grouping.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_grouping.py` | Explicit in issue |
| REQ-003 | Required Changes (temporary generation location, atomic activation, post-activation cleanup); Background (confirmed): forced rebuild prunes before writing (`scripts/rag/ingestion/chunk_splitter.py:293-297`); Constraints (atomicity via rename within one directory); Unresolved Questions resolved this cycle by the owner's flat-layout decision (D1) | `scripts/rag/ingestion/chunk_splitter.py` | 2, 4 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-001 | Required Changes (envelope definition); Background (confirmed): the writer emits `schema_version`, `artifact_type`, `created_by` (`scripts/rag/ingestion/chunk_splitter.py:596-598`) but no `generation_id` | `scripts/rag/ingestion/chunk_splitter.py` | 2, 4 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-001 | Required Changes (envelope definition for crawl and chunk artifacts); Background (confirmed): the crawl persister writes no envelope (`scripts/rag/ingestion/crawl_persister.py:73-84`) | `scripts/rag/ingestion/crawl_persister.py` | 2 | AC-2 | `tests/rag/ingestion/test_crawl_persister_lang.py` | Explicit in issue |
| REQ-004 | Required Changes (keep error-sidecar `chunk_index` values as integers); resolved this cycle: the sidecar writes `str(chunk_index_raw)` (`scripts/rag/ingestion/file_routing.py:145`) | `scripts/rag/ingestion/file_routing.py` | 2 | AC-3 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-002 | Required Changes (generations of one URL never mix); evidence: the consumer globs all chunk files (`scripts/rag/ingestion/ingester.py:190`) and compares the grouping key in `ingest_url_group` (`:241`) | `scripts/rag/ingestion/ingester.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (consumers must not see a partial generation); evidence: the consumer currently resolves files by globbing `chunk/*.json` (`scripts/rag/ingestion/ingester.py:190`), which becomes pointer-based resolution | `scripts/rag/ingestion/ingester.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria (a failed forced rebuild leaves the previous generation usable; missing, corrupted, or hash-mismatched files invalidate the new generation before activation; consumers never see a partial generation) | `tests/rag/ingestion/test_generation_lifecycle.py` | 3 | AC-1, AC-3 | `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-005 | Testing Expectations (unit and failure-injection tests for each acceptance item); evidence: no activation or failure-injection tests exist today in `tests/rag/ingestion/` | `tests/rag/ingestion/test_generation_lifecycle.py` | 3 | AC-1, AC-3 | `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-001 | Required Changes (strict validation on read); evidence: the extra-key pin at `tests/rag/ingestion/test_pipeline_utils_strict.py:182` pins the current permissive envelope behavior | `tests/rag/ingestion/test_pipeline_utils_strict.py` | 3 | AC-2 | `tests/rag/ingestion/test_pipeline_utils_strict.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (unit tests for each acceptance item) | `tests/rag/ingestion/test_pipeline_utils_strict.py` | 3 | AC-2 | `tests/rag/ingestion/test_pipeline_utils_strict.py` | Explicit in issue |
| REQ-002 | Required Changes (remove `chunk_type` from the grouping key); evidence: the payload and key pins at `tests/rag/ingestion/test_chunk_grouping.py:48-60` and `:232-250` pin the current field set including `chunk_type` | `tests/rag/ingestion/test_chunk_grouping.py` | 3 | AC-1 | `tests/rag/ingestion/test_chunk_grouping.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (unit tests for each acceptance item) | `tests/rag/ingestion/test_chunk_grouping.py` | 3 | AC-1 | `tests/rag/ingestion/test_chunk_grouping.py` | Explicit in issue |
| REQ-003 | Required Changes (manifest, pre-activation validation); evidence: the writer-output key-contract pins at `tests/rag/ingestion/test_chunk_splitter.py:967-1005` and the prune pins at `:1255-1365` pin the current naming and prune-before-write order | `tests/rag/ingestion/test_chunk_splitter.py` | 3 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (unit tests for each acceptance item) | `tests/rag/ingestion/test_chunk_splitter.py` | 3 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-001 | Required Changes (envelope definition); evidence: the crawl-payload pins at `tests/rag/ingestion/test_crawl_persister_lang.py:55-83` assert per-field values only, with no envelope keys | `tests/rag/ingestion/test_crawl_persister_lang.py` | 3 | AC-2 | `tests/rag/ingestion/test_crawl_persister_lang.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (unit tests for each acceptance item) | `tests/rag/ingestion/test_crawl_persister_lang.py` | 3 | AC-2 | `tests/rag/ingestion/test_crawl_persister_lang.py` | Explicit in issue |
| REQ-004 | Required Changes (integer `chunk_index` in the sidecar); evidence: the sidecar pins at `tests/rag/ingestion/test_ingester.py:187-190` read the payload written through the stringifying path | `tests/rag/ingestion/test_ingester.py` | 3 | AC-3 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (unit tests for each acceptance item); evidence: active-generation resolution has no test today | `tests/rag/ingestion/test_ingester.py` | 3 | AC-3 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-002 | Required Changes (remove `chunk_type` from the grouping key); evidence: `_group_key` constructs the current key shape at `tests/rag/ingestion/test_rag_ingester.py:83-95` | `tests/rag/ingestion/test_rag_ingester.py` | 3 | AC-1 | `tests/rag/ingestion/test_rag_ingester.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (unit tests for each acceptance item) | `tests/rag/ingestion/test_rag_ingester.py` | 3 | AC-1 | `tests/rag/ingestion/test_rag_ingester.py` | Explicit in issue |
| REQ-003 | Documentation Impact (generation lifecycle); evidence: `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md:35` pins the current flat naming and move-out behavior | `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact (document the artifact envelope and generation lifecycle in the ingestion pipeline documents) | `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` | 4 | AC-4 | N/A | Explicit in issue |
| REQ-001 | Documentation Impact (artifact envelope); evidence: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:129-131` states the envelope keys are accepted but not validated | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 4 | AC-2, AC-4 | N/A | Confirmed by repository evidence |
| REQ-003 | Documentation Impact (generation lifecycle); evidence: the same document pins the writer behavior whose prune-before-write order changes (`scripts/rag/ingestion/chunk_splitter.py:293-297`) | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 4 | AC-2, AC-4 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 4 | AC-2, AC-4 | N/A | Explicit in issue |
| REQ-002 | Required Changes (generations of one URL never mix); evidence: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:40-42` pin the canonical reader of the current flat directory | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 4 | AC-1, AC-4 | N/A | Confirmed by repository evidence |
| REQ-003 | Documentation Impact (generation lifecycle); evidence: active-generation resolution is described in the same section as the current glob behavior | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 4 | AC-1, AC-4 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 4 | AC-1, AC-4 | N/A | Explicit in issue |
| REQ-001 | Documentation Impact (artifact envelope); evidence: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md:71` describes the two reader/validator pairs that become envelope-validated | `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | 4 | AC-2, AC-4 | N/A | Confirmed by repository evidence |
| REQ-003 | Documentation Impact (manifest and pointer validation helpers added to the shared utils section) | `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | 4 | AC-2, AC-4 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact | `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | 4 | AC-2, AC-4 | N/A | Explicit in issue |
| REQ-001 | Documentation Impact (artifact envelope); evidence: `docs/21_rag/rag_04_dto-models-types.md:43` pins the null-to-`""` conversion through the canonical readers | `docs/21_rag/rag_04_dto-models-types.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact | `docs/21_rag/rag_04_dto-models-types.md` | 4 | AC-4 | N/A | Explicit in issue |
| REQ-001 | Documentation Impact (envelope validation failures); evidence: `docs/21_rag/rag_05_04-error-handling-reference.md:64` pins the artifact-validation error table | `docs/21_rag/rag_05_04-error-handling-reference.md` | 4 | AC-3, AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Required Changes (integer `chunk_index`); evidence: `docs/21_rag/rag_05_04-error-handling-reference.md:81` pins the `chunk_index` integer validation rule | `docs/21_rag/rag_05_04-error-handling-reference.md` | 4 | AC-3, AC-4 | N/A | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/21_rag/rag_05_04-error-handling-reference.md` | 4 | AC-3, AC-4 | N/A | Explicit in issue |
| REQ-001 | Required Changes (allowed values); evidence: `docs/21_rag/rag_05_05-constraints-reference.md:36` names the validator definitions as the constraint source for the artifact fields | `docs/21_rag/rag_05_05-constraints-reference.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-006 | Documentation Impact | `docs/21_rag/rag_05_05-constraints-reference.md` | 4 | AC-4 | N/A | Explicit in issue |
| REQ-002 | Amendment 2026-12-09: ChunkGeneration.from_document(data: ChunkDocument) is the only source of the grouping key, so generation_id (REQ-002) must reach it through the DTO; the Plan's earlier statement that no DTO field is added cannot hold. Execute this row first: rows 1 and 2 read the new field | scripts/rag/models_data.py | Phase 1 | AC-1 | `tests/rag/ingestion/test_chunk_grouping.py` | Confirmed by repository evidence |
| REQ-005 | Amendment 2026-12-09: The strict reader rejects payloads without the envelope, and the crawl-shaped fixture _make_chunk_json carries artifact_type chunk, which the cross-artifact-type rule rejects; the whole lifecycle test module writes both shapes through the real readers | tests/rag/ingestion/test_rag_ingestion_pipeline.py | Phase 3 | AC-4 | `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261209-101646 -->
