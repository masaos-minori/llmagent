## Goal
- Remove the residual RAG contract-drift findings (stale comments, dead type, docstring-versus-behavior mismatches) confirmed by the re-inventory, and add deterministic CI checks that keep tool schemas, artifact writer/reader key sets, and documented configuration keys aligned with the runtime.

## Priority
Low

## Scope
- **In-Scope**: the 10 confirmed stale-text/type findings from the re-inventory; `DocumentItem.title` made nullable; invalid count parameters rejected with a named-key `ValueError` and tool-schema `minimum: 1`; canonical artifact-envelope key-set alignment (writer emits, reader accepts exactly); the error-sidecar `artifact_type` field and integer `chunk_index`; one new deterministic checker `tools/check_contract_drift.py` implementing the three comparisons, registered in `tools/TOOL_DESCRIPTIONS.md`, `rules/tool-gates.md`, `docs/00_governance/governance_04_documentation-checks.md`, and `routing.md`, and run in the existing CI `lint` job; contract-pin documentation updates.
- **Out-of-Scope**: adding a Markdown linter (no markdownlint configuration exists in this repository; resolved by owner decision to record the current state only — the repository's own document checks remain the document gate). The artifact-envelope writer/reader implementation itself is already owned by plan `20261207-021943_ragrem007_rag-ingest-exit-routing` and plan `20261206-195143_ragrem003_rag-consistency-structured-probes` REQ-001; this plan adds only the CI comparison checkers, the key-set alignment fixes, and the sidecar field fixes. No DB schema change (`documents.title` is already nullable).
- **Dependencies**: depends on all nine preceding RAG-remediation plans (ragrem001–ragrem009), whose functional behavior the stale-text fixes must match; the `host_is_public` docstring change is only correct after the IP-pinning behavior from the crawler-security-policy plan lands.
  - **Depends on**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md | phase all | final tool behavior defines the tool-schema comparison baseline
  - **Depends on**: plans/20261206-195143_ragrem002_rag-startup-posture-readiness.md | phase all | final startup/config behavior defines the documented-key baseline
  - **Depends on**: plans/20261206-200022_ragrem003_rag-consistency-structured-probes.md | phase all | owns the structured artifact-envelope contract this plan only compares
  - **Depends on**: plans/20261206-201136_ragrem004_rag-pipeline-outcomes.md | phase all | final pipeline outcome shapes fix the stale type claims
  - **Depends on**: plans/20261206-203143_ragrem005_rag-rerank-context-trust.md | phase all | final rerank/count-param behavior; count rejection must match the repository raise pattern it left
  - **Depends on**: plans/20261206-205030_ragrem006_rag-artifact-generations.md | phase all | owns the writer side of the artifact envelope; this plan aligns readers and adds the comparison
  - **Depends on**: plans/20261207-021943_ragrem007_rag-ingest-exit-routing.md | phase all | owns the error-sidecar write path whose key set and `chunk_index` type this plan fixes
  - **Depends on**: plans/20261207-023442_ragrem008_rag-crawler-security-policy.md | phase all | IP pinning must land before the `host_is_public` docstring describes pinned-connection behavior
  - **Depends on**: plans/20261207-065349_ragrem009_rag-embedding-validation.md | phase all | final embedding-validation behavior fixes the response-shape claims compared by the new checker

## Background
The issue records residual contract drift after the functional RAG remediation: contracts are duplicated across TOML, Python schemas, readers, writers, and documents with no automatic comparison. The re-inventory against HEAD `e1f441e4220edb2f322db9dc63819d84c816e23e` confirmed 10 findings. The issue's Markdown-linter claim was refuted as stated (no `.markdownlint*` configuration, none in `.pre-commit-config.yaml` or CI), and the owner resolved it by deciding not to introduce a linter, recording the current state only.

**Re-verification at HEAD `70d4833ce` (plan-to-implementation-procedure Step 3a, 2026-12-09).**
`tools/check_evidence_freshness.py check` reported no recorded Evidence revision for this Plan, so
every cited claim was re-checked against current source (110 commits after `e1f441e4220edb2f322db9dc63819d84c816e23e`).
Confirmed unchanged: `HitDict` is dead with the HTTP-mode comment block and the trailing "Note:" block
(`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:174-196`); `DocumentItem.title` is `str` against the
nullable `documents.title` column (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:198-206`, `scripts/db/schema_sql.py:24`);
`TwoStageFetchResult.hits` is `list[Any]` with the two-mode comment (`scripts/rag/models_data.py:101-106`);
`_hit_to_dict`/`_hits_to_dicts` still carry the dict branch (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:53-66`); `vec_search` returns
`[]` for `k < 1` (`scripts/db/store_impl.py:52-56`) with the empty-list pins at
`tests/db/test_db_store_impl.py:415-431`; `list_documents` validates no `limit` and passes `title` through
unvalidated (`scripts/mcp_servers/rag_pipeline/document_manager.py:58-87`); `llm_prompts` still clamps with `max(0, max_paraphrases)` (`:148`) and
slices `scored[:top_k]` (`:278`); the crawl reader performs no unknown-key rejection while the chunk reader rejects
keys outside required keys plus `ENVELOPE_KEYS` (`scripts/rag/ingestion/pipeline_utils.py:199-206`, `:259-273`); the
error sidecar writes `schema_version`/`created_by` only, with `created_by = "rag_ingester"` and no
`artifact_type` (`scripts/rag/ingestion/file_routing.py:279-291`); `docs/21_rag/rag_04_dto-models-types.md:64` and
`:67` still carry the HTTP-mode heading and element-type claims.

Refuted as already implemented by plans that landed after this Plan was frozen (`4916c0180` ragrem001,
`04c7c95f6` ragrem006, `d714ed60f` ragrem007, `e90bf8968` ragrem008): `build_rag_cfg_adapter()` no longer exists in
any file (deleted by `4916c0180`; `scripts/shared/types.py:79-85` now records that the MCP server passes the frozen
`RagPipelineConfig` directly); `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py:97-103` already declares `minimum: 1` and `maximum: 200` on
`limit`, and out-of-range rejection is already pinned at `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py:570-574`;
`scripts/mcp_servers/dispatch.py:568-576` and `:593-603` already convert a handler `ValueError` into a structured
error result (`error_type="validation_error"`), pinned at `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py:619-636`;
the crawl writer already emits all four envelope keys (`scripts/rag/ingestion/crawl_persister.py:36-43`) and
`read_crawl_json()` already validates them (`scripts/rag/ingestion/pipeline_utils.py:207`), with the emission pinned in
`tests/rag/ingestion/test_crawl_persister_lang.py` (`TestCrawlEnvelope`, both crawl writers); the error sidecar already
writes `chunk_index` as an `int`, pinned at `tests/rag/ingestion/test_ingester.py:1663-1674`, which also refutes "no
test covers `write_error_metadata`". Consequence recorded in Requirements and Implementation steps: rows 9, 10, 15,
17, and 20 are scoped to residual regression pins only, and the `chunk_index` item is removed from REQ-006.

Two REQ-001 items have no row in the frozen table: `get_or_create()` is documented as returning a 2-tuple while its
signature returns `tuple[int | None, bool, bool]` (`scripts/rag/ingestion/document_persistence.py:48-51`), and
`parse_targets_file()` cites the nonexistent `config/rag_pipeline.toml` (`scripts/rag/ingestion/crawler_utils.py:51-60`;
the real file is `config/rag_pipeline_mcp_server.toml`), whose sibling `host_is_public()` docstring (`:221-231`) is the
third REQ-001 item. Both files were added as frozen rows 32 and 33 by `tools/amend_plan.py` with the owner's approval
(see Blocker Log). `host_is_public()` has no consumer in `scripts/` after `e90bf8968` moved the fetch path to
`resolve_and_classify` plus `pinned_url` (`scripts/rag/ingestion/http_fetcher.py:132`, `scripts/rag/ingestion/robots.py:90`);
only `tests/rag/ingestion/test_crawler_redirects.py` imports it, so its docstring fix must describe the function as it
is now used (pre-request classification only), not as the fetch path's resolver.

Registering the new checker in `rules/tool-gates.md` requires a `ROUTING_GATES` entry: `tools/_validation_gate_drift.py`
fails `tools/run_validation_gates.py drift` with "rules/tool-gates.md checker has no mapping entry" for any table row
without one, so `tools/_validation_gate_defs.py` was added as frozen row 34 (`--class fallout`, see Blocker Log).

Newly recorded drift, not covered by any Requirement and therefore excluded from this Plan's procedures:
`fmt_list_documents()` returns the plain text `Error: limit must be an integer between 1 and 200` as a successful
handler result (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:253-261`), so an out-of-range `limit` reaches the caller with
`is_error=false` instead of the structured error result REQ-005 describes; the follow-up belongs to a new issue, not
to a row of this Plan.

## Problem
Ten confirmed drift findings contradict the runtime: the dead `HitDict` TypedDict with a stale HTTP-mode comment block; the `TwoStageFetchResult.hits` comment still describing two execution modes although HTTP mode is gone (`rag_query_service_url` is a removed key rejected at config load); the `docs/21_rag` DTO doc's heading and type claims; `get_or_create()` documented as a 2-tuple but returning a 3-tuple; `parse_targets_file()` citing a nonexistent `config/rag_pipeline.toml`; `host_is_public()` documenting unpinned resolution that the crawler-security-policy plan changes; `build_rag_cfg_adapter()` claiming to populate all Protocol fields while it populates 16 of 25; `DocumentItem.title: str` against the nullable `documents.title` column; inconsistent count-parameter handling (silent clamp or empty result versus `ValueError`); and the artifact key-set asymmetry (chunk reader exempts the envelope keys, crawl reader rejects them, crawl writer emits none, error sidecar lacks `artifact_type` and writes `chunk_index` as `str`). Without comparison checks these drift again.

Correction recorded by the Step 3a re-verification (see Background): four of these findings were already resolved by
plans that landed after this Plan was frozen — `build_rag_cfg_adapter`, the tool-schema `minimum: 1`, the boundary
`ValueError` mapping, and the sidecar `chunk_index` type — and the artifact asymmetry is not the one listed here: the
crawl reader accepts and validates the envelope, the crawl writer emits it, and the remaining mismatches are the crawl
reader's missing unknown-key rejection and the sidecar's missing `artifact_type`. The canonical envelope key set in
code is four keys, `ENVELOPE_KEYS = {schema_version, artifact_type, created_by, generation_id}`
(`scripts/rag/ingestion/pipeline_utils.py:34-36`), not the three this Plan's first draft assumed.

## Reason for Change
The functional fixes of the preceding nine plans define the final behavior; without deterministic CI comparison the stale text and duplicated contract definitions drift again immediately.

## Implementation Intent
Fix stale text only where it contradicts final behavior; make `DocumentItem.title` nullable; make every count-parameter boundary reject invalid values with a named-key `ValueError`; define one canonical artifact-envelope key set that every writer emits and every reader accepts; then add one deterministic checker built on the existing contract tooling (`tools/_contract_manifests.py`) that compares tool registry versus `TOOL_LIST`, documented configuration keys versus DTO fields, and artifact writer key sets versus reader key sets, reporting the mismatched key and both source files, and register it in the existing gate tables and CI `lint` job.

## Requirements
- `REQ-001`: Fix the confirmed stale comments and docstrings so they match signatures and behavior: the `HitDict` HTTP-mode comment block and its trailing note, the `TwoStageFetchResult.hits` execution-mode comment, `get_or_create()`'s return-tuple docstring (row 32), `parse_targets_file()`'s nonexistent `config/rag_pipeline.toml` citation and `host_is_public()`'s resolver docstring (row 33), and the service-layer HTTP-mode comment. Corrected by re-verification: the `build_rag_cfg_adapter()` coverage claim is dropped — the function was deleted by `4916c0180` and no longer exists in the repository.
- `REQ-002`: Delete the dead `HitDict` TypedDict; the consumer scan found no consumer and `vulture` reports it unused.
- `REQ-003`: Narrow `TwoStageFetchResult.hits` to `list[RagHit]` and narrow the service `_hits_to_dicts()` input to `Sequence[RagHit]`, removing the dict branch that existed only for HTTP mode.
- `REQ-004`: Make `DocumentItem.title` `str | None` to match the nullable `documents.title` column; `document_manager._to_document_item()` passes the DB value through unvalidated, so the type must accept `None`.
- `REQ-005`: Reject invalid count parameters with a `ValueError` naming the key instead of treating them as empty or unlimited: `SQLiteVectorStore.vec_search(k)` raises for `k < 1` (matching `scripts/rag/repository.py`), `DocumentManager.list_documents(limit)` raises for `limit < 1`, `llm_prompts` raises for negative `max_paraphrases` and `top_k` (zero stays valid only where documented). Corrected by re-verification: the `rag_list_documents` schema already states `minimum: 1` and `maximum: 200` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py:97-103`, pinned at `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py:570-574`), and the MCP boundary already maps a handler `ValueError` to a structured error result through `scripts/mcp_servers/dispatch.py` (`:568-576`, `:593-603`, pinned at `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py:619-636`), so rows 9, 10, and 15 carry regression pins for behavior that already exists rather than new behavior.
- `REQ-006`: Align artifact writers and readers on the canonical envelope key set already declared as `ENVELOPE_KEYS` — `schema_version`, `artifact_type`, `created_by`, `generation_id` (`scripts/rag/ingestion/pipeline_utils.py:34-36`) — so that every writer emits it and every reader validates exactly the canonical envelope plus its own domain key set; the residual alignment at HEAD is the crawl reader's missing unknown-key rejection (`scripts/rag/ingestion/pipeline_utils.py:199-206` against the chunk reader's `:259-273`), the error sidecar's missing `artifact_type` (`scripts/rag/ingestion/file_routing.py:279-291`), and the key-set docstrings. Corrected by re-verification: the crawl writer already emits all four keys (`scripts/rag/ingestion/crawl_persister.py:36-43`) and `read_crawl_json()` already validates them (`scripts/rag/ingestion/pipeline_utils.py:207`), and the sidecar already writes `chunk_index` as an `int` (pinned at `tests/rag/ingestion/test_ingester.py:1663-1674`), so the `chunk_index` item is dropped and the crawl-writer rows become verification/pin rows.
- `REQ-007`: Add `tools/check_contract_drift.py`, a deterministic static checker with three sub-checks — tool-catalog `owned_tools` versus each domain's tool registry, documented configuration keys versus DTO fields, and artifact writer key sets versus reader key sets — each reporting the mismatched key and the two source files; built on the domain mapping in `tools/_contract_manifests.py`, no runtime imports, exit 1 on drift.
- `REQ-008`: Register the checker in `tools/TOOL_DESCRIPTIONS.md`, `rules/tool-gates.md`, `docs/00_governance/governance_04_documentation-checks.md`, and `routing.md`, run it as a step in the existing CI `lint` job, and unit-test it with a passing fixture and a drifting fixture per sub-check.
- `REQ-009`: Update the contract-pin documentation for every changed contract (the DTO doc and the error-handling reference), and record the Markdown-linter current state as an explicit non-goal per the owner decision.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed at 20261207: every row
`Verified`, paths audited by `finalize_plan.py`; post-freeze overlap check reported 15 findings,
all judged compatible by Step 8b — see Step 8b judgment below. See `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).
Amended 2026-12-09 (scope): added scripts/rag/ingestion/document_persistence.py — Docstring states Returns (None, True) while the signature declares a 3-tuple return (REQ-001 stale text)
Amended 2026-12-09 (scope): added scripts/rag/ingestion/crawler_utils.py — parse_targets_file() cites config/rag_pipeline.toml, which does not exist; host_is_public() is described as the fetch path resolver although no scripts/ consumer uses it after the pinned-fetch path landed
Amended 2026-12-09 (fallout): added tools/_validation_gate_defs.py — Registering the checker in rules/tool-gates.md requires a mapping entry: run_validation_gates.py drift fails with 'rules/tool-gates.md checker has no mapping entry' for any table row without one

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Delete `HitDict`; make `DocumentItem.title` nullable; fix `build_rag_cfg_adapter` coverage claim | Dead type (vulture, no consumers); `documents.title` nullable; adapter populates 16 of 25 Protocol fields | REQ-001, REQ-002, REQ-004 | `rag_pipeline_models.py:197-211` block, `:221-229` title, `:163` docstring; `scripts/db/schema_sql.py:24`; `scripts/shared/types.py:74` | `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | | Verified |
| `scripts/rag/models_data.py` | Narrow `TwoStageFetchResult.hits` annotation to `list[RagHit]` | Stale comment claims two execution modes; HTTP mode gone, actual value is `ctx.reranked` | REQ-003 | `models_data.py:102`; `scripts/rag/stage_lifecycle.py:132`; `scripts/shared/types.py:157` | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Narrow `last_fetch_result` and `_hits_to_dicts` to `RagHit`; remove the dict branch; fix HTTP-mode comment | Dict branch existed only for HTTP mode; comment contradicts final single-mode behavior | REQ-001, REQ-003 | `rag_pipeline_service.py:47`, `:60-64`; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py:193-203` constructs dict hits | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Flip hit fixtures from plain dicts to `RankedHit`; pin count-param rejection at the service boundary | Fixture pins the removed dict branch; REQ-005 behavior must be pinned | REQ-003, REQ-005 | `:22`, `:202`, `:268`, `:296`, `:342`, `:376`, `:413` | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | | Verified |
| `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | Add guard tests: `HitDict` must not exist; `DocumentItem.title` accepts `None` | Existing model-removal guard pattern is the regression point for REQ-002/REQ-004 | REQ-002, REQ-004 | `test_mcp_rag_pipeline.py:9-25` guard pattern | `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | | Verified |
| `scripts/rag/llm_prompts.py` | Raise named-key `ValueError` for negative `max_paraphrases` and `top_k`; align docstrings | `max(0, ...)` silently clamps; negative `top_k` slices from the end (treated as unlimited) | REQ-005 | `llm_prompts.py:149`, `:217-260`; `tests/rag/test_rag_stages.py:783-788` pins zero-only semantics (unchanged) | `tests/rag/test_rag_stages.py` | | Verified |
| `scripts/db/store_impl.py` | `vec_search` raises named-key `ValueError` for `k < 1` | Silent empty result contradicts `scripts/rag/repository.py:144` which raises | REQ-005 | `store_impl.py:52-55`; `scripts/rag/repository.py:144` | `tests/db/test_db_store_impl.py` | | Verified |
| `scripts/mcp_servers/rag_pipeline/document_manager.py` | Raise named-key `ValueError` for `limit < 1`; align the nullable-title pass-through | `list_documents` accepts any int; `_to_document_item` passes DB null through unvalidated | REQ-004, REQ-005 | `document_manager.py:59-73`, `:79-83` | `tests/mcp_servers/rag_pipeline/test_document_manager.py` | | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` | Add `minimum: 1` to the `rag_list_documents` `limit` schema | Schema must state the acceptance rule the runtime enforces | REQ-005 | `rag_pipeline_tools.py:86` schema block | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` | | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Map `ValueError` from dispatch to a structured error response | Unhandled `ValueError` becomes a generic 500 at the MCP boundary | REQ-005 | `rag_pipeline_server.py:165-172` handler, `:291-294` validation path | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | | Verified |
| `tests/db/test_db_store_impl.py` | Flip `k = 0` and `k = -1` pins from empty-list to `ValueError` | Existing pins encode the behavior REQ-005 removes | REQ-005 | `test_db_store_impl.py:380-394` | `tests/db/test_db_store_impl.py` | | Verified |
| `tests/mcp_servers/rag_pipeline/test_document_manager.py` | Add pins: `limit < 1` raises named-key `ValueError`; null title accepted | New behavior needs regression coverage | REQ-004, REQ-005 | `test_document_manager.py:58`, `:224-232` existing fixture pattern | `tests/mcp_servers/rag_pipeline/test_document_manager.py` | | Verified |
| `tests/rag/test_rag_stages.py` | Add negative `max_paraphrases` `ValueError` pin; keep the zero-only pin | REQ-005 changes only the negative path | REQ-005 | `test_rag_stages.py:775-788` | `tests/rag/test_rag_stages.py` | | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` | New test file pinning the `minimum: 1` schema on `limit` | Schema change needs a pinned guard | REQ-005 | file does not exist yet; created by this plan | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` | | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Add pin: invalid `limit` yields the structured error response, not a 500 | Boundary error mapping is the acceptance point | REQ-005 | `test_rag_pipeline_server_endpoints.py` existing endpoint pattern | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | | Verified |
| `scripts/rag/ingestion/pipeline_utils.py` | Define the canonical envelope key set; crawl reader accepts it; chunk reader validates exactly canonical + domain set; fix key-set docstrings | Writer-versus-reader asymmetry; docstring claims must match code | REQ-006, REQ-001 | `pipeline_utils.py:180` exemption, `:103-115` crawl exact set, `:233-237` `ChunkJsonRaw` | `tests/rag/ingestion/test_pipeline_utils_strict.py` | | Verified |
| `scripts/rag/ingestion/crawl_persister.py` | Crawl writer emits the canonical envelope keys | Writer emits none while the chunk writer (`chunk_splitter.py:596-598`) emits all three | REQ-006 | `crawl_persister.py:73-80`, `:131` | `tests/rag/ingestion/test_crawl_persister_lang.py` | | Verified |
| `scripts/rag/ingestion/file_routing.py` | Error sidecar gains `artifact_type`; `chunk_index` written as int | Sidecar lacks `artifact_type`; writes `chunk_index` as `str` | REQ-006 | `file_routing.py:108-149` | `tests/rag/ingestion/test_file_routing.py` | | Verified |
| `tests/rag/ingestion/test_pipeline_utils_strict.py` | Flip the crawl-reader strict-rejection pin to canonical-envelope acceptance; add chunk exact-set pins | Existing pins encode the asymmetry REQ-006 removes | REQ-006 | `test_pipeline_utils_strict.py:59-90` | `tests/rag/ingestion/test_pipeline_utils_strict.py` | | Verified |
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Add writer envelope-emission pin | New writer behavior needs a pinned guard | REQ-006 | `test_crawl_persister_lang.py` existing payload pattern | `tests/rag/ingestion/test_crawl_persister_lang.py` | | Verified |
| `tests/rag/ingestion/test_file_routing.py` | New test file pinning sidecar `artifact_type` and integer `chunk_index` | No existing test covers `write_error_metadata` | REQ-006 | `grep` finds no test consumer of `write_error_metadata`; created by this plan | `tests/rag/ingestion/test_file_routing.py` | | Verified |
| `tools/_contract_manifests.py` | Extend the domain mapping: config file or documented keys versus DTO fields, writer versus reader pairs, tool catalog versus per-domain tool registries | The checker needs a deterministic mapping source; reuse, do not duplicate | REQ-007 | `tools/_contract_manifests.py` existing manifest structure; `config/tool_catalog.toml` `owned_tools` currently consistent with `TOOL_LIST` | `tests/tools/test_check_contract_drift.py` | | Verified |
| `tools/check_contract_drift.py` | New checker implementing the three comparisons; reports the mismatched key and both source files; deterministic, exit 1 on drift | Issue Required Changes: no automatic comparison exists | REQ-007, REQ-008 | `tools/check_docs_consistency.py:551-599` tool-name drift is WARNING-only and not in CI; `:609` crawler-claim check exists | `tests/tools/test_check_contract_drift.py` | | Verified |
| `tests/tools/test_check_contract_drift.py` | New unit tests: passing and drifting fixture per sub-check | Testing Expectations per the issue | REQ-008 | `tests/tools/` naming convention `test_check_*.py` (for example `tests/tools/test_detect_stale_references.py`) | `tests/tools/test_check_contract_drift.py` | | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Add the row for `check_contract_drift.py` | Issue Required Changes: register new checkers | REQ-008 | `tools/TOOL_DESCRIPTIONS.md` tool table | `tools/run_validation_gates.py` per `rules/tool-gates.md` | | Verified |
| `rules/tool-gates.md` | Add the tool-gate row for the new checker | Issue Required Changes; `check_auto_check_inventory.py` cross-checks the tool tables | REQ-008 | `rules/tool-gates.md` tool table; `check_auto_check_inventory.py` parses `docs/00_governance/governance_04_documentation-checks.md`, `routing.md`, `rules/tool-gates.md` | `tests/tools/test_check_auto_check_inventory.py` | | Verified |
| `docs/00_governance/governance_04_documentation-checks.md` | Add the checker row to the tool table; record the Markdown-linter non-goal decision | Parsed by `check_auto_check_inventory.py`; the refuted-linter claim becomes a recorded decision | REQ-008, REQ-009 | `check_auto_check_inventory.py` parses this file's tool table (GV-014, warning-level, runs in CI) | `tests/tools/test_check_auto_check_inventory.py` | | Verified |
| `routing.md` | Add the new checker to the tool table | Read by `check_auto_check_inventory.py` | REQ-008 | `check_auto_check_inventory.py` parses `routing.md` tool tables | `tests/tools/test_check_auto_check_inventory.py` | | Verified |
| `.github/workflows/ci.yml` | Run the checker as a step in the existing `lint` job | Constraint: new checks must run in the existing CI jobs | REQ-008 | `ci.yml:9-12` `lint` job steps | `tests/tools/test_check_contract_drift.py` | | Verified |
| `docs/21_rag/rag_04_dto-models-types.md` | Fix the `TwoStageFetchResult` heading (HTTP-mode wording) and the `hits` element-type claim; add the canonical envelope note; `DocumentItem.title` type | Contract-pin doc contradicts the fixed source | REQ-001, REQ-004, REQ-006, REQ-009 | `rag_04_dto-models-types.md:64`, `:67`, `:81` | `tools/check_docs_consistency.py` doc checks | | Verified |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Update the unknown-key exemption rule and the sidecar key/type claims | Documented behavior changes with the canonical key set and integer `chunk_index` | REQ-006, REQ-009 | `rag_05_04-error-handling-reference.md:77` | `tools/check_docs_consistency.py` doc checks | | Verified |
| `scripts/rag/ingestion/document_persistence.py` | Fix get_or_create() docstring to state the 3-tuple the signature returns | Docstring states Returns (None, True) while the signature declares a 3-tuple return (REQ-001 stale text) | REQ-001 / AC-001 | scripts/rag/ingestion/document_persistence.py:48-50 docstring versus the 3-tuple return type declared at :47 | `tests/rag/ingestion/test_ingestion_freshness.py` | Verified |
| `scripts/rag/ingestion/crawler_utils.py` | Fix parse_targets_file() nonexistent config-path citation and host_is_public() consumer-implication docstring | parse_targets_file() cites config/rag_pipeline.toml, which does not exist; host_is_public() is described as the fetch path resolver although no scripts/ consumer uses it after the pinned-fetch path landed | REQ-001 / AC-001 | scripts/rag/ingestion/crawler_utils.py:51-55 citation versus config/rag_pipeline_mcp_server.toml; :221-231 docstring; scripts/rag/ingestion/http_fetcher.py:132 and scripts/rag/ingestion/robots.py:90 use resolve_and_classify | `tests/rag/ingestion/test_crawler_targets_file.py`, `tests/rag/ingestion/test_crawler_redirects.py` | Verified |
| `tools/_validation_gate_defs.py` | Add the ROUTING_GATES mapping entry for the new check_contract_drift.py checker | Registering the checker in rules/tool-gates.md requires a mapping entry: run_validation_gates.py drift fails with 'rules/tool-gates.md checker has no mapping entry' for any table row without one | REQ-008 / AC-008 | tools/_validation_gate_drift.py:189 message; tools/_validation_gate_defs.py:84 ROUTING_GATES tuple | `tests/tools/test_run_validation_gates.py` | Verified |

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
| `scripts/shared/types.py` | `RagConfig` Protocol at `:74` and the `RagHit` union alias at `:157` (RawHit, MergedHit, RankedHit) define the narrow type targets | REQ-003, REQ-001 |
| `scripts/rag/repository.py` | `:144` raise pattern is the error-handling consistency model for REQ-005 | REQ-005 |
| `scripts/rag/llm_client.py` | `:217` shows the `reranked` value flows as `RagHit`; confirms no dict-mode consumer | REQ-003 |
| `scripts/rag/stage_lifecycle.py` | `:132` is the single producer of `TwoStageFetchResult.hits`; confirms `ctx.reranked` is `list[RagHit]` | REQ-003 |
| `scripts/rag/ingestion/chunk_splitter.py` | `:596-598` is the compliant writer; the canonical key set must match it | REQ-006 |
| `scripts/rag/diagnostics.py` | `:59` consumer of `fetch.hits` (length only) — recorded as not affected by the narrowing | REQ-003 |
| `scripts/db/schema_sql.py` | `:24` nullable `documents.title` column is the evidence for REQ-004 | REQ-004 |
| `scripts/db/store_protocols.py` | `get_embedding_dims()` single definition point; confirms the checker must not redefine dimension constants | REQ-007, cycle 9 handoff |
| `scripts/mcp_servers/tool_validators.py` | Existing named-key validation pattern (`_validate_int_non_negative`, `:113-145`) that REQ-005 follows | REQ-005 |
| `scripts/shared/config_validator.py` | `:116` rejects the removed `rag_query_service_url` key — the basis of the HTTP-mode findings | REQ-001 |
| `config/tool_catalog.toml` | `owned_tools` versus per-domain `TOOL_LIST` comparison input | REQ-007 |
| `config/rag_pipeline_mcp_server.toml` | DTO-mapped key input; currently consistent with `RagPipelineConfig` except the `dedup`/`control` sections, which must be excluded by the mapping table | REQ-007 |
| `config/ingester.toml` | Key set versus `RagConfigImpl`; `rag_src_dir` is consumed directly, not through the DTO, and must be an explicit mapping exception | REQ-007 |
| `config/chunk_splitter.toml` | Key set versus `ChunkSettings`; `rag_src_dir` exception applies here too | REQ-007 |
| `tests/rag/test_stage_lifecycle.py` | `:186` pins `last_fetch_result.hits`; must stay green under the narrowing | REQ-003 |
| `tests/rag/ingestion/test_chunk_splitter.py` | `:608`, `:970`, `:1022` pin the compliant chunk key set; must stay green | REQ-006 |
| `docs/00_index.md` | task-scope mapping that names the docs updated by REQ-009 | REQ-009 |

## Acceptance Criteria
- AC-001 (REQ-001): every fixed comment and docstring states the signature and behavior verified at HEAD; no remaining HTTP-mode, tuple-arity, or config-path text in the target files (rows 1, 2, 3, 32, 33). The coverage-claim item is dropped: `build_rag_cfg_adapter()` no longer exists.
- AC-002 (REQ-002): `HitDict` does not exist in `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`; the guard test fails if it is reintroduced; `vulture` no longer reports it.
- AC-003 (REQ-003): `TwoStageFetchResult.hits` is `list[RagHit]` and `_hits_to_dicts()` accepts `Sequence[RagHit]`; mypy passes on all recorded consumers; `tests/rag/test_stage_lifecycle.py` stays green.
- AC-004 (REQ-004): type checking accepts DB-backed null titles without hidden null mismatches (issue Acceptance Criteria); `DocumentItem.title` is `str | None`.
- AC-005 (REQ-005): every count-parameter boundary raises a named-key `ValueError` for invalid values; the tool schema states `minimum: 1` (already stated at HEAD — the pin must fail if the bound is removed); the MCP boundary returns a structured error response (already implemented through `scripts/mcp_servers/dispatch.py` — the pin must fail if that mapping is removed); the flipped pins in `tests/db/test_db_store_impl.py` pass.
- AC-006 (REQ-006): for each artifact domain the writer-emitted key set equals the reader-accepted key set under `ENVELOPE_KEYS` (`schema_version`, `artifact_type`, `created_by`, `generation_id`); every writer emits `artifact_type`; the crawl reader rejects keys outside the canonical envelope plus its domain key set; the sidecar writes `artifact_type` and keeps `chunk_index` an integer (already true at HEAD, pinned by `tests/rag/ingestion/test_ingester.py:1663-1674`).
- AC-007 (REQ-007, issue Acceptance Criteria): CI fails on tool-schema, artifact-schema, or configuration drift with the mismatched key named and both source files reported; `tools/run_validation_gates.py drift` stays green.
- AC-008 (REQ-008): the checker is registered in all four tables, runs in the existing CI `lint` job, and its unit tests cover a passing and a drifting fixture per sub-check.
- AC-009 (REQ-009): contract-pin docs match the modified source; `tools/check_docs_structure.py` and `tools/check_docs_quality.py` pass on the changed docs.

## Tests
- REQ-001/REQ-002/REQ-004: guard tests in `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` (symbol-absence pattern already used for `RagSearchRequest`).
- REQ-003: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` fixture flips; `tests/rag/test_stage_lifecycle.py` unchanged, must stay green.
- REQ-005: `tests/db/test_db_store_impl.py` flip, `tests/mcp_servers/rag_pipeline/test_document_manager.py` and `tests/rag/test_rag_stages.py` additions, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` schema pin, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` boundary pin.
- REQ-006: `tests/rag/ingestion/test_pipeline_utils_strict.py` flip, `tests/rag/ingestion/test_crawl_persister_lang.py` addition, new `tests/rag/ingestion/test_file_routing.py`.
- REQ-007/REQ-008: `tests/tools/test_check_contract_drift.py` — passing fixture and drifting fixture per sub-check, deterministic (no network, no runtime import of checked modules).
- Whole-suite run; the pre-existing failure `tests/docs/test_command_docs_sync.py::test_command_docs_sync` is unrelated and recorded in the batch baseline (17651 passed / 4 skipped / 1 failed).
- Gate runs per `rules/tool-gates.md`, including `tools/check_auto_check_inventory.py` after the tool-table registrations.

## Documentation Impact
- Docs updated via `docs/00_index.md` task-scope mapping: the "RAG types / repository / LLM utils" task row names the DTO doc updated for REQ-001, REQ-004, REQ-006; the "Documentation Checks" task row names the governance doc updated for REQ-008/REQ-009. The error-handling reference is the contract-pin doc listed in the `docs/00_index.md` document structure and is updated for the changed sidecar key set (REQ-006).
- `tools/TOOL_DESCRIPTIONS.md` and `rules/tool-gates.md` are registration targets per the issue's Documentation Impact; `routing.md` gains the tool-table row consumed by `tools/check_auto_check_inventory.py`.
- Markdown-linter decision recorded (refuted claim resolved by owner): no linter is introduced; current state recorded in the governance doc.

## Assumptions
- The canonical envelope key set is `ENVELOPE_KEYS` as it exists at HEAD: `schema_version`, `artifact_type`, `created_by`, `generation_id` (`scripts/rag/ingestion/pipeline_utils.py:34-36`). The chunk writer emits all four (`scripts/rag/ingestion/chunk_splitter.py:631-633`) and the crawl writer now does too (`scripts/rag/ingestion/crawl_persister.py:36-43`); the crawl reader and the sidecar writer are the two sides aligned to it. The Plan's first draft assumed three keys; `generation_id` is included because `validate_envelope()` requires it (`scripts/rag/ingestion/pipeline_utils.py:73-102`).
- No artifact migration is required: the production `/opt/llm/rag-src/` tree contains only empty `chunk/` and `registered/` directories and the `documents`/`chunks` tables have 0 rows, so pre-envelope files on disk cannot break the aligned reader.
- Zero remains valid for `max_paraphrases` where documented (`tests/rag/test_rag_stages.py:795-800`); only negative values become invalid. Count tool arguments require `>= 1`.
- `check_auto_check_inventory.py` is warning-level (GV-014); registration rows land in the same phase as the checker to keep it green from the first CI run.
- The `dedup` and `control` sections of `config/rag_pipeline_mcp_server.toml` (`:113`, `:123`) are not DTO-mapped keys; the mapping table must exclude them so the checker starts green. `rag_src_dir` is a direct-consumption exception in `config/ingester.toml:3`, `config/chunk_splitter.toml:3`, and `config/crawler.toml:3`.
- `HitDict` has no consumers (vulture-detected plus the consumer scan); deletion needs no caller migration. The ADR citation `docs/10_adr/adr_01_index.md:223` is historical authority and is not modified.
- The artifact-envelope writer/reader core is owned by the prior plans' REQ-001 rows; this plan adds only the alignment fixes listed above, consistent with the Step 8b post-freeze overlap judgment.
- Recorded by re-verification: the behavior named by rows 9, 10, 15, 17, and 20 already exists at HEAD (ragrem001 `4916c0180`, ragrem006 `04c7c95f6`, ragrem007 `d714ed60f`, ragrem008 `e90bf8968`), so those rows carry no new behavior; their procedures pin the existing contract so a later change cannot silently remove it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any test fixture or development directory contains a pre-envelope crawl JSON that the aligned crawl reader would now reject | No sample files exist in the production tree; fixture payloads in tests are constructed in code, and the code fixtures are covered by the flipped pins | Verify during the test phase: run `tests/rag/ingestion/` after the reader flip; any fixture lacking envelope keys is updated within the REQ-006 target rows | False |
| UNK-02 | Whether `host_is_public()` should remain in `scripts/rag/ingestion/crawler_utils.py` at all: after the pinned-fetch path landed no `scripts/` consumer imports it, only `tests/rag/ingestion/test_crawler_redirects.py` | No repository evidence states an intended external consumer; `grep` over `scripts/` finds none | Row 33 fixes the docstring only. Open a follow-up issue for the keep-or-remove decision, decided by the crawler network-policy owner | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Modify | response models + tests only; no runtime consumers of `HitDict` | 4 | High (94% single author) | not applicable (rsynced) |
| `scripts/rag/models_data.py` | Modify | `stage_lifecycle`, `diagnostics`, service, tests | 1 | High (83% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Modify | REPLAgent hit serialization path | 0 | High (90% single author) | not applicable (rsynced) |
| `scripts/db/store_impl.py` | Modify | repository-layer callers | 3 | High (91% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | crawl/chunk artifact pipeline consumers | 3 | High (91% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/file_routing.py` | Modify | error-sidecar readers and monitoring | 2 | High (100% single author) | not applicable (rsynced) |
| `tools/check_contract_drift.py` | Create | CI `lint` job, tool-gates, governance tables | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Modify | service hit serialization regression pins | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | Modify | model-removal guard set | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/llm_prompts.py` | Modify | MQE paraphrase cap and rerank selection callers | 1 | High (88% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/document_manager.py` | Modify | rag_list_documents tool path | 2 | High (90% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` | Modify | tool schema consumers (CI registry comparison) | 1 | High (86% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | MCP dispatch error-response shape | 8 | High (96% single author) | not applicable (rsynced) |
| `tests/db/test_db_store_impl.py` | Modify | store-layer regression pins | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_document_manager.py` | Modify | document manager regression pins | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_stages.py` | Modify | MQE parse pins | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` | Create | new schema pin file | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Modify | endpoint error-mapping pins | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/crawl_persister.py` | Modify | crawl artifact consumers (ingester readers) | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_pipeline_utils_strict.py` | Modify | reader strict pins | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawl_persister_lang.py` | Modify | crawl writer payload pins | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_file_routing.py` | Create | new sidecar pin file | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/_contract_manifests.py` | Modify | checker mapping table consumers (new checker only) | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_contract_drift.py` | Create | new checker unit tests | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | tool-gate table consumers (run_validation_gates, check_auto_check_inventory) | 122 | High (100% single author) | not applicable (not rsynced) |
| `rules/tool-gates.md` | Modify | gate selection consumers (run_validation_gates, CI lint mirror) | 16 | High (100% single author) | not applicable (not rsynced) |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | check_auto_check_inventory tool table | 11 | High (100% single author) | not applicable (rsynced) |
| `routing.md` | Modify | check_auto_check_inventory tool table | 14 | High (97% single author) | not applicable (not rsynced) |
| `.github/workflows/ci.yml` | Modify | CI lint job | 6 | High (100% single author) | not applicable (not rsynced) |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify | contract-pin doc readers; check_docs consistency gates | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Modify | error handling doc readers; check_docs consistency gates | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/document_persistence.py` | Modify | Not assessed (amendment 2026-12-09) | N/A | N/A | Not assessed (amendment 2026-12-09) |
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Not assessed (amendment 2026-12-09) | N/A | N/A | Not assessed (amendment 2026-12-09) |
| `tools/_validation_gate_defs.py` | Modify | Not assessed (amendment 2026-12-09) | N/A | N/A | Not assessed (amendment 2026-12-09) |

## Design
- **Canonical envelope**: the key set already declared as `ENVELOPE_KEYS` (`schema_version`, `artifact_type`, `created_by`, `generation_id`) in `scripts/rag/ingestion/pipeline_utils.py:34-36`, consumed by both readers and referenced by the checker; every writer emits it. Corrected by re-verification: both artifact writers already emit all four keys and `read_crawl_json()` already calls `validate_envelope()`, so the residual behavior changes are the crawl reader's unknown-key rejection and the sidecar's `artifact_type`.
- **Count-parameter rule**: one rule per boundary type — tool arguments require `>= 1` (schema `minimum: 1` plus named-key `ValueError` following the `tool_validators` pattern), store/runtime params raise like `scripts/rag/repository.py:144`, and the documented zero semantic is preserved only for `max_paraphrases`; negative values are invalid everywhere.
- **Checker architecture**: `tools/check_contract_drift.py` is static-only (TOML parsing, AST literal-key extraction, and the domain mapping table in `tools/_contract_manifests.py`); it never imports checked runtime modules, so it is deterministic and safe to run in the CI `lint` job. Each sub-check reports the mismatched key and both source files, as the issue requires. The existing WARNING-only tool-name drift check in `tools/check_docs_consistency.py` is left unchanged to avoid duplicating it.
- **Consumer-scan candidates (Step 3, recorded per plan)**:
  - `HitDict` — deleted; candidates: none in `scripts/`, none in `tests/` (dead symbol, vulture); ADR citation `docs/10_adr/adr_01_index.md:223` recorded as not affected (historical authority, reference only).
  - `DocumentItem` — target rows: `document_manager.py`, `test_document_manager.py`, `test_mcp_rag_pipeline.py`; other import-candidate files (`test_rag_pipeline_models.py`, `test_rag_pipeline_lifespan.py`) record only module-level imports of `RagPipelineConfig` and are not affected by the title type.
  - `TwoStageFetchResult` — target rows: `models_data.py`, `rag_pipeline_service.py`, `test_rag_pipeline_mcp_service.py`; reference rows: `diagnostics.py` (length-only), `pipeline.py` and `stage_lifecycle.py` (produce the narrowed value already), `test_stage_lifecycle.py` (stays green); ADR citations recorded as reference.
  - Count params — no persisted schema change; behavior flip recorded in `Risks`; the predictable-fallout check confirms the module-size gate is not exceeded (`check_module_size` baseline) and the tool inventory updates via the registration rows.
- **Path B classification**: more than three files, one new tool, CI wiring, runtime-facing tool-schema change, consumer scans ran — Path B confirmed.
- **Overlap judgment (Step 8b, post-freeze)**: the 15 overlap findings involving this plan are all judged compatible. On `pipeline_utils.py`, `crawl_persister.py`, `file_routing.py`, and their test pins (plans 006, 007): those plans own the functional writer/reader behavior, this plan adds only the canonical key-set alignment and the comparison checker, consistent with the Scope Out-of-Scope note. On `rag_pipeline_models.py`, `rag_pipeline_service.py`, `rag_pipeline_tools.py`, `rag_pipeline_server.py` (plans 001, 002, 004): those plans define the final tool and dispatch behavior this plan only textually re-verifies and pins. On `llm_prompts.py` (plan 005): plan 005 defines the rerank trust behavior, this plan adds only the negative-value rejection consistent with plan 005's raise pattern. On `models_data.py` and `test_db_store_impl.py` (plans 004, 009): annotation narrowing and pin flips do not touch their logic. On `docs/21_rag/rag_04_dto-models-types.md` and `docs/21_rag/rag_05_04-error-handling-reference.md` (plans 004, 005, 006): this plan edits only the sections that contradict the plans' final behavior, after those plans land. Recorded in Assumptions.

## Implementation steps

1. **Phase 1: Stale text and type narrowing (rows 1-5, 32, 33)**
   - [ ] Delete `HitDict` and the HTTP-mode comment block; make `DocumentItem.title` `str | None` (REQ-001, REQ-002, REQ-004; `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`). Corrected by re-verification: the `build_rag_cfg_adapter` coverage-claim fix is dropped from this step — the function no longer exists.
   - [ ] Narrow `TwoStageFetchResult.hits` to `list[RagHit]` (REQ-003; `scripts/rag/models_data.py`)
   - [ ] Narrow `last_fetch_result` and `_hits_to_dicts`, remove the dict branch, fix the service comment (REQ-001, REQ-003; `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`)
   - [ ] Flip hit fixtures to `RankedHit`; add service-boundary pins (REQ-003, REQ-005; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`)
   - [ ] Add symbol-absence and nullable-title guard tests (REQ-002, REQ-004; `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py`)
   - [ ] Fix get_or_create() docstring to state the 3-tuple the signature returns (REQ-001; `scripts/rag/ingestion/document_persistence.py`) — amendment 2026-12-09
   - [ ] Fix parse_targets_file() nonexistent config-path citation and host_is_public() consumer-implication docstring (REQ-001; `scripts/rag/ingestion/crawler_utils.py`) — amendment 2026-12-09

2. **Phase 2: Count-parameter rejection (rows 6-15)**
   - [ ] Negative `max_paraphrases`/`top_k` raise named-key `ValueError`; align docstrings (REQ-005; `scripts/rag/llm_prompts.py`)
   - [ ] `vec_search` `k < 1` raises named-key `ValueError` (REQ-005; `scripts/db/store_impl.py`)
   - [ ] `list_documents` `limit < 1` raises; nullable-title pass-through aligned (REQ-004, REQ-005; `scripts/mcp_servers/rag_pipeline/document_manager.py`)
   - [ ] Verify the `limit` tool schema states `minimum: 1` and add the pin that fails if the bound is removed; no schema edit is required (REQ-005; `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`). Corrected by re-verification: `minimum: 1` and `maximum: 200` already exist at `:97-103`.
   - [ ] Verify the dispatch boundary maps `ValueError` to the structured error response and add the pin that fails if the mapping is removed; no `rag_pipeline_server.py` edit is required (REQ-005; `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`). Corrected by re-verification: `scripts/mcp_servers/dispatch.py:568-576`, `:593-603` already perform the mapping.
   - [ ] Flip `k = 0`/`k = -1` pins (REQ-005; `tests/db/test_db_store_impl.py`)
   - [ ] Add `limit < 1` and null-title pins (REQ-004, REQ-005; `tests/mcp_servers/rag_pipeline/test_document_manager.py`)
   - [ ] Add negative `max_paraphrases` pin (REQ-005; `tests/rag/test_rag_stages.py`)
   - [ ] New schema pin test (REQ-005; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py`)
   - [ ] Add the pin that the existing `dispatch.py` mapping produces the structured error result for an invalid `limit` (REQ-005; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`). Corrected by re-verification: an equivalent handler-`ValueError` pin already exists at `:619-636`; the new pin covers the `limit` argument path.

3. **Phase 3: Canonical envelope alignment (rows 16-21)**
   - [ ] Add the crawl reader's unknown-key rejection for keys outside `ENVELOPE_KEYS` plus the crawl domain key set; fix the key-set docstrings (REQ-006, REQ-001; `scripts/rag/ingestion/pipeline_utils.py`). Corrected by re-verification: `ENVELOPE_KEYS` and `validate_envelope()` already exist (`:34-36`, `:73-102`) and `read_crawl_json()` already calls it (`:207`), so the canonical-set declaration and crawl-reader acceptance items are already satisfied.
   - [ ] Verify the crawl writer emits all four `ENVELOPE_KEYS` and add the pin that fails if a key is dropped; no `crawl_persister.py` edit is required (REQ-006; `scripts/rag/ingestion/crawl_persister.py`). Corrected by re-verification: `:36-43` already emits them.
   - [ ] Sidecar gains `artifact_type` and the `created_by` value aligned with `CREATED_BY_BY_TYPE` (REQ-006; `scripts/rag/ingestion/file_routing.py`). Corrected by re-verification: `chunk_index` is already written as an `int` (pinned at `tests/rag/ingestion/test_ingester.py:1663-1674`), so only `artifact_type` remains.
   - [ ] Add crawl-reader unknown-key rejection pins; add chunk exact-set pins (REQ-006; `tests/rag/ingestion/test_pipeline_utils_strict.py`). Corrected by re-verification: no strict-rejection pin needs flipping — the crawl reader rejects nothing today, so the pins are new.
   - [ ] Verify the writer emission pins and add any missing one (REQ-006; `tests/rag/ingestion/test_crawl_persister_lang.py`). Corrected by re-verification: `TestCrawlEnvelope` already pins both crawl writers.
   - [ ] New sidecar test file pinning `artifact_type` and the integer `chunk_index` (REQ-006; `tests/rag/ingestion/test_file_routing.py`). Corrected by re-verification: `write_error_metadata` is already covered indirectly by `tests/rag/ingestion/test_ingester.py` and `tests/rag/ingestion/test_ingestion_summary.py`; the new file pins the sidecar key set directly.

4. **Phase 4: Comparison checker (rows 22-24)**
   - [ ] Extend the domain mapping table (config-file-or-documented-keys versus DTO, writer versus reader, tool catalog versus tool registry) (REQ-007; `tools/_contract_manifests.py`)
   - [ ] Implement the three deterministic sub-checks reporting the mismatched key and both source files (REQ-007; `tools/check_contract_drift.py`)
   - [ ] Unit tests with passing and drifting fixtures per sub-check (REQ-008; `tests/tools/test_check_contract_drift.py`)

5. **Phase 5: Registration and CI wiring (rows 25-29, 34)**
   - [ ] Add the `tools/` row (REQ-008; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Add the tool-gate row (REQ-008; `rules/tool-gates.md`)
   - [ ] Add the governance tool-table row and record the Markdown-linter non-goal decision (REQ-008, REQ-009; `docs/00_governance/governance_04_documentation-checks.md`)
   - [ ] Add the routing tool-table row (REQ-008; `routing.md`)
   - [ ] Add the checker step to the existing `lint` job (REQ-008; `.github/workflows/ci.yml`)
   - [ ] Add the ROUTING_GATES mapping entry for the new check_contract_drift.py checker (REQ-008; `tools/_validation_gate_defs.py`) — amendment 2026-12-09

6. **Phase 6: Contract-pin documentation (rows 30-31)**
   - [ ] Fix heading, type claim, envelope note, title type (REQ-001, REQ-004, REQ-006, REQ-009; `docs/21_rag/rag_04_dto-models-types.md`)
   - [ ] Update the unknown-key exemption rule and sidecar claims (REQ-006, REQ-009; `docs/21_rag/rag_05_04-error-handling-reference.md`)

7. **Phase 7: Deployment and verification**
   - [ ] Run `git add -N` for new files then `uv run python tools/run_validation_gates.py` (REQ-007, REQ-008; `rules/tool-gates.md` rows including the new checker gate)
   - [ ] Run `uv run pytest` for the flipped and new test files, then the whole suite; confirm `tools/check_auto_check_inventory.py` and `tools/check_docs_structure.py`/`check_docs_quality.py` pass (REQ-008, REQ-009)
   - [ ] Deployment check: `tools/` and changed `scripts/` files are synced by `deploy.sh`; restart the `rag-pipeline-mcp` and ingestion services so the runtime count-parameter and sidecar behavior takes effect (REQ-005, REQ-006); confirm the checker runs green against the current repository state (REQ-007)

### Release units
N/A: no release unit — every phase passes validation alone when landed in table row order (test flips are grouped with the behavior change they pin, and the checker sub-checks run only after the alignment phase that makes the live comparison green).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | unit guard | `uv run pytest tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | `HitDict` absent, title nullable pins pass |
| `scripts/rag/models_data.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | unit + type flow | `uv run mypy scripts/rag/models_data.py scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`; `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py tests/rag/test_stage_lifecycle.py` | narrowing passes, existing pins green |
| `scripts/db/store_impl.py`, `scripts/mcp_servers/rag_pipeline/document_manager.py`, `scripts/rag/llm_prompts.py`, tool schema, server boundary | unit pins | `uv run pytest tests/db/test_db_store_impl.py tests/mcp_servers/rag_pipeline/test_document_manager.py tests/rag/test_rag_stages.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | named-key `ValueError` and structured error pins pass |
| `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/file_routing.py` | unit pins | `uv run pytest tests/rag/ingestion/test_pipeline_utils_strict.py tests/rag/ingestion/test_crawl_persister_lang.py tests/rag/ingestion/test_file_routing.py` | canonical key set aligned on both sides |
| `tools/check_contract_drift.py` | unit fixtures + live run | `uv run pytest tests/tools/test_check_contract_drift.py`; `uv run python tools/check_contract_drift.py` | fixtures pass; live run green at post-freeze |
| `tools/TOOL_DESCRIPTIONS.md`, `rules/tool-gates.md`, `routing.md`, governance doc | gate run | `uv run python tools/check_auto_check_inventory.py` + `uv run python tools/run_validation_gates.py` | new checker registered in all tables, drift gate green |
| `.github/workflows/ci.yml` | CI mirror check | `rules/toolchain.md` CI consistency step | checker step present in the existing `lint` job |
| `docs/21_rag/rag_04_dto-models-types.md`, `docs/21_rag/rag_05_04-error-handling-reference.md` | doc gates | `uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_structure.py` | pass |
| whole suite | regression | `uv run pytest` | batch baseline reproduced: 17651 passed / 4 skipped / 1 pre-existing unrelated failure |
| `scripts/rag/ingestion/document_persistence.py`, `scripts/rag/ingestion/crawler_utils.py` | docstring-only change, existing pins must stay green | `uv run pytest tests/rag/ingestion/test_ingestion_freshness.py tests/rag/ingestion/test_crawler_targets_file.py tests/rag/ingestion/test_crawler_redirects.py`; `uv run python tools/detect_stale_references.py` | no behavioral change, existing pins green, no remaining reference to `config/rag_pipeline.toml` |
| `tools/_validation_gate_defs.py` | gate run + unit test | `uv run python tools/run_validation_gates.py drift`; `uv run pytest tests/tools/test_run_validation_gates.py` | drift check reports no unmapped `rules/tool-gates.md` checker |

## Risks
- **Risk**: the crawl-reader alignment rejects pre-existing crawl files that lack the envelope keys → **Mitigation**: production artifact tree is empty and tables have 0 rows (Assumptions); no migration; the flipped fixture pins cover the code path. Confirm no fixture file on disk lacks the envelope (UNK-01).
- **Risk**: the count-parameter behavior flip changes runtime behavior for callers that relied on silent clamping → **Mitigation**: consumer scan found only test pins (`test_db_store_impl.py:380-394`) and the documented-zero case is preserved; service callers pass config-validated values, which the config layer already rejects for negative values.
- **Risk**: the new checker must start green, so the domain mapping table must encode every current legitimate exception (`rag_src_dir` consumed directly, `dedup`/`control` sections, `max(0, ...)`-documented zero) → **Mitigation**: the mapping exceptions are explicit table entries validated by the checker's own passing fixture; run the live check before Freeze per Step 8b.
- **Risk**: the constant and docstring edits push a `scripts/` module past the 32768 B module-size gate → **Mitigation**: measured headroom at HEAD is ample (`pipeline_utils.py` 8831 B, headroom 23937 B, largest target `rag_pipeline_models.py` 12171 B); `tools/check_module_size.py` is still run in the validation phase.
- **Risk**: overlap with plans 003, 006, 009 on shared files (`pipeline_utils.py`, `models_data.py`, `docs/21_rag/rag_04_dto-models-types.md`) → **Mitigation**: Step 8b post-freeze check judged compatible; those plans are dependency gates, so procedure generation for the shared rows waits for their `Pending` rows.
- **Risk**: the `host_is_public` docstring change describes behavior that only exists after the crawler-security-policy plan lands → **Mitigation**: Phase 1 executes after that plan's implementation; the docstring states the post-pinning behavior and the pinned test in that plan's scope verifies it. Confirmed satisfied: plan `20261207-023442_ragrem008_rag-crawler-security-policy.md` is implemented and archived (`e90bf8968`, `3a70ef3a4`, `a76f0b7f6`, `70d4833ce`), and `scripts/rag/ingestion/http_fetcher.py:132` plus `scripts/rag/ingestion/robots.py:90` now resolve through `resolve_and_classify` with `pinned_url`.
- **Risk**: `tools/TOOL_DESCRIPTIONS.md` is targeted by three Frozen Plans at once (this plan, `plans/20261208-110540_memc006_memory-docs-gate-regen.md`, `plans/20261209-194613_test001_conftest-manifest-coverage.md`), reported by `tools/check_plan_target_overlaps.py` → **Mitigation**: this plan appends exactly one table row for `check_contract_drift.py` in Phase 5, after the two other plans' rows if they land first; the row content does not depend on theirs, and `tools/check_auto_check_inventory.py` plus `tools/run_validation_gates.py drift` detect any table inconsistency.
- **Risk**: several frozen-row `Repository Evidence` line citations are stale relative to HEAD (row 1 `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:197-211` versus `HitDict` at `:174-196`; row 11 `tests/db/test_db_store_impl.py:380-394` versus the pins at `:415-431`; row 17 `scripts/rag/ingestion/chunk_splitter.py:596-598` versus the writer at `:631-633`) → **Mitigation**: frozen rows are not rewritten (Plan Freeze); each generated procedure re-verifies the symbol by name against current source, and the drift is recorded in Background. `tools/check_plan_citations.py` reports these as `MISSING FILE` findings only because the frozen rows cite bare filenames.
- **Risk**: the re-verification found one contract drift no Requirement covers — `fmt_list_documents()` returns the plain text `Error: limit must be an integer between 1 and 200` as a successful handler result (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:253-261`), so an out-of-range `limit` reaches the caller with `is_error=false` → **Mitigation**: out of scope for this Plan (no frozen row owns `fmt_list_documents`); recorded in Blocker Log for a follow-up issue.
- **Risk**: `rules/tool-gates.md` (row 26) is 20471 B against the `tools/check_skill_size.py` default limit of 20480 B — 9 B of headroom at HEAD — so adding the gate row trips the `Skill size check` CI step → **Mitigation**: the row lands with an in-file trim of comparable size, or with `uv run python tools/check_skill_size.py --update-baseline` plus a dated note in `tools/check_skill_size_baseline.txt`; the procedure records both paths and the pre-edit headroom measurement.
- **Risk**: row 30 pins `DocumentItem.title`, but `docs/21_rag/rag_04_dto-models-types.md` has no section for `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` and `DocumentItem` appears in no document in `docs/`; the server that owns the DTO is documented in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, which is not a frozen row → **Mitigation**: the row adds a two-bullet `## rag_pipeline_models.py` section in the frozen target file and records the documentation-ownership question (RAG-area DTO doc versus MCP-area server doc) for a follow-up issue; no non-target file is edited.
- **Risk**: row 31's sidecar sentence (`docs/21_rag/rag_05_04-error-handling-reference.md:87`) sits inside the artifact-validation table range (`:70`-`:88`), splitting it into two tables, and no document checker reports it → **Mitigation**: the row rewrites the sentence and moves it below the last table row, then confirms the range is contiguous with `sed -n '70,90p'`.
- **Risk**: a third stale claim in row 33's file was not in REQ-001's list — `redirect_allowed()`'s docstring (`scripts/rag/ingestion/crawler_utils.py:127-128`) says a refused hop "falls through to the non-public-address check in ``host_is_public``", but the fetch path calls `resolve_and_classify` after `redirect_allowed` (`scripts/rag/ingestion/http_fetcher.py:253-257`) → **Mitigation**: the row corrects that sentence together with the two REQ-001 items, because it names the same removed role; the function bodies stay unchanged.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: stale text and type narrowing (rows 1-5, 32, 33) | Completed | — | 20261210-011050 | rows 32-33 added by the 2026-12-09 amendments |
| 2 | Phase 2: count-parameter rejection (rows 6-15) | Completed | — | 20261210-011817 | rows 9, 10, 15 carry pins only: the behavior already exists at HEAD |
| 3 | Phase 3: canonical envelope alignment (rows 16-21) | Completed | — | 20261210-012600 | rows 17, 20 carry pins only; the `chunk_index` item is dropped |
| 4 | Phase 4: comparison checker (rows 22-24) | Completed | — | 20261210-014123 |  |
| 5 | Phase 5: registration and CI wiring (rows 25-29, 34) | Completed | — | 20261210-015418 | row 34 added by the 2026-12-09 fallout amendment |
| 6 | Phase 6: contract-pin documentation (rows 30-31) | Completed | — | 20261210-015809 |  |
| 7 | Phase 7: deployment and verification (hand-off) | Pending | — | — | unmapped by this cycle: the 2026-12-10 memo3 batch ran the validation gates, the whole suite, and the new checker green, except the pre-existing bandit medium finding in `scripts/db/episodic_retention.py` that predates every phase here; `deploy.sh` and the `rag-pipeline-mcp` plus ingestion restarts are the owner's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | REQ-001 names `get_or_create()` (`scripts/rag/ingestion/document_persistence.py`) and `parse_targets_file()`/`host_is_public()` (`scripts/rag/ingestion/crawler_utils.py`), but the frozen table had no row for either file; both mismatches still exist at HEAD | True | 2026-12-09 |
| 5 | Registering `tools/check_contract_drift.py` in `rules/tool-gates.md` requires a `ROUTING_GATES` entry in `tools/_validation_gate_defs.py`; `tools/run_validation_gates.py drift` fails with "rules/tool-gates.md checker has no mapping entry" without one, and that file had no frozen row | True | 2026-12-09 |
| 2 | Re-verification refuted five frozen rows' premises (rows 9, 10, 15, 17, 20): the behavior they describe already exists at HEAD. Deleting frozen rows is out of policy, so the owner approved scoping their procedures to residual regression pins | True | 2026-12-09 |
| — | `fmt_list_documents()` returns its out-of-range `limit` message as a successful handler result (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:253-261`), so the response carries `is_error=false`; no frozen row owns this file and no Requirement covers it | False | — |
| 5 | `tools/append_plan_work_items.py` refused with `FINDING: 20261209-220912_28_routing.md.md: no phase cites this row`, but Phase 5 does cite `routing.md`: the tool's `PATH_RE` (`tools/append_plan_work_items.py:55`) requires a backticked path to contain `/`, so a root-level target-file row (`routing.md`, `AGENTS.md`) can never be credited. The coverage rule itself holds — re-checked with the tool's own functions and a slash-optional pattern: 34 documents, 34 target rows, 34 rendered rows, no findings — so the rows were written directly per `skills/plan-to-implementation-procedure/workflow-edge.md` "Step 4: manual verification". Follow-up action: fix the pattern in the tool with a root-level-path test | False | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261209-220912_01_scripts_mcp_servers_rag_pipeline_rag_pipeline_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-220912_02_scripts_rag_models_data.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-220912_03_scripts_mcp_servers_rag_pipeline_rag_pipeline_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-220912_04_tests_mcp_servers_rag_pipeline_test_rag_pipeline_mcp_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-220912_05_tests_mcp_servers_rag_pipeline_test_mcp_rag_pipeline.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-220912_06_scripts_rag_llm_prompts.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-220912_07_scripts_db_store_impl.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-220912_08_scripts_mcp_servers_rag_pipeline_document_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-220912_09_scripts_mcp_servers_rag_pipeline_rag_pipeline_tools.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-220912_10_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-220912_11_tests_db_test_db_store_impl.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-220912_12_tests_mcp_servers_rag_pipeline_test_document_manager.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-220912_13_tests_rag_test_rag_stages.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-220912_14_tests_mcp_servers_rag_pipeline_test_rag_pipeline_tools.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-220912_15_tests_mcp_servers_rag_pipeline_test_rag_pipeline_server_endpoints.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-220912_16_scripts_rag_ingestion_pipeline_utils.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-220912_17_scripts_rag_ingestion_crawl_persister.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-220912_18_scripts_rag_ingestion_file_routing.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-220912_19_tests_rag_ingestion_test_pipeline_utils_strict.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-220912_20_tests_rag_ingestion_test_crawl_persister_lang.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-220912_21_tests_rag_ingestion_test_file_routing.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-220912_22_tools__contract_manifests.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-220912_23_tools_check_contract_drift.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-220912_24_tests_tools_test_check_contract_drift.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-220912_25_tools_TOOL_DESCRIPTIONS.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-220912_26_rules_tool-gates.md.md | 5,7 | Procedure | Completed | — | — |
| implementations/20261209-220912_27_docs_00_governance_governance_04_documentation-checks.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-220912_28_routing.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-220912_29_.github_workflows_ci.yml.md | 5 | Procedure | Completed | — | — |
| implementations/20261209-220912_30_docs_21_rag_rag_04_dto-models-types.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261209-220912_31_docs_21_rag_rag_05_04-error-handling-reference.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261209-220912_32_scripts_rag_ingestion_document_persistence.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-220912_33_scripts_rag_ingestion_crawler_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-220912_34_tools__validation_gate_defs.py.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261207-085855
- **Evidence revision**: 70d4833ce9e48e9286f60a5aa8645b610a8331d8
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `scripts/rag/models_data.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `scripts/rag/llm_prompts.py`, `scripts/db/store_impl.py`, `scripts/mcp_servers/rag_pipeline/document_manager.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/crawl_persister.py`, `scripts/rag/ingestion/file_routing.py`, `tools/_contract_manifests.py`, `tools/check_contract_drift.py`, `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`, `tests/mcp_servers/rag_pipeline/test_document_manager.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`, `tests/db/test_db_store_impl.py`, `tests/rag/test_rag_stages.py`, `tests/rag/ingestion/test_pipeline_utils_strict.py`, `tests/rag/ingestion/test_crawl_persister_lang.py`, `tests/rag/ingestion/test_file_routing.py`, `tests/tools/test_check_contract_drift.py`, `tools/TOOL_DESCRIPTIONS.md`, `rules/tool-gates.md`, `docs/00_governance/governance_04_documentation-checks.md`, `routing.md`, `.github/workflows/ci.yml`, `docs/21_rag/rag_04_dto-models-types.md`, `docs/21_rag/rag_05_04-error-handling-reference.md`, `scripts/rag/ingestion/document_persistence.py`, `scripts/rag/ingestion/crawler_utils.py`, `tools/_validation_gate_defs.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, re-inventory resolved this cycle at e1f441e4220edb2f322db9dc63819d84c816e23e: stale text list produced by the re-inventory | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 1 | AC-001 | `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-002 | Not verified in the issue; resolved this cycle by repository evidence at e1f441e4220edb2f322db9dc63819d84c816e23e: HitDict lines 197-211 are vulture-detected with no consumer | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 1 | AC-002 | `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-004 | Background: issue states title typed str and whether DB rows return null titles was not verified; resolved this cycle: documents.title is nullable | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 1 | AC-004 | `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-003 | Not verified in the issue; resolved this cycle by repository evidence at e1f441e4220edb2f322db9dc63819d84c816e23e: hits comment claims two modes, HTTP mode gone, actual value ctx.reranked at stage_lifecycle.py line 132 | `scripts/rag/models_data.py` | 1 | AC-003 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes, re-inventory resolved this cycle at e1f441e4220edb2f322db9dc63819d84c816e23e: stale text list produced by the re-inventory | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 1 | AC-001 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Confirmed by repository evidence |
| REQ-003 | Not verified in the issue; resolved this cycle by repository evidence at e1f441e4220edb2f322db9dc63819d84c816e23e: hits comment claims two modes, HTTP mode gone, actual value ctx.reranked at stage_lifecycle.py line 132 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 1 | AC-003 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Confirmed by repository evidence |
| REQ-003 | Not verified in the issue; resolved this cycle by repository evidence at e1f441e4220edb2f322db9dc63819d84c816e23e: hits comment claims two modes, HTTP mode gone, actual value ctx.reranked at stage_lifecycle.py line 132 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 1 | AC-003 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 1 | AC-005 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Explicit in issue |
| REQ-002 | Not verified in the issue; resolved this cycle by repository evidence at e1f441e4220edb2f322db9dc63819d84c816e23e: HitDict lines 197-211 are vulture-detected with no consumer | `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | 1 | AC-002 | `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-004 | Background: issue states title typed str and whether DB rows return null titles was not verified; resolved this cycle: documents.title is nullable | `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | 1 | AC-004 | `tests/mcp_servers/rag_pipeline/test_mcp_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `scripts/rag/llm_prompts.py` | 2 | AC-005 | `tests/rag/test_rag_stages.py` | Explicit in issue |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `scripts/db/store_impl.py` | 2 | AC-005 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-004 | Background: issue states title typed str and whether DB rows return null titles was not verified; resolved this cycle: documents.title is nullable | `scripts/mcp_servers/rag_pipeline/document_manager.py` | 2 | AC-004 | `tests/mcp_servers/rag_pipeline/test_document_manager.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `scripts/mcp_servers/rag_pipeline/document_manager.py` | 2 | AC-005 | `tests/mcp_servers/rag_pipeline/test_document_manager.py` | Explicit in issue |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` | 2 | AC-005 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` | Explicit in issue |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | 2 | AC-005 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `tests/db/test_db_store_impl.py` | 2 | AC-005 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-004 | Background: issue states title typed str and whether DB rows return null titles was not verified; resolved this cycle: documents.title is nullable | `tests/mcp_servers/rag_pipeline/test_document_manager.py` | 2 | AC-004 | `tests/mcp_servers/rag_pipeline/test_document_manager.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `tests/mcp_servers/rag_pipeline/test_document_manager.py` | 2 | AC-005 | `tests/mcp_servers/rag_pipeline/test_document_manager.py` | Explicit in issue |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `tests/rag/test_rag_stages.py` | 2 | AC-005 | `tests/rag/test_rag_stages.py` | Explicit in issue |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` | 2 | AC-005 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py` | Explicit in issue |
| REQ-005 | Required Changes; inconsistency confirmed at repository evidence: store_impl.py line 55 returns empty while repository.py line 144 raises, llm_prompts.py line 149 clamps | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | 2 | AC-005 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | Explicit in issue |
| REQ-006 | Required Changes; asymmetry confirmed at repository evidence: chunk reader exempts the envelope keys, crawl reader rejects them, crawl writer emits none, sidecar lacks artifact_type and writes chunk_index as str | `scripts/rag/ingestion/pipeline_utils.py` | 3 | AC-006 | `tests/rag/ingestion/test_pipeline_utils_strict.py` | Explicit in issue |
| REQ-001 | Required Changes, re-inventory resolved this cycle at e1f441e4220edb2f322db9dc63819d84c816e23e: stale text list produced by the re-inventory | `scripts/rag/ingestion/pipeline_utils.py` | 3 | AC-001 | `tests/rag/ingestion/test_pipeline_utils_strict.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes; asymmetry confirmed at repository evidence: chunk reader exempts the envelope keys, crawl reader rejects them, crawl writer emits none, sidecar lacks artifact_type and writes chunk_index as str | `scripts/rag/ingestion/crawl_persister.py` | 3 | AC-006 | `tests/rag/ingestion/test_crawl_persister_lang.py` | Explicit in issue |
| REQ-006 | Required Changes; asymmetry confirmed at repository evidence: chunk reader exempts the envelope keys, crawl reader rejects them, crawl writer emits none, sidecar lacks artifact_type and writes chunk_index as str | `scripts/rag/ingestion/file_routing.py` | 3 | AC-006 | `tests/rag/ingestion/test_file_routing.py` | Explicit in issue |
| REQ-006 | Required Changes; asymmetry confirmed at repository evidence: chunk reader exempts the envelope keys, crawl reader rejects them, crawl writer emits none, sidecar lacks artifact_type and writes chunk_index as str | `tests/rag/ingestion/test_pipeline_utils_strict.py` | 3 | AC-006 | `tests/rag/ingestion/test_pipeline_utils_strict.py` | Explicit in issue |
| REQ-006 | Required Changes; asymmetry confirmed at repository evidence: chunk reader exempts the envelope keys, crawl reader rejects them, crawl writer emits none, sidecar lacks artifact_type and writes chunk_index as str | `tests/rag/ingestion/test_crawl_persister_lang.py` | 3 | AC-006 | `tests/rag/ingestion/test_crawl_persister_lang.py` | Explicit in issue |
| REQ-006 | Required Changes; asymmetry confirmed at repository evidence: chunk reader exempts the envelope keys, crawl reader rejects them, crawl writer emits none, sidecar lacks artifact_type and writes chunk_index as str | `tests/rag/ingestion/test_file_routing.py` | 3 | AC-006 | `tests/rag/ingestion/test_file_routing.py` | Explicit in issue |
| REQ-007 | Required Changes and Constraints: deterministic checks in the existing CI jobs, reporting the mismatched key and source files; existing tooling reused, tool-name drift is WARNING-only and not in CI | `tools/_contract_manifests.py` | 4 | AC-007 | `tests/tools/test_check_contract_drift.py` | Explicit in issue |
| REQ-007 | Required Changes and Constraints: deterministic checks in the existing CI jobs, reporting the mismatched key and source files; existing tooling reused, tool-name drift is WARNING-only and not in CI | `tools/check_contract_drift.py` | 4 | AC-007 | `tests/tools/test_check_contract_drift.py` | Explicit in issue |
| REQ-008 | Required Changes: register new checkers in tools/TOOL_DESCRIPTIONS.md and rules/tool-gates.md; Testing Expectations: unit tests per new checker with passing and drifting fixtures | `tools/check_contract_drift.py` | 4 | AC-008 | `tests/tools/test_check_contract_drift.py` | Explicit in issue |
| REQ-008 | Required Changes: register new checkers in tools/TOOL_DESCRIPTIONS.md and rules/tool-gates.md; Testing Expectations: unit tests per new checker with passing and drifting fixtures | `tests/tools/test_check_contract_drift.py` | 4 | AC-008 | `tests/tools/test_check_contract_drift.py` | Explicit in issue |
| REQ-008 | Required Changes: register new checkers in tools/TOOL_DESCRIPTIONS.md and rules/tool-gates.md; Testing Expectations: unit tests per new checker with passing and drifting fixtures | `tools/TOOL_DESCRIPTIONS.md` | 5 | AC-008 | N/A | Explicit in issue |
| REQ-008 | Required Changes: register new checkers in tools/TOOL_DESCRIPTIONS.md and rules/tool-gates.md; Testing Expectations: unit tests per new checker with passing and drifting fixtures | `rules/tool-gates.md` | 5, 7 | AC-008 | `tests/tools/test_check_auto_check_inventory.py` | Explicit in issue |
| REQ-008 | Required Changes: register new checkers in tools/TOOL_DESCRIPTIONS.md and rules/tool-gates.md; Testing Expectations: unit tests per new checker with passing and drifting fixtures | `docs/00_governance/governance_04_documentation-checks.md` | 5 | AC-008 | `tests/tools/test_check_auto_check_inventory.py` | Explicit in issue |
| REQ-009 | Documentation Impact and Out of Scope; Markdown-linter claim refuted as stated (no markdownlint configuration) and resolved by owner decision to record the current state only | `docs/00_governance/governance_04_documentation-checks.md` | 5 | AC-009 | `tests/tools/test_check_auto_check_inventory.py` | Explicit in issue |
| REQ-008 | Required Changes: register new checkers in tools/TOOL_DESCRIPTIONS.md and rules/tool-gates.md; Testing Expectations: unit tests per new checker with passing and drifting fixtures | `routing.md` | 5 | AC-008 | `tests/tools/test_check_auto_check_inventory.py` | Explicit in issue |
| REQ-008 | Required Changes: register new checkers in tools/TOOL_DESCRIPTIONS.md and rules/tool-gates.md; Testing Expectations: unit tests per new checker with passing and drifting fixtures | `.github/workflows/ci.yml` | 5 | AC-008 | `tests/tools/test_check_contract_drift.py` | Explicit in issue |
| REQ-001 | Required Changes, re-inventory resolved this cycle at e1f441e4220edb2f322db9dc63819d84c816e23e: stale text list produced by the re-inventory | `docs/21_rag/rag_04_dto-models-types.md` | 6 | AC-001 | N/A | Confirmed by repository evidence |
| REQ-004 | Background: issue states title typed str and whether DB rows return null titles was not verified; resolved this cycle: documents.title is nullable | `docs/21_rag/rag_04_dto-models-types.md` | 6 | AC-004 | N/A | Confirmed by repository evidence |
| REQ-006 | Required Changes; asymmetry confirmed at repository evidence: chunk reader exempts the envelope keys, crawl reader rejects them, crawl writer emits none, sidecar lacks artifact_type and writes chunk_index as str | `docs/21_rag/rag_04_dto-models-types.md` | 6 | AC-006 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact and Out of Scope; Markdown-linter claim refuted as stated (no markdownlint configuration) and resolved by owner decision to record the current state only | `docs/21_rag/rag_04_dto-models-types.md` | 6 | AC-009 | N/A | Explicit in issue |
| REQ-006 | Required Changes; asymmetry confirmed at repository evidence: chunk reader exempts the envelope keys, crawl reader rejects them, crawl writer emits none, sidecar lacks artifact_type and writes chunk_index as str | `docs/21_rag/rag_05_04-error-handling-reference.md` | 6 | AC-006 | N/A | Explicit in issue |
| REQ-009 | Documentation Impact and Out of Scope; Markdown-linter claim refuted as stated (no markdownlint configuration) and resolved by owner decision to record the current state only | `docs/21_rag/rag_05_04-error-handling-reference.md` | 6 | AC-009 | N/A | Explicit in issue |
| REQ-001 | Amendment 2026-12-09: Docstring states Returns (None, True) while the signature declares a 3-tuple return (REQ-001 stale text) | scripts/rag/ingestion/document_persistence.py | Phase 1 | AC-001 | tests/rag/ingestion/test_ingestion_freshness.py | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-09: parse_targets_file() cites config/rag_pipeline.toml, which does not exist; host_is_public() is described as the fetch path resolver although no scripts/ consumer uses it after the pinned-fetch path landed | scripts/rag/ingestion/crawler_utils.py | Phase 1 | AC-001 | tests/rag/ingestion/test_crawler_targets_file.py, tests/rag/ingestion/test_crawler_redirects.py | Confirmed by repository evidence |
| REQ-008 | Amendment 2026-12-09: Registering the checker in rules/tool-gates.md requires a mapping entry: run_validation_gates.py drift fails with 'rules/tool-gates.md checker has no mapping entry' for any table row without one | tools/_validation_gate_defs.py | Phase 5 | AC-008 | tests/tools/test_run_validation_gates.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261209-220912 -->
