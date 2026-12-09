## Goal
- Define the embedding validation contract (exact element count, element type rejecting booleans, finiteness) once in a shared helper, apply it at the provider-response boundary and before serialization, and verify every stored vector row with that same contract in RAG consistency checks and recovery verification.

## Priority
Medium

## Scope
- **In-Scope**: one shared validation helper (length, element type rejecting `bool`, finiteness, float32 range); its use by the embed response path, `floats_to_blob`, the storage-path validator, RAG consistency, and recovery verification; the all-row SQL length check with mismatch count and bounded `chunk_id` sample; the stored-vector finiteness count; the documentation contract pins and one new task-scope mapping row.
- **Out-of-Scope**: changing the embedding model or the dimension constant; changing the ingestion failure-reason vocabulary (`IngestionFailureReason.EMBEDDING_FAILED` stays the outcome for a response-path failure); live re-verification of the embedding service response schema after implementation; adding a per-row finiteness scan to the query path.
- **Dependencies**: the typed-probe and all-row-length design of the RAG consistency structured probes plan is already implemented (commit `6597320da`; the plan is archived at `plans/done/20261206-200022_ragrem003_rag-consistency-structured-probes.md`), so the shared db rows no longer wait on it. The artifact generations plan is open but shares only two documentation files with this plan (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_05_05-constraints-reference.md`) and no code file; it is kept as a documentation-ordering dependency only (verified at procedure generation, 20261209).
  - **Depends on**: plans/20261206-205030_ragrem006_rag-artifact-generations.md | phase 4 | documentation ordering only: both plans edit different sections of `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` and `docs/21_rag/rag_05_05-constraints-reference.md`; the code rows of this plan do not touch any file that plan modifies (`scripts/rag/ingestion/embedding.py` is a reference-only row there), and recovery verification is expressed through the existing `RagConsistencyReport` and `recovery_verification.py` detail format, not through an artifact contract.

## Background
The issue reports that a wrong-length or boolean-containing embedding can pass the provider-response check and that a single-row dimension check cannot show the whole vector table is consistent. Verified against current source this cycle: the response check enforces only a non-empty list (`scripts/rag/llm_client.py:298-300`), both element checks accept `bool` because `isinstance(True, int | float)` is true (`scripts/rag/utils.py:165`, `scripts/rag/llm_client.py:300`), and, at the evidence revision of this plan, `_check_embedding_dimension` read one row with `LIMIT 1`. Re-verified 20261209: the structured probes plan has since landed (commit `6597320da`), so `_check_embedding_dimension` (`scripts/db/rag_consistency_queries.py:253-270`) now counts every `chunks_vec` row whose `length(embedding)` differs from `expected_dims * 4` and returns the count plus up to 10 sample `chunk_id` values; `RagConsistencyReport` already carries `dimension_mismatch`, `affected_dimension_chunk_ids`, `overall_state`, and the typed unverified flags. What is still missing is the element-type and finiteness scan of stored rows, the `bool`/length rules at the response boundary, and the recovery detail entry: `_rag_inconsistency_detail` (`scripts/db/recovery_verification.py:33-76`) names neither `dimension_mismatch` nor any stored-vector element finding. The issue's claim that NaN and Infinity reach persistence is refuted in part: `floats_to_blob` already rejects non-finite and out-of-range elements with `math.isfinite` and a float32 range check (`scripts/rag/utils.py:156-176`). `floats_to_blob` is also called with variable lengths (one element and 384 elements in `tests/rag/test_rag_utils.py`, and the query path in `scripts/rag/repository.py:163`), so the helper's expected dimension must be optional: `floats_to_blob` applies type, finiteness, and range only, and the exact-count rule applies where the caller supplies a dimension (response boundary, stored BLOB). The expected dimension is a single code-level constant `QWEN3_EMBEDDING_DIMS = 1024` (`scripts/db/store_protocols.py:22`) read through `get_embedding_dims()` / `get_embedding_bytes()`.

## Problem
A wrong-length or boolean-containing embedding passes the response boundary, so the first invalid row is stored and nearest-neighbor search silently degrades. The consistency check reports a single-row verdict, and recovery verification reports only that verdict plus a count field that no probe fills for stored rows, so a database containing invalid vectors can pass verification as healthy.

## Reason for Change
Validation is defined in three places that do not agree: the response check (non-empty only), `floats_to_blob` (element type accepting `bool`), and `validate_embedding_blob` (bytes length only). One bad vector row breaks search silently; one contract read by all four call sites removes the divergence and makes the stored-table verdict provable.

## Implementation Intent
Put the contract in one shared helper that takes the expected dimension as an injected value, call it from the provider-response path and from `floats_to_blob` before packing, and have the storage-path validator, the SQL length check, and recovery verification report through the same contract with counts and a bounded sample of `chunk_id` values in safe diagnostics.

## Requirements
- `REQ-001`: One shared validation helper defines the embedding contract: exact element count, numeric element type rejecting booleans, strings, and null, finiteness, and float32 range, with the expected dimension supplied by the caller when the caller has one (`None` skips only the count rule, so `floats_to_blob` keeps accepting any non-empty length).
- `REQ-002`: The provider-response path applies the helper, so a wrong-length or boolean element is rejected at the response boundary, and the existing finite and float32-range messages stay as pinned.
- `REQ-003`: `floats_to_blob` applies the same helper before `struct.pack`; booleans, strings, and null are rejected. The existing finite and range checks stay.
- `REQ-004`: The storage-path validator applies the same contract to stored BLOBs: zero bytes, non-multiples of four, and unexpected lengths are mismatches.
- `REQ-005`: The RAG consistency check verifies all stored rows, not one: SQL length check for the whole `chunks_vec` table plus a Python-side finiteness/type scan through the shared helper, reporting a mismatch count and a bounded `chunk_id` sample with expected and observed dimensions.
- `REQ-006`: Recovery verification reports invalid stored vectors, so a database containing them is not reported as healthy.
- `REQ-007`: Diagnostics state count and bounded sample rows with expected and observed dimensions; no vector contents are dumped.
- `REQ-008`: The expected dimension stays defined in one place (`scripts/db/store_protocols.py`); the helper receives it as an argument and the constant is not changed.
- `REQ-009`: The documentation pins that state the validation contract and the helper's layer location are updated, and one task-scope mapping row is added.
- `REQ-010`: Run the full validation sequence for every changed path, including the import-direction contract and the docs consistency gate; no deployment entry change.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed at 20261207: every row
`Verified`, paths audited by `finalize_plan.py`; post-freeze overlap check reported 12 findings,
all judged compatible by Step 8b — see Step 8b judgment below. See `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).
Amended 2026-12-09 (fallout): added tests/rag/test_rag_stages.py — The out-of-range embedding test drives the real get_embedding with two-element valid responses; the response-boundary exact-length rule rejects them, so the fixture must return configured-length vectors to keep the degrade-and-continue assertions meaningful; the verbatim message pins at :341 and :479 stay
Amended 2026-12-09 (fallout): added tests/rag/test_stage_observability.py — The pipeline fixture answers every embed request with a one-element vector through the real get_embedding; the exact-length rule rejects it and would turn the search stage into a failure path the observability assertions do not expect

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/vector_validation.py` | Create | The single helper that defines the contract (exact count, element type rejecting `bool`, finiteness, float32 range) with the expected dimension injected by the caller; it must live in `shared/` because `db` must not import `rag` | REQ-001, REQ-008, AC-1, AC-4 | `rules/ai-execution.md` import contract in `.importlinter` (`db` may not import `rag`, `shared` is the leaf layer); `scripts/db/store_protocols.py:25-31` supplies the dimension to callers (checked in Step 3) | `tests/shared/test_vector_validation.py` | Verified |
| `scripts/rag/utils.py` | Modify | `_validate_float_list` delegates to the shared helper so `bool` is rejected and the message wording stays as pinned | REQ-003, AC-1 | `scripts/rag/utils.py:156-176` element loop accepts `int \| float`; pins at `tests/rag/test_rag_utils.py:40-100` and `tests/rag/test_rag_stages.py:341`, `:479` quote the messages verbatim (checked in Step 3) | `tests/rag/test_rag_utils.py` | Verified |
| `scripts/rag/llm_client.py` | Modify | The response check applies the shared helper: exact configured length at the response boundary, `bool` rejected, existing finite/range messages preserved | REQ-002, AC-1 | `scripts/rag/llm_client.py:298-309` checks only non-empty and accepts `bool`; `tests/rag/test_llm_client_timeout.py:159-163` pins a 2-element response as valid (checked in Step 3) | `tests/rag/test_llm_client_timeout.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_stage_observability.py` | Verified |
| `scripts/rag/ingestion/embedding.py` | Modify | The ingestion response check delegates to the shared helper so the ingestion path uses the same contract | REQ-001, REQ-002, AC-1 | `scripts/rag/ingestion/embedding.py:55-57` duplicate non-empty check; `:106-108` already calls `floats_to_blob` then `validate_embedding_blob` (checked in Step 3) | `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Verified |
| `scripts/db/store_protocols.py` | Modify | `validate_embedding_blob` applies the shared contract to stored BLOBs (zero bytes, non-multiples of four, unexpected lengths) and gains the row-wise element check that SQL cannot express | REQ-004, AC-1, AC-2 | `scripts/db/store_protocols.py:35-44` checks bytes type and exact length only; constant at `:22` unchanged (checked in Step 3) | `tests/db/test_db_store_impl.py` | Verified |
| `scripts/db/models.py` | Modify | Add the stored-vector invalid-element count field to `RagConsistencyReport` so the probe result has a place in the report | REQ-005, REQ-006, AC-2, AC-3 | `scripts/db/models.py:106-142` has `dimension_mismatch` (all-row total) and `affected_dimension_chunk_ids` since `6597320da` but no stored-vector element field; `SessionConsistencyReport` has `non_finite_embedding_count` at `:212-213` (checked in Step 3) | `tests/db/test_rag_consistency.py` | Verified |
| `scripts/db/rag_consistency_queries.py` | Modify | Keep the all-row SQL length check with its bounded `chunk_id` sample (landed in `6597320da`) and add the Python-side scan of stored rows for element type and finiteness through the shared helper, iterated by cursor so the table is not materialized | REQ-004, REQ-005, REQ-007, AC-1, AC-3 | `scripts/db/rag_consistency_queries.py:253-270` already counts every row (window count, `LIMIT 10` sample); SQL cannot decide finiteness or element type for a float32 BLOB, so the scan is Python-side over the rows (checked in Step 3) | `tests/db/test_rag_consistency.py` | Verified |
| `scripts/db/rag_consistency.py` | Modify | Record the stored-vector element count and its bounded sample through the typed probe outcomes already in place (`embedding_unverified`, `overall_state`), and add the matching finding to `_CHECKS` | REQ-005, REQ-006, AC-2, AC-3 | `scripts/db/rag_consistency.py:100-117` derives `dimension_mismatch` and the sample from the all-row probe and sets `embedding_unverified` on `sqlite3.Error`; `_CHECKS` (`:535-562`) lists the finding rules (checked in Step 3) | `tests/db/test_rag_consistency.py` | Verified |
| `scripts/db/recovery_verification.py` | Modify | Report the stored-vector invalid-element finding so recovery verification rejects a database containing invalid vectors | REQ-006, AC-2 | `scripts/db/recovery_verification.py:42-50` emits `embedding_unverified` but has neither a `dim_mismatch` nor a stored-vector element entry for the rag report; `tests/db/test_db_recovery.py:1941-1952` pins the session detail format only, and no existing test pins the rag detail entries (checked in Step 3) | `tests/db/test_db_recovery.py` | Verified |
| `tests/shared/test_vector_validation.py` | Create | Rejection-class tests for the helper: wrong length, `bool`, string, null, non-finite, out-of-range, and the accepted case | REQ-001, AC-1 | `tests/shared/` is the package for shared-layer tests; no existing shared vector test (checked in Step 3) | `tests/shared/test_vector_validation.py` | Verified |
| `tests/rag/test_rag_utils.py` | Modify | Update the pins that assert rejection messages and add the boolean rejection case for `floats_to_blob` | REQ-003, AC-1 | `tests/rag/test_rag_utils.py:40-100` pins non-list, empty, non-numeric, non-finite, and out-of-range messages verbatim (checked in Step 3) | `tests/rag/test_rag_utils.py` | Verified |
| `tests/rag/test_llm_client_timeout.py` | Modify | Update the pins that accept a short response so the response boundary requires the configured length; add the boolean-element case | REQ-002, AC-1 | `tests/rag/test_llm_client_timeout.py:135-163` pins two-element responses as valid (`_EMBED_BODY`) and names the index in the message pins (checked in Step 3) | `tests/rag/test_llm_client_timeout.py` | Verified |
| `tests/db/test_db_store_impl.py` | Modify | Add stored-BLOB rejection cases for zero bytes and non-multiples of four; keep the patched-validator pins green | REQ-004, AC-2 | `tests/db/test_db_store_impl.py:361-403` patches `db.store_impl.validate_embedding_blob`; no zero-length or partial-blob pin exists (checked in Step 3) | `tests/db/test_db_store_impl.py` | Verified |
| `tests/db/test_rag_consistency.py` | Modify | Add the malformed-row-after-valid-row test, the all-row count and bounded sample test, and the stored-vector element count test; update the pins that read `dimension_mismatch` as a single-row verdict | REQ-005, REQ-006, REQ-007, AC-1, AC-3 | `tests/db/test_rag_consistency.py:1081`, `:1113`, `:1342-1385` pin the all-row length probe and the unverified-as-not-healthy rule (checked in Step 3) | `tests/db/test_rag_consistency.py` | Verified |
| `tests/db/test_db_recovery.py` | Modify | Add the invalid-vector rejection case and a new rag detail-entry pin (no rag detail pin exists today) | REQ-006, AC-2, AC-3 | `tests/db/test_db_recovery.py:1941-1952` pins the session detail string only; the rag detail entries have no pin (checked 20261209) | `tests/db/test_db_recovery.py` | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Document the response-boundary contract: exact configured element count, element type rejecting booleans, and the existing finite/range rule | REQ-009, AC-5 | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:91` states only "the vector length must equal the fixed code-level dimension constant" and `:114-115` names the rejection reason; task row "ingester.py changes / API reference" (`docs/00_index.md:187`) (checked in Step 3) | N/A: documentation row | Verified |
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Modify | Update the `floats_to_blob()` contract pin to the shared helper it now delegates to, including boolean rejection | REQ-001, REQ-009, AC-5 | `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:35` states the current `TypeError`/`ValueError` contract (checked in Step 3) | N/A: documentation row | Verified |
| `docs/21_rag/rag_01_system_overview.md` | Modify | Update the Embedding Dimension trust-boundary row to the single contract and the all-row check | REQ-005, REQ-009, AC-5 | `docs/21_rag/rag_01_system_overview.md:166` pins `validate_embedding_blob()` as the contract source (checked in Step 3) | N/A: documentation row | Verified |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify | Document the shared-layer helper location and the import-direction rule that requires it (db cannot import rag) | REQ-001, REQ-008, REQ-009, AC-5 | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md:25` names `db/store_protocols.py` as the helper owner (checked in Step 3) | N/A: documentation row | Verified |
| `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | Modify | Update the pins that list the embedding helpers as defined in `db/store_protocols.py` | REQ-008, REQ-009, AC-5 | `docs/41_db/db_05_api_and_operations-protocol-and-backend.md:20` pins the helper definitions (checked in Step 3) | N/A: documentation row | Verified |
| `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | Modify | Document the all-row stored-vector check, the element-type rule, and the bounded sample in diagnostics | REQ-005, REQ-007, REQ-009, AC-3, AC-5 | `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` carries the consistency descriptions; the task mapping row for the consistency scope is added by the plan this plan depends on (checked in Step 3) | N/A: documentation row | Verified |
| `docs/21_rag/rag_05_05-constraints-reference.md` | Modify | Update the constraints pin that lists the element checks as defined in `scripts/rag/utils.py:floats_to_blob` | REQ-001, REQ-009, AC-5 | `docs/21_rag/rag_05_05-constraints-reference.md:33` names `scripts/rag/utils.py:floats_to_blob` as the code-level constraint source (checked in Step 3) | N/A: documentation row | Verified |
| `docs/40_shared/shared_01_overview.md` | Modify | Add the shared-layer helper to the `shared/` responsibilities section so the helper placement is documented | REQ-001, REQ-009, AC-5 | `docs/40_shared/shared_01_overview.md:83-100` lists `shared/` responsibilities and the import-direction rule; task row "Shared infra spec" (`docs/00_index.md:126`) (checked in Step 3) | N/A: documentation row | Verified |
| `docs/00_index.md` | Modify | Add the "Document References by Task" row for the embedding validation contract scope | REQ-009, AC-5 | `docs/00_index.md` "Document References by Task" has no row for the embedding validation contract scope (grep this cycle) | N/A: documentation row | Verified |
| `deploy/deploy.sh` | Verify only | No entry or cp-line change: the new shared module and the changed scripts ride the existing `scripts/` rsync | REQ-010, AC-6 | `deploy/deploy.sh:72-77` rsyncs `${REPO_ROOT}/scripts/` to `/opt/llm/scripts/` (checked in Step 3) | N/A: inspection of the rsync lines, no test asserts deploy.sh content | Verified |
| `tests/rag/test_rag_stages.py` | Modify | The out-of-range embedding test drives the real get_embedding with two-element valid responses; the response-boundary exact-length rule rejects them, so the fixture must return configured-length vectors to keep the degrade-and-continue assertions meaningful; the verbatim message pins at :341 and :479 stay | REQ-002 / AC-1 | `tests/rag/test_rag_stages.py:371` builds `{"embedding": [1e300] if content == "q_bad" else [0.1, 0.2]}` and calls the real `get_embedding` through `scripts/rag/stages/search.py:91` | `tests/rag/test_rag_stages.py` | Verified |
| `tests/rag/test_stage_observability.py` | Modify | The pipeline fixture answers every embed request with a one-element vector through the real get_embedding; the exact-length rule rejects it and would turn the search stage into a failure path the observability assertions do not expect | REQ-002 / AC-1 | `tests/rag/test_stage_observability.py:50` sets `mock_resp.content = b'{"embedding": [0.1]}'` on the HTTP client used by `RagPipeline` | `tests/rag/test_stage_observability.py` | Verified |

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
| `.importlinter` | The layer contract that forces the helper into `shared/`: `db` must not import `rag`, `shared` is a leaf | REQ-001, target `scripts/shared/vector_validation.py` |
| `scripts/db/store_protocols.py` | Supplies `get_embedding_dims()` and `get_embedding_bytes()` to callers; the single place the dimension is defined | REQ-008, target `scripts/db/store_protocols.py` |
| `tests/conftest.py` | Imports `get_embedding_dims()` for fixtures; the shared test fixtures for the stored-table test | REQ-005, target `tests/db/test_rag_consistency.py` |
| `tests/rag/ingestion/test_ingester.py` | Pins the current ingestion outcome classification at `:332`, `:440` (`EMBEDDING_FAILED`) and `:486` (`VALIDATION_FAILED` after `get_embedding` returns); these pins must stay green | REQ-002, Out-of-Scope (failure-reason vocabulary unchanged) |
| `scripts/rag/repository.py` | Calls `floats_to_blob` at `:163` on the query path; must keep working without the ingestion response check | REQ-003, target `scripts/rag/utils.py` |
| `scripts/db/session_consistency.py` | Calls `validate_embedding_blob` at `:156`; the session-side consumer of the storage contract | REQ-004, target `scripts/db/store_protocols.py` |
| `docs/00_governance/governance_04_documentation-checks.md` | The docs consistency gate that checks the documentation claims updated by REQ-009 | REQ-009 |
| `rules/toolchain.md` | Section 7 diff-cover sequence and the changed-path gate list for REQ-010 | REQ-010 |

## Acceptance Criteria
- AC-1: Invalid API responses — wrong length, `bool`, string, null — are rejected at the provider-response boundary and before serialization, and are classified as validation failures at the call sites that already raise `ValueError` (REQ-002, REQ-003, REQ-004).
- AC-2: A stored table with a valid first row and a malformed second row is detected, and recovery verification reports a database containing invalid vectors as not healthy (REQ-004, REQ-006).
- AC-3: Diagnostics identify the mismatch count and a bounded `chunk_id` sample with expected and observed dimensions, and contain no vector contents (REQ-005, REQ-007).
- AC-4: The dimension is defined in exactly one place and is not changed; the helper receives it as an argument (REQ-008).
- AC-5: The documentation pins that state the contract name the shared helper and the all-row check, and `docs/00_index.md` maps the task scope (REQ-009).
- AC-6: The full validation sequence for every changed path runs clean, including the import-direction contract for the helper's layer placement and the docs consistency gate (REQ-010).

## Tests
- Helper rejection-class tests in `tests/shared/test_vector_validation.py` (REQ-001, AC-1, AC-4): wrong length, `bool`, string, null, non-finite, out-of-range, and the accepted case.
- `tests/rag/test_rag_utils.py` (REQ-003, AC-1): boolean rejection through `floats_to_blob`, plus the existing message pins kept green.
- `tests/rag/test_llm_client_timeout.py` (REQ-002, AC-1): response-boundary length and boolean-element rejection; the short-response validity pins updated.
- `tests/rag/ingestion/test_rag_ingestion_pipeline.py` and `tests/rag/ingestion/test_rag_utils.py` call-site tests (REQ-001, REQ-002, AC-1): the ingestion path uses the shared helper; `tests/rag/ingestion/test_ingester.py` reference pins stay green.
- `tests/db/test_db_store_impl.py` (REQ-004, AC-2): zero-byte, non-multiple-of-four, and unexpected-length BLOBs.
- Stored-table test in `tests/db/test_rag_consistency.py` (REQ-005, REQ-007, AC-2, AC-3): a valid row followed by a malformed row, count plus bounded sample, no vector contents in the diagnostic text.
- Recovery verification test in `tests/db/test_db_recovery.py` (REQ-006, AC-2, AC-3): invalid vectors rejected, detail-entry summary updated.
- Whole-suite run and changed-path gates per `rules/toolchain.md`, including `lint-imports` for the helper's layer placement and the docs consistency gate for REQ-009.

## Documentation Impact
Per `docs/00_index.md` "Document References by Task":
- Ingestion contract: task row "ingester.py changes / API reference" (`docs/00_index.md:187`) → `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` (REQ-009, AC-5).
- Shared helper placement: task row "Shared infra spec (config, logging, types, constants)" (`docs/00_index.md:126`) → `docs/40_shared/shared_01_overview.md` (REQ-001, REQ-009, AC-5).
- DB helper boundary: task rows "DB layer spec" (`docs/00_index.md:124`) and "SQLite / DB connection / WAL / transactions" (`docs/00_index.md:196`) → `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` (REQ-008, REQ-009, AC-5).
- RAG overview trust boundary and constraints: task row "RAG pipeline spec" (`docs/00_index.md:122`) → `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_05_05-constraints-reference.md` (REQ-005, REQ-009, AC-5).
- Consistency checks and the ingestion utilities pins: `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` and `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`; the consistency task-scope row is added by the plan this plan depends on, so this plan adds one row for the embedding validation contract scope in `docs/00_index.md` (REQ-009, AC-5).

## Assumptions
- The dimension constant `QWEN3_EMBEDDING_DIMS = 1024` is not changed (issue Out of Scope and AI Implementation Instruction).
- The helper's rejection vocabulary keeps the existing `TypeError`/`ValueError` types so the message pins stay valid; wording changes are limited to the pins this plan updates.
- Finiteness and element type for stored rows are checked in Python over the stored BLOBs because SQL cannot express them for float32 BLOBs; the check is bounded by the same sample limit as the length check.
- The provider-response length rule applies at the response boundary, which makes the test fixtures that currently return a short embedding conform to the configured dimension.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the embedding service always returns 1,024 elements for the selected model | The live endpoint answered `501 not_supported_error` ("This server does not support embeddings. Start it with `--embeddings`") at the read-only probe the user approved this cycle; `/v1/models` reports `Qwen3-Embedding-0.6B-Q8_0.gguf` with `capabilities: ["completion"]`, and `ss -ltnpH 'sport = :8081'` shows no listener on the dev host | Record as an operational observation, not as a validation requirement: the response-boundary length rule is enforced against `get_embedding_dims()` regardless of the service's current capability. Resolve by restarting the service with `--embeddings` and running one read-only request when the implementation phase tests against the live endpoint | False |
| UNK-02 | Whether a bounded sample limit for the stored-vector element scan should be a new key or reuse the bounded-sample pattern recorded by the consistency probes plan | The plan this plan depends on defines the bounded `chunk_id` sample for the length check; no key exists yet | Resolved 20261209: the structured probes plan landed with a fixed sample of 10 (`LIMIT 10` in `_check_embedding_dimension`); reuse that constant pattern, no new key | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/vector_validation.py` | Create | Medium | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/rag/utils.py` | Modify | Medium | 2 | High (77% single author) | not applicable (rsynced) |
| `scripts/rag/llm_client.py` | Modify | Medium | 6 | High (90% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/embedding.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/store_protocols.py` | Modify | High | 2 | High (87% single author) | not applicable (rsynced) |
| `scripts/db/models.py` | Modify | Medium | 3 | High (95% single author) | not applicable (rsynced) |
| `scripts/db/rag_consistency_queries.py` | Modify | Medium | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/rag_consistency.py` | Modify | Medium | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/recovery_verification.py` | Modify | Medium | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_vector_validation.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/rag/test_rag_utils.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_llm_client_timeout.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_store_impl.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_rag_consistency.py` | Modify | Medium | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_recovery.py` | Modify | Medium | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_01_system_overview.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_05-constraints-reference.md` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_01_overview.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/00_index.md` | Modify | Medium | 3 | High (100% single author) | not applicable (rsynced) |
| `deploy/deploy.sh` | Modify | Low | 3 | High (100% single author) | not applicable (not rsynced) |
| `tests/rag/test_rag_stages.py` | Modify | Not assessed (amendment 2026-12-09) | N/A | N/A | Not assessed (amendment 2026-12-09) |
| `tests/rag/test_stage_observability.py` | Modify | Not assessed (amendment 2026-12-09) | N/A | N/A | Not assessed (amendment 2026-12-09) |

## Design
Path B classification: the contract is a runtime-facing validation interface consumed by
four call sites in two layers, it introduces a new module under `scripts/shared/`, and it
changes the observable report fields, so full inspection was performed. 25 target rows.

Architecture: the helper lives in `scripts/shared/vector_validation.py` because `db` must
not import `rag` and `shared` is the leaf layer that both may import (`.importlinter`,
`lint-imports`: 10 contracts kept, 0 broken). The expected dimension is not imported into
the helper; callers pass `get_embedding_dims()` / `get_embedding_bytes()` from
`scripts/db/store_protocols.py`, which keeps the "dimension defined in one place" constraint
and keeps `shared/` free of db imports. `scripts/rag/utils.py`, `scripts/rag/llm_client.py`,
`scripts/rag/ingestion/embedding.py`, and `scripts/db/store_protocols.py` call the helper;
`scripts/db/rag_consistency_queries.py` uses it for the row-wise scan and keeps SQL for the
length check, which SQL can express.

Dependency graphing (`tools/scan_change_consumers.py`, seeds `floats_to_blob`,
`validate_embedding_blob`, `get_embedding`, `_validate_float_list`): consumers are
`scripts/rag/ingestion/embedding.py:21,106`, `scripts/rag/repository.py:17,163` (reference
row, unchanged behavior for conforming vectors), `scripts/db/store_impl.py:17,46,54`,
`scripts/db/session_consistency.py:23,156`, `scripts/db/rag_consistency_queries.py`,
`scripts/rag/stages/search.py:48,89`, plus the pinned test call sites listed in the target
table. `universal-ctags` is not available; `pydeps v3.0.6` is installed but the consumer
scan and `rg` patterns were used as the graph, per `rules/skill-runtime.md` Tool
availability guard.

Design decisions (Path B, `skills/python-design/SKILL.md` narrow application):
- **D1 — one contract point**: the shared helper is the only place the contract is defined;
  alternatives considered: keeping `rag.utils` as the owner and importing it from `db` —
  rejected by the import contract; duplicating the checks at each call site — rejected by
  the issue's Reason for Change.
- **D2 — dimension injection**: the helper takes the expected dimension as an argument
  rather than importing `db.store_protocols` (and as an optional argument, because `floats_to_blob` has no fixed length), because `shared` is the leaf layer; the
  alternative (helper in `db`) would break `rag`'s and `shared`'s use of the same contract.
- **D3 — SQL plus Python**: the length rule stays in SQL for all rows; finiteness and element
  type cannot be decided for float32 BLOBs in SQL, so the scan runs in Python through the
  same helper with the bounded sample. Alternative considered: a pure-SQL check — impossible
  for element types; alternative considered: a full-table Python scan without a bound —
  rejected by the bounded-sample requirement.
- **D4 — message stability**: existing `TypeError`/`ValueError` message shapes are preserved
  so the pins at `tests/rag/test_rag_stages.py:341`, `:479` and `tests/rag/test_rag_utils.py`
  stay green; the pins that assert a short response is valid are updated in the same release
  unit as the contract.
- **D5 (corrected at execution, 20261209)** — the ingestion `get_embedding` applies the element rules only; the exact length is enforced by `validate_embedding_blob` after the call (shared contract, `VALIDATION_FAILED`, no retry), because `tests/rag/ingestion/test_ingester.py:470-486`, `:748-788` pin that behavior through the real response path. The query-path `get_embedding` in `scripts/rag/llm_client.py` enforces the length at the response boundary.
- **D5 — response-boundary classification**: the response path raises the same `ValueError`
  the call sites already classify as a validation failure; the ingestion failure-reason
  vocabulary is not changed (Out of Scope), so `tests/rag/ingestion/test_ingester.py:332`,
  `:440`, `:486` stay green.

Fallout found at procedure generation (20261209): `tests/rag/test_rag_stages.py:371` and `tests/rag/test_stage_observability.py:50` drive the real `get_embedding` with short valid vectors, so the response-boundary length rule changes their outcome; both were added as rows 26 and 27 (class fallout). `tests/rag/ingestion/test_rag_ingester.py:139` defines a 768-element response body, but the only test that routes that client into `EmbeddingService` (`:274`) forces `httpx.RequestError` before any body is read, and the other users replace only `ingester._client`; it is not a target (re-check when running the suite).

Predictable fallout check:
- Module size: every Python target is below the 32768 B gate (`scripts/rag/utils.py` 6707 B,
  `scripts/rag/llm_client.py` 11677 B, `scripts/rag/ingestion/embedding.py` 4586 B,
  `scripts/db/store_protocols.py` 4372 B, `scripts/db/rag_consistency.py` 19567 B,
  `scripts/db/rag_consistency_queries.py` 10754 B, `scripts/db/recovery_verification.py`
  9161 B) — `not affected: no split row`.
- Pinned counts: the pins updated by this plan (`tests/rag/test_rag_utils.py`,
  `tests/rag/test_llm_client_timeout.py`, `tests/db/test_rag_consistency.py`,
  `tests/db/test_db_recovery.py`, `tests/db/test_db_store_impl.py`) are target rows in the
  same release unit; `tests/db/test_embedding_dimension.py:11` pins the constant value and
  must stay green (`not affected: constant unchanged`).
- Tool inventory / generated blocks: no public tool name or input schema changes —
  `not affected`. The new `scripts/shared/` module is documented in the `shared/`
  responsibilities section of `docs/40_shared/shared_01_overview.md`, which is a target row.
- Radon: `scripts/rag/utils.py::_validate_float_list` B(7), `scripts/rag/llm_client.py::get_embedding`
  B(7), `scripts/rag/ingestion/embedding.py::EmbeddingService.get_embedding` B(8),
  `EmbeddingService.embed_and_store` B(8); the helper's per-rule checks live in small
  functions so the delegating functions do not exceed their current grade — `radon cc` is
  re-run in the validation plan.
- vulture and bandit on the Cycle 9 targets: vulture reports only `scripts/db/store_protocols.py`
  protocol-parameter names (12 findings, pre-existing, not this plan's code); bandit reports
  only `assert_used` in `scripts/rag/llm_client.py:77` and one further pre-existing finding —
  `not affected`.

Operational dependency inspection: no process holds the RAG database (`fuser` reports the
file does not exist on the dev host; production rows are zero); `ss -ltnpH 'sport = :8081'`
reports no listener, so no service restart is required by this plan. `pip-audit` is not
available and no dependency upgrade is planned. `deploy/deploy.sh:72-77` rsyncs `scripts/`
to `/opt/llm/scripts/`; the new helper rides that copy, so no cp line or service entry
changes. Persisted schema check: the plan does not change DDL, a schema version, or a
migration — `not applicable`.

Historical: `git log --name-only --since=30.days` churn is recorded in the Affected areas
table; every file is single-author (Bus Factor High), so the pins listed above are the
characterization locks for this behavior. The response-boundary rejection messages are
locked by `tests/rag/test_llm_client_timeout.py:144-156`, the single-row verdict by
`tests/db/test_rag_consistency.py:1081` and `:1149`, and the detail-entry format by
`tests/db/test_db_recovery.py:1952`; this plan changes only the pins that assert behavior the
issue asks to change, and any unintended change would show as a pin failure.

Post-freeze overlap check (`finalize_plan.py --stage post-freeze`, 12 findings, all judged compatible here): the RAG consistency structured probes plan (issue `20261125-093150_ragrem003_rag-consistency-structured-probes`) targeted `scripts/db/models.py`, `scripts/db/rag_consistency_queries.py`, `scripts/db/rag_consistency.py`, `tests/db/test_rag_consistency.py`, and `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`. It is implemented and archived (commit `6597320da`, re-verified 20261209), so its typed outcomes and the all-row length check are part of the base this plan extends; this plan adds only the stored-vector element-type count and documents the element rule in the same documentation row.

The RAG rerank context trust plan (issue `20261125-093147_ragrem005_rag-rerank-context-trust`)
also targets `scripts/rag/llm_client.py`, `scripts/rag/utils.py`, `tests/rag/test_rag_utils.py`, and
`docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`. It changes `cross_encoder_rerank`
and the `_INJECTION_PATTERNS` sanitization contract; this plan changes `get_embedding` and
`_validate_float_list`. Different functions and different documentation rows in the same files, so
additive in both directions.

The RAG artifact generations plan (issue `20261125-093151_ragrem006_rag-artifact-generations`) and
the ingest exit routing plan (issue `20261125-093152_ragrem007_rag-ingest-exit-routing`) also target
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` and `docs/21_rag/rag_05_05-constraints-reference.md`.
They document canonical-reader generation resolution, envelope field constraints, and routing results;
this plan documents the provider-response validation contract in the same files. Different sections,
additive.

`docs/00_index.md` is targeted by six Frozen Plans, each adding its own task-scope mapping row; the
embedding validation contract row named by this plan is not claimed by any of the other five —
additive, no contradiction.


## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Shared contract helper**
   - [ ] Create the helper with the length, element-type, finiteness, and float32-range rules, the expected dimension supplied by the caller, and the existing message shapes preserved (REQ-001, REQ-008; `scripts/shared/vector_validation.py`)
   - [ ] Add the rejection-class tests for every class and the accepted case (REQ-001, AC-1; `tests/shared/test_vector_validation.py`)
2. **Phase 2: Call sites use the contract**
   - [ ] `_validate_float_list` delegates to the helper and rejects `bool` before packing (REQ-003, AC-1; `scripts/rag/utils.py`)
   - [ ] The provider-response check applies the exact configured length and rejects `bool` (REQ-002, AC-1; `scripts/rag/llm_client.py`)
   - [ ] The ingestion response check delegates to the helper (REQ-001, REQ-002, AC-1; `scripts/rag/ingestion/embedding.py`)
   - [ ] `validate_embedding_blob` applies the contract to stored BLOBs including zero bytes and non-multiples of four, and gains the row-wise element check (REQ-004, AC-1, AC-2; `scripts/db/store_protocols.py`)
   - [ ] Update the pins for the new rejection classes and the response-boundary length rule, keeping the message pins green (REQ-002, REQ-003, AC-1; `tests/rag/test_rag_utils.py`, `tests/rag/test_llm_client_timeout.py`)
   - [ ] Modify (REQ-002; `tests/rag/test_rag_stages.py`) — amendment 2026-12-09
   - [ ] Modify (REQ-002; `tests/rag/test_stage_observability.py`) — amendment 2026-12-09
3. **Phase 3: Stored-row verification**
   - [ ] Add the stored-vector invalid-element count field to the report (REQ-005, REQ-006, AC-2; `scripts/db/models.py`)
   - [ ] Replace the single-row check with the all-row SQL length check plus the bounded `chunk_id` sample, and scan stored rows through the helper (REQ-004, REQ-005, REQ-007, AC-1, AC-3; `scripts/db/rag_consistency_queries.py`)
   - [ ] Record the all-row and element outcomes through the typed probe result, without dumping vector contents (REQ-005, REQ-006, REQ-007, AC-2, AC-3; `scripts/db/rag_consistency.py`)
   - [ ] Report the stored-vector finding in recovery verification (REQ-006, AC-2; `scripts/db/recovery_verification.py`)
   - [ ] Add the malformed-row-after-valid-row, count, and bounded-sample tests (REQ-005, REQ-006, REQ-007, AC-1, AC-2, AC-3; `tests/db/test_rag_consistency.py`)
   - [ ] Add the invalid-vector rejection test and update the pinned detail line (REQ-006, AC-2, AC-3; `tests/db/test_db_recovery.py`)
   - [ ] Add the stored-BLOB rejection tests (REQ-004, AC-2; `tests/db/test_db_store_impl.py`)
4. **Phase 4: Documentation and gates**
   - [ ] Update the contract pins and the helper placement (REQ-009, AC-5; `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`, `docs/21_rag/rag_01_system_overview.md`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`, `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`, `docs/21_rag/rag_05_05-constraints-reference.md`, `docs/40_shared/shared_01_overview.md`)
   - [ ] Add the task-scope mapping row for the embedding validation contract (REQ-009, AC-5; `docs/00_index.md`)
5. **Phase 5: Deployment and verification**
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change must be committed and pushed first and deploying is the user's decision; `deploy/deploy.sh` needs no entry or cp-line change because the new module rides the existing `scripts/` rsync (REQ-010; `deploy/deploy.sh`)
   - [ ] Run the full validation sequence per `rules/toolchain.md` for every changed path, including `lint-imports` and the docs consistency gate (REQ-010)

### Release units
**Unit**: contract helper with its pinned call sites | **Phases**: 1, 2 | **Reason**: the helper exists before the call sites delegate to it, and the response-boundary length rule breaks the pins that currently accept a short response (`tests/rag/test_llm_client_timeout.py:159-163`) until the Phase 2 pin updates land, so Phase 1 cannot be validated alone.

**Unit**: stored-vector verification with its pins and documentation | **Phases**: 3, 4 | **Reason**: the new report field, the all-row probe result, and the recovery detail entry are observable only through the tests and the documentation claims that name them; the docs consistency gate reads the same contract the Phase 3 tests pin, so a phase cannot be validated alone until the other lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/vector_validation.py` | Unit: rejection classes and accepted case | `uv run pytest tests/shared/test_vector_validation.py` | Every rejection class raises with its message; accepted case returns unchanged |
| `scripts/rag/utils.py`, `tests/rag/test_rag_utils.py`, `tests/rag/test_rag_stages.py` | Unit: boolean rejection; existing message pins | `uv run pytest tests/rag/test_rag_utils.py tests/rag/test_rag_stages.py` | `bool` rejected; existing pins green |
| `scripts/rag/llm_client.py`, `tests/rag/test_llm_client_timeout.py` | Unit: response-boundary length and element type | `uv run pytest tests/rag/test_llm_client_timeout.py` | Short response rejected; updated pins green |
| `scripts/rag/ingestion/embedding.py` | Unit plus reference pins | `uv run pytest tests/rag/ingestion/test_rag_ingestion_pipeline.py tests/rag/ingestion/test_ingester.py` | Ingestion uses the shared helper; failure-reason pins unchanged and green |
| `scripts/db/store_protocols.py`, `tests/db/test_db_store_impl.py` | Unit: zero-byte, partial, unexpected-length BLOBs | `uv run pytest tests/db/test_db_store_impl.py` | New rejection classes raise; patched-validator pins green |
| `scripts/db/models.py`, `scripts/db/rag_consistency_queries.py`, `scripts/db/rag_consistency.py` | Unit: all-row count, bounded sample, no vector contents in diagnostics | `uv run pytest tests/db/test_rag_consistency.py` | Malformed row after a valid row detected; sample bounded; no vector contents in the diagnostic text |
| `scripts/db/recovery_verification.py`, `tests/db/test_db_recovery.py` | Unit: invalid vectors rejected, detail format | `uv run pytest tests/db/test_db_recovery.py` | Database with invalid vectors is not reported healthy; detail line updated |
| Docs targets | Docs consistency gate for the contract claims and the new mapping row | `uv run python tools/run_validation_gates.py` after `git add -N` for new files | No stale claim, no unregistered Needs-Confirmation marker, no `tools/`↔`TOOL_DESCRIPTIONS.md` drift |
| Whole change | Full suite and changed-path gates | `uv run pytest`; `uv run lint-imports`; `uv run radon cc -s` on the targets; `uv run vulture` and `uv run bandit` on the changed paths; `uv run python tools/check_workitem_structure.py --kind plan --file plans/20261207-065349_ragrem009_rag-embedding-validation.md` | 10 import-linter contracts kept; diff-cover raised to the `rules/toolchain.md` section 7 threshold (baseline recorded below); changed-path gates report no new findings |

Baseline recorded this cycle (Path B scope `scripts/` plus this plan's `tools/` targets, none):
- diff-cover baseline: 17651 passed / 4 skipped / 1 failed across the whole suite at the batch baseline recorded in Cycle 1, reused per `rules/toolchain.md` section 7; the single failure is the pre-existing `tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry`, unrelated to this plan. The plan must raise coverage of the changed paths to the `rules/toolchain.md` section 7 threshold.
- radon on this cycle's targets is recorded above (design section); vulture and bandit on this cycle's targets report only pre-existing findings.

## Risks
- **Risk**: changing the helper's message wording breaks pins that quote it verbatim (`tests/rag/test_rag_stages.py:341`, `:479`) → **Mitigation**: preserve the message shapes and update only the pins this plan lists; run the pinned test files before the changed-path gate.
- **Risk**: `isinstance(True, int | float)` is relied on by callers that pass `numpy` scalars or `Decimal` values, and rejecting `bool` could change accepted input → **Mitigation**: the change is a strict rejection of `bool` only; numeric elements that are not `bool` keep the current behavior, and the accepted-case test in `tests/shared/test_vector_validation.py` locks it.
- **Risk**: response-boundary exact-length enforcement breaks fixtures that return short embeddings (`tests/rag/test_llm_client_timeout.py:159-163`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py:465`) → **Mitigation**: the pins are updated in the same release unit as the contract; the fixture at `tests/rag/ingestion/test_rag_ingestion_pipeline.py:465` already builds a full-length vector through `get_embedding_dims()`.
- **Risk**: a Python-side scan of every stored row can be slow on a large table → **Mitigation**: length stays in SQL for all rows; the element scan reports a count and a bounded sample only, per the dependent plan's bounded-sample pattern, and the diagnostic text contains no vector contents.
- **Risk**: the artifact generations plan is open and edits two documentation files shared with this plan → **Mitigation**: the code rows do not overlap; the documentation rows add different sections, and the procedures carry the gated marker until the owner clears it.
- **Risk**: the live embedding service currently answers `501` for embeddings, so an end-to-end response-boundary test cannot run against it → **Mitigation**: the response-boundary rule is tested with stub responses; the operational observation is recorded in Unknowns (UNK-01) and does not gate the implementation.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Shared contract helper and its rejection-class tests (`scripts/shared/vector_validation.py`, `tests/shared/test_vector_validation.py`) | Completed | — | 20261209-100432 |  |
| 2 | Call sites delegate to the contract; pins updated (`scripts/rag/utils.py`, `scripts/rag/llm_client.py`, `scripts/rag/ingestion/embedding.py`, `scripts/db/store_protocols.py`, `tests/rag/test_rag_utils.py`, `tests/rag/test_llm_client_timeout.py`) | Completed | — | 20261209-100432 |  |
| 3 | Stored-row verification, report field, recovery detail, and tests (`scripts/db/models.py`, `scripts/db/rag_consistency_queries.py`, `scripts/db/rag_consistency.py`, `scripts/db/recovery_verification.py`, `tests/db/test_rag_consistency.py`, `tests/db/test_db_recovery.py`, `tests/db/test_db_store_impl.py`) | Completed | — | 20261209-100432 |  |
| 4 | Documentation pins and the task-scope mapping row (docs target rows) | Completed | — | 20261209-100432 |  |
| 5 | Deployment hand-off and full validation gates (`deploy/deploy.sh`) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261209-093804_01_scripts_shared_vector_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-093804_02_scripts_rag_utils.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-093804_03_scripts_rag_llm_client.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-093804_04_scripts_rag_ingestion_embedding.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-093804_05_scripts_db_store_protocols.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-093804_06_scripts_db_models.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-093804_07_scripts_db_rag_consistency_queries.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-093804_08_scripts_db_rag_consistency.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-093804_09_scripts_db_recovery_verification.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-093804_10_tests_shared_test_vector_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-093804_11_tests_rag_test_rag_utils.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-093804_12_tests_rag_test_llm_client_timeout.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-093804_13_tests_db_test_db_store_impl.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-093804_14_tests_db_test_rag_consistency.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-093804_15_tests_db_test_db_recovery.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-093804_16_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093804_17_docs_21_rag_rag_02_09_ingestion_pipeline-shared-utilities.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093804_18_docs_21_rag_rag_01_system_overview.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093804_19_docs_41_db_db_04_api_and_operations-module-boundaries-and-helper.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093804_20_docs_41_db_db_05_api_and_operations-protocol-and-backend.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093804_21_docs_21_rag_rag_05_07-rag-index-consistency-checks.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093804_22_docs_21_rag_rag_05_05-constraints-reference.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093804_23_docs_40_shared_shared_01_overview.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093804_24_docs_00_index.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093804_25_deploy_deploy.sh.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-093804_26_tests_rag_test_rag_stages.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-093804_27_tests_rag_test_stage_observability.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261207-065349
- **Evidence revision**: `e1f441e4220edb2f322db9dc63819d84c816e23e` — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `scripts/shared/vector_validation.py`, `scripts/rag/utils.py`, `scripts/rag/llm_client.py`, `scripts/rag/ingestion/embedding.py`, `scripts/db/store_protocols.py`, `scripts/db/models.py`, `scripts/db/rag_consistency_queries.py`, `scripts/db/rag_consistency.py`, `scripts/db/recovery_verification.py`, `tests/shared/test_vector_validation.py`, `tests/rag/test_rag_utils.py`, `tests/rag/test_llm_client_timeout.py`, `tests/db/test_db_store_impl.py`, `tests/db/test_rag_consistency.py`, `tests/db/test_db_recovery.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`, `docs/21_rag/rag_01_system_overview.md`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`, `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`, `docs/21_rag/rag_05_05-constraints-reference.md`, `docs/40_shared/shared_01_overview.md`, `docs/00_index.md`, `deploy/deploy.sh`, `tests/rag/test_rag_stages.py`, `tests/rag/test_stage_observability.py` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (one helper reused by the response path, `floats_to_blob`, consistency, recovery); three definitions found in Step 3: `scripts/rag/utils.py:156-176`, `scripts/rag/llm_client.py:298-309`, `scripts/db/store_protocols.py:35-44` | `scripts/shared/vector_validation.py` | 1 | AC-1, AC-4 | `tests/shared/test_vector_validation.py` | Derived from confirmed evidence |
| REQ-008 | Constraints: the expected dimension stays defined in one place; `scripts/db/store_protocols.py:22` | `scripts/shared/vector_validation.py` | 1 | AC-1, AC-4 | `tests/shared/test_vector_validation.py` | Explicit in issue |
| REQ-003 | Background, Confirmed in part: `isinstance(True, int or float)` at `scripts/rag/utils.py:165`; Refuted in part: finite and float32-range checks already exist at `scripts/rag/utils.py:168-176` | `scripts/rag/utils.py` | 2 | AC-1 | `tests/rag/test_rag_utils.py` | Confirmed by repository evidence |
| REQ-002 | Background, Confirmed in part: `scripts/rag/llm_client.py:298-300` enforces only a non-empty list and accepts `bool` | `scripts/rag/llm_client.py` | 2 | AC-1 | `tests/rag/test_llm_client_timeout.py` | Confirmed by repository evidence |
| REQ-001 | Implementation Intent (one helper reused by the response path, `floats_to_blob`, consistency, recovery); three definitions found in Step 3: `scripts/rag/utils.py:156-176`, `scripts/rag/llm_client.py:298-309`, `scripts/db/store_protocols.py:35-44` | `scripts/rag/ingestion/embedding.py` | 2 | AC-1 | `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Derived from confirmed evidence |
| REQ-002 | Background, Confirmed in part: `scripts/rag/llm_client.py:298-300` enforces only a non-empty list and accepts `bool` | `scripts/rag/ingestion/embedding.py` | 2 | AC-1 | `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; `scripts/db/store_protocols.py:35-44` checks bytes type and exact length only (checked in Step 3) | `scripts/db/store_protocols.py` | 2 | AC-1, AC-2 | `tests/db/test_db_store_impl.py` | Confirmed by repository evidence |
| REQ-005 | Background, Confirmed: `scripts/db/rag_consistency_queries.py:242-253` reads one row with `LIMIT 1`; all-row element rules cannot be expressed in SQL for float32 BLOBs (Step 3) | `scripts/db/models.py` | 3 | AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-006 | Background, Not verified in the issue; resolved this cycle: `scripts/db/recovery_verification.py:42-50` reports only the reused report's flags and counts, with no stored-vector element entry | `scripts/db/models.py` | 3 | AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; `scripts/db/store_protocols.py:35-44` checks bytes type and exact length only (checked in Step 3) | `scripts/db/rag_consistency_queries.py` | 3 | AC-1, AC-3 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-005 | Background, Confirmed: `scripts/db/rag_consistency_queries.py:242-253` reads one row with `LIMIT 1`; all-row element rules cannot be expressed in SQL for float32 BLOBs (Step 3) | `scripts/db/rag_consistency_queries.py` | 3 | AC-1, AC-3 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-007 | Constraints: diagnostics must not dump vector contents | `scripts/db/rag_consistency_queries.py` | 3 | AC-1, AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-005 | Background, Confirmed: `scripts/db/rag_consistency_queries.py:242-253` reads one row with `LIMIT 1`; all-row element rules cannot be expressed in SQL for float32 BLOBs (Step 3) | `scripts/db/rag_consistency.py` | 3 | AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-006 | Background, Not verified in the issue; resolved this cycle: `scripts/db/recovery_verification.py:42-50` reports only the reused report's flags and counts, with no stored-vector element entry | `scripts/db/rag_consistency.py` | 3 | AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-006 | Background, Not verified in the issue; resolved this cycle: `scripts/db/recovery_verification.py:42-50` reports only the reused report's flags and counts, with no stored-vector element entry | `scripts/db/recovery_verification.py` | 3 | AC-2 | `tests/db/test_db_recovery.py` | Confirmed by repository evidence |
| REQ-001 | Implementation Intent (one helper reused by the response path, `floats_to_blob`, consistency, recovery); three definitions found in Step 3: `scripts/rag/utils.py:156-176`, `scripts/rag/llm_client.py:298-309`, `scripts/db/store_protocols.py:35-44` | `tests/shared/test_vector_validation.py` | 1 | AC-1 | `tests/shared/test_vector_validation.py` | Derived from confirmed evidence |
| REQ-003 | Background, Confirmed in part: `isinstance(True, int or float)` at `scripts/rag/utils.py:165`; Refuted in part: finite and float32-range checks already exist at `scripts/rag/utils.py:168-176` | `tests/rag/test_rag_utils.py` | 2 | AC-1 | `tests/rag/test_rag_utils.py` | Confirmed by repository evidence |
| REQ-002 | Background, Confirmed in part: `scripts/rag/llm_client.py:298-300` enforces only a non-empty list and accepts `bool` | `tests/rag/test_llm_client_timeout.py` | 2 | AC-1 | `tests/rag/test_llm_client_timeout.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; `scripts/db/store_protocols.py:35-44` checks bytes type and exact length only (checked in Step 3) | `tests/db/test_db_store_impl.py` | 3 | AC-2 | `tests/db/test_db_store_impl.py` | Confirmed by repository evidence |
| REQ-005 | Background, Confirmed: `scripts/db/rag_consistency_queries.py:242-253` reads one row with `LIMIT 1`; all-row element rules cannot be expressed in SQL for float32 BLOBs (Step 3) | `tests/db/test_rag_consistency.py` | 3 | AC-1, AC-3 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-006 | Background, Not verified in the issue; resolved this cycle: `scripts/db/recovery_verification.py:42-50` reports only the reused report's flags and counts, with no stored-vector element entry | `tests/db/test_rag_consistency.py` | 3 | AC-1, AC-3 | `tests/db/test_rag_consistency.py` | Confirmed by repository evidence |
| REQ-007 | Constraints: diagnostics must not dump vector contents | `tests/db/test_rag_consistency.py` | 3 | AC-1, AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-006 | Background, Not verified in the issue; resolved this cycle: `scripts/db/recovery_verification.py:42-50` reports only the reused report's flags and counts, with no stored-vector element entry | `tests/db/test_db_recovery.py` | 3 | AC-2, AC-3 | `tests/db/test_db_recovery.py` | Confirmed by repository evidence |
| REQ-009 | Documentation Impact; pins located in Step 3 | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 4 | AC-5 | N/A | Explicit in issue |
| REQ-001 | Implementation Intent (one helper reused by the response path, `floats_to_blob`, consistency, recovery); three definitions found in Step 3: `scripts/rag/utils.py:156-176`, `scripts/rag/llm_client.py:298-309`, `scripts/db/store_protocols.py:35-44` | `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-009 | Documentation Impact; pins located in Step 3 | `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | 4 | AC-5 | N/A | Explicit in issue |
| REQ-005 | Background, Confirmed: `scripts/db/rag_consistency_queries.py:242-253` reads one row with `LIMIT 1`; all-row element rules cannot be expressed in SQL for float32 BLOBs (Step 3) | `docs/21_rag/rag_01_system_overview.md` | 4 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-009 | Documentation Impact; pins located in Step 3 | `docs/21_rag/rag_01_system_overview.md` | 4 | AC-5 | N/A | Explicit in issue |
| REQ-001 | Implementation Intent (one helper reused by the response path, `floats_to_blob`, consistency, recovery); three definitions found in Step 3: `scripts/rag/utils.py:156-176`, `scripts/rag/llm_client.py:298-309`, `scripts/db/store_protocols.py:35-44` | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-008 | Constraints: the expected dimension stays defined in one place; `scripts/db/store_protocols.py:22` | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | 4 | AC-5 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact; pins located in Step 3 | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | 4 | AC-5 | N/A | Explicit in issue |
| REQ-008 | Constraints: the expected dimension stays defined in one place; `scripts/db/store_protocols.py:22` | `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | 4 | AC-5 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact; pins located in Step 3 | `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | 4 | AC-5 | N/A | Explicit in issue |
| REQ-005 | Background, Confirmed: `scripts/db/rag_consistency_queries.py:242-253` reads one row with `LIMIT 1`; all-row element rules cannot be expressed in SQL for float32 BLOBs (Step 3) | `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | 4 | AC-3, AC-5 | N/A | Confirmed by repository evidence |
| REQ-007 | Constraints: diagnostics must not dump vector contents | `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | 4 | AC-3, AC-5 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact; pins located in Step 3 | `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | 4 | AC-3, AC-5 | N/A | Explicit in issue |
| REQ-001 | Implementation Intent (one helper reused by the response path, `floats_to_blob`, consistency, recovery); three definitions found in Step 3: `scripts/rag/utils.py:156-176`, `scripts/rag/llm_client.py:298-309`, `scripts/db/store_protocols.py:35-44` | `docs/21_rag/rag_05_05-constraints-reference.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-009 | Documentation Impact; pins located in Step 3 | `docs/21_rag/rag_05_05-constraints-reference.md` | 4 | AC-5 | N/A | Explicit in issue |
| REQ-001 | Implementation Intent (one helper reused by the response path, `floats_to_blob`, consistency, recovery); three definitions found in Step 3: `scripts/rag/utils.py:156-176`, `scripts/rag/llm_client.py:298-309`, `scripts/db/store_protocols.py:35-44` | `docs/40_shared/shared_01_overview.md` | 4 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-009 | Documentation Impact; pins located in Step 3 | `docs/40_shared/shared_01_overview.md` | 4 | AC-5 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact; pins located in Step 3 | `docs/00_index.md` | 4 | AC-5 | N/A | Explicit in issue |
| REQ-010 | Testing Expectations: whole-suite run and changed-path gates | `deploy/deploy.sh` | 5 | AC-6 | N/A | Explicit in issue |
| REQ-002 | Amendment 2026-12-09: The out-of-range embedding test drives the real get_embedding with two-element valid responses; the response-boundary exact-length rule rejects them, so the fixture must return configured-length vectors to keep the degrade-and-continue assertions meaningful; the verbatim message pins at :341 and :479 stay | tests/rag/test_rag_stages.py | Phase 2 | AC-1 | `tests/rag/test_rag_stages.py` | Confirmed by repository evidence |
| REQ-002 | Amendment 2026-12-09: The pipeline fixture answers every embed request with a one-element vector through the real get_embedding; the exact-length rule rejects it and would turn the search stage into a failure path the observability assertions do not expect | tests/rag/test_stage_observability.py | Phase 2 | AC-1 | `tests/rag/test_stage_observability.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261209-093804 -->
