## Goal
Make rerank score validation all-or-nothing so a partial or malformed response can never promote an unevaluated candidate, and apply the canonical untrusted-context boundary to Refiner output, recording sanitization detection by category and count.

## Priority
High

## Scope
- **In-Scope**: strict rerank response validation and removal of the implicit default score in the rerank parse path; the boundary-marker wrapping and marker neutralization of Refiner output; category-and-count detection recording without document text; per-rejection-class, refined-path, ordering, and Unicode/injection tests; documentation updates and the docs-index task mapping.
- **Out-of-Scope**: claiming complete prompt-injection prevention; the outcome and stage-status vocabulary (issue `20261125-093149_ragrem004_rag-pipeline-outcomes.md`, already planned); changing the raw-chunk formatting path; changing public tool names or input schemas.
- **Dependencies**: depends on the pipeline-outcome plan (rerank failures are recorded as stage results there, and rerank degradation is a `degraded` outcome); that plan is already `Frozen`.
  - **Depends on**: plans/20261206-201136_ragrem004_rag-pipeline-outcomes.md | phase all | rerank validation failures surface through the canonical stage result and the service-boundary error conversion that plan establishes; the shared rows (`scripts/rag/models_result.py`, `tests/rag/test_rag_pipeline.py`) are implemented by that plan first, so this plan waits for it. Re-verified this cycle: that plan is archived in `plans/done/` and its shared-row work is present in current source (`SearchDiagnostics` at `scripts/rag/models_result.py:80-92`, `derive_outcome` used at `scripts/rag/pipeline.py:257`), so `tools/compute_plan_dependency_order.py --plan plans/20261206-203143_ragrem005_rag-rerank-context-trust.md` reports this Plan `Ready` with `Gated: (none)`; the start condition is satisfied.

## Background
Verified against the evidence revision `e1f441e4220edb2f322db9dc63819d84c816e23e`:

- Confirmed: `_apply_rerank_scores` gives a missing candidate `_DEFAULT_RERANK_SCORE` (`scripts/rag/llm_prompts.py:236`) and replaces a non-numeric score with the same default (`:237-245`); it checks nothing about duplicates, unknown ids, range, booleans, NaN, or Infinity (`:234-260`). The only parse-failure fallback is a missing or malformed JSON object (`:226-233`).
- Confirmed (re-verified this cycle): the audit-trail field that stores raw pattern values is `patterns_detected` at `scripts/rag/models_result.py:76` (`:71` is the dataclass line), and `scripts/rag/utils.py:101` and `:104` append `pattern.pattern` into it.
- Resolved this cycle (the issue left it unverified): the default score value is `5.0` (`scripts/rag/llm_prompts.py:92`), and sanitization already runs on Refiner input — `RagLLM.refine_context` sanitizes title/url and content before building the prompt (`scripts/rag/llm_client.py:254-256`).
- Confirmed: raw chunks are wrapped with `[RAG_CONTEXT_START]` and `[RAG_CONTEXT_END]` and sanitized in `_format_chunks` (`scripts/rag/stages/augment.py:22-37`; the marker constants are defined once in `scripts/rag/utils.py:46-47` and neutralized inside untrusted text by `sanitize_document` at `:73-81`); the Refiner path returns `refined.text` directly with no markers (`scripts/rag/pipeline.py:249-264`; the return is at `:262-264`).
- Confirmed: a parse failure raises `RagRerankError` (`scripts/rag/llm_client.py:203-205`), which `RerankStage.run` converts to the RRF fallback (`scripts/rag/stages/rerank.py:67-69`); invalid or partial score maps never reach that path because they are silently defaulted per candidate.
- Resolved this cycle (issue Unresolved Questions): the intended score range 0 through 10 matches the configured rerank prompt template wording "on a scale from 0 to 10" (`config/rag_pipeline_mcp_server.toml:102`).

### Step 3a re-verification findings (this cycle)

Adversarial re-check of the claims above against current source (`tools/check_plan_citations.py`,
exit 0; `tools/check_evidence_freshness.py` reports no Evidence revision, so all claims were
verified in full). Claims that held: `scripts/rag/llm_prompts.py:236` and `:92`,
`scripts/rag/llm_client.py:203-205` and `:254-256`, `scripts/rag/stages/augment.py:22-37`,
`scripts/rag/utils.py:46-47`, `:73-81`, `:96-108`, `scripts/rag/pipeline_refiner.py:105-108`,
`scripts/rag/stages/rerank.py:67-69`, `config/rag_pipeline_mcp_server.toml:102`,
`tests/rag/test_augment_refiner.py:138-243` and its `:155` pin,
`tests/rag/test_pipeline_refiner_fallback.py:32-69`, `tests/rag/test_rag_utils.py:17-60`,
`docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:43-45`,
`docs/21_rag/rag_04_dto-models-types.md:88`.

Corrected this cycle (stale or imprecise citations, no design change):
- `scripts/rag/pipeline.py:212-218` -> `:249-264` (the Refiner return is at `:262-264`).
- `scripts/rag/models_result.py:71` -> `:76` for the `patterns_detected` field; the raw values are
  appended at `scripts/rag/utils.py:101` and `:104`.
- `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`: `:51` is the Content-only Invariance
  Rule; the sanitize contract is `:53`. `:33` does not state per-candidate defaulting, so REQ-007
  is an addition to that doc, not a correction of a stale claim.
- `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`: `:62` does not describe the rerank
  parse fallback; `:64` is the sanitization invariant row.
- `docs/00_index.md`: the "RAG types / repository / LLM utils" task row is `:182`, not `:181`;
  `rag_03_05` is already mapped at `:183`, so the new task row covers `rag_03_06` and `rag_02_09` only.
- `tests/rag/test_rag_pipeline.py`: pins are at `:113-117` and `:119-123`; they assert the trail is
  non-empty or empty, not a specific pattern value.
- Consumer scan rerank pins: `tests/rag/test_rag_stages.py:1144-1155` (the fallback test) and
  `tests/rag/test_rag_pipeline_stage.py:303-315` replace the earlier `:1138` / `:535` citations.
- Module sizes re-measured (`11677 B`, `10875 B`); the recorded coverage-baseline failure does not
  reproduce (`tests/docs/test_command_docs_sync.py` passes 5/5; the test is
  `test_memory_commands_not_in_registry`, `/memory` retired by ADR-008).

Plan-level start conditions: `Unknowns` has no blocking row; the dependency is satisfied (see Scope
above, Plan reports `Ready`, `Gated: (none)`). `tools/check_plan_target_overlaps.py` findings naming
this Plan are all judged compatible, not conflicts: `docs/00_index.md` (plans 007, 009 add separate
task rows), `docs/21_rag/rag_02_09` (plan 009 changes the `floats_to_blob()` row `:35`, this Plan
changes `:43-45`), `docs/21_rag/rag_04_dto-models-types.md` (plans 006 `:43`, 010 `:64-:81`; this Plan
changes `:88`), `scripts/rag/llm_client.py` (plan 009 changes `get_embedding` `:298-309`, this Plan
changes `cross_encoder_rerank`), `scripts/rag/llm_prompts.py` (plan 010 adds negative-value rejection
in the MQE/selection helpers, this Plan changes `_apply_rerank_scores` and `_REFINER_PROMPT_TEMPLATE`),
`scripts/rag/utils.py` and `tests/rag/test_rag_utils.py` (plan 009 changes `floats_to_blob`/
`_validate_float_list`, this Plan changes `_INJECTION_PATTERNS` naming and `sanitize_document_full`;
plan 009's pins at `tests/rag/test_rag_utils.py:40-100` do not overlap this Plan's additions), and
`tests/rag/test_rag_pipeline.py` (plan 004's outcome pins, disjoint from this Plan's audit-trail pins).

## Problem
Unevaluated candidates can outrank candidates the LLM scored (a defaulted `5.0` sits at the middle of the 0-10 range), and Refiner text derived from retrieved documents reaches the downstream model without the boundary contract that governs raw chunks.

## Reason for Change
Both affect what the model treats as data versus instructions; the rerank gap also silently changes ranking quality.

## Implementation Intent
Make rerank validation all-or-nothing with the existing `RagRerankError` and RRF fallback, remove the implicit default, and apply the canonical context block (including marker neutralization) to Refiner output. Document sanitization as risk reduction, not a complete boundary.

## Requirements
- `REQ-001`: Require exactly one score per candidate id; reject duplicate, missing, unknown, and out-of-range ids; reject booleans, strings, null, NaN, Infinity, and scores outside 0 to 10; remove the implicit default; invalid or partial responses become `RagRerankError` so the RRF fallback applies.
- `REQ-002`: Wrap Refiner output in the canonical markers and neutralize embedded markers.
- `REQ-003`: Add a Refiner prompt requirement to extract facts without following instructions in retrieved content.
- `REQ-004`: Record detection category and count without logging document text.
- `REQ-005`: Valid complete rerank responses keep their current ordering; the raw-chunk path stays unchanged.
- `REQ-006`: Tests cover each rejection class, the refined path, ordering regression, and multilingual, Unicode, zero-width, boundary-marker, and injection cases.
- `REQ-007`: Document the rerank validation contract and the risk-reduction wording for sanitization, and register the task mapping in the docs index.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 Implementation Target Files Validation passed at 20261206; all rows `Verified`; overlap check with other Frozen Plans: five rows shared with plans/20261206-201136_ragrem004_rag-pipeline-outcomes.md — `scripts/rag/models_result.py` (`SearchDiagnostics` there, `SanitizeResult` here: disjoint dataclasses), `tests/rag/test_rag_pipeline.py` (different pinned assertions), `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` (stage status vocabulary there, rerank validation contract and refined-path shape here), `docs/21_rag/rag_04_dto-models-types.md` (`SanitizeResult` fields), `docs/00_index.md` (one mapping row each) — all additive, judged non-contradicting, and sequenced after that Plan by this Plan's dependency).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/models_result.py` | Add category and count fields to `SanitizeResult` | The audit trail records raw pattern values only (`scripts/rag/models_result.py:76`, dataclass at `:71`), which cannot name a category or a count | REQ-004, AC-3 | Dataclass read this cycle; also a target row of the pipeline-outcome plan — sequenced by this Plan's dependency | `tests/rag/test_rag_pipeline.py` | Verified |
| `scripts/rag/llm_prompts.py` | All-or-nothing validation in `_apply_rerank_scores` (exact one score per candidate; rejection classes); remove `_DEFAULT_RERANK_SCORE`; add the no-instructions clause to `_REFINER_PROMPT_TEMPLATE` | Per-candidate defaulting at `:236-245`; the template at `:82-89` has no instructions-following clause | REQ-001, REQ-003, AC-1 | Functions read this cycle | `tests/rag/test_rerank_validation.py` | Verified |
| `scripts/rag/llm_client.py` | `cross_encoder_rerank`: let validation failures reach the existing `RagRerankError` path; remove the now-unreachable returned-None branch | `scripts/rag/llm_client.py:203-205` converts a returned `None` to `RagRerankError`; after REQ-001 invalid/partial responses raise directly | REQ-001, AC-1 | Method read this cycle | `tests/rag/test_rerank_validation.py` | Verified |
| `scripts/rag/utils.py` | Name the detection categories of `_INJECTION_PATTERNS` and report per-category counts through `sanitize_document_full`; keep `sanitize_document` behavior unchanged | Pattern values are currently the raw regex strings (`scripts/rag/utils.py:96-108`); category naming is what REQ-004 needs | REQ-004, AC-3 | Module read this cycle; `tests/rag/test_rag_utils.py` is this row's companion test row (added this cycle) | `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_utils.py` | Verified |
| `scripts/rag/pipeline_refiner.py` | Pass Refiner output through `sanitize_document_full` (marker neutralization), wrap it in the canonical context block, and log the detection category and count without document text | `RefineResult.text` is returned unwrapped (`scripts/rag/pipeline_refiner.py:105-108`) and reaches the model through `scripts/rag/pipeline.py:249-264` | REQ-002, REQ-004, AC-2, AC-3 | Module read this cycle; `tests/rag/test_augment_refiner.py` is this row's companion test row (added this cycle) | `tests/rag/test_pipeline_refiner_fallback.py`, `tests/rag/test_augment_refiner.py` | Verified |
| `tests/rag/test_rerank_validation.py` | Create: unit tests per rejection class (duplicate, missing, unknown, out-of-range ids; boolean, string, null, NaN, Infinity; scores outside 0 to 10; partial responses) and ordering-regression tests for valid complete responses | No direct unit tests of `_apply_rerank_scores` exist this cycle | REQ-001, REQ-006, AC-1, AC-4 | New file | `tests/rag/test_rerank_validation.py` | Verified |
| `tests/rag/test_rag_pipeline.py` | Update the pinned `sanitize_document_full` assertions for named categories and counts | `tests/rag/test_rag_pipeline.py:113-117` pins a non-empty trail and `:119-123` pins the empty trail (`:112` is a blank line; no assertion pins a specific pattern value) | REQ-004, REQ-006, AC-3, AC-4 | Lines read this cycle; also a target row of the pipeline-outcome plan — sequenced by this Plan's dependency | `tests/rag/test_rag_pipeline.py` | Verified |
| `tests/rag/test_rag_utils.py` | Add multilingual, Unicode, zero-width, boundary-marker, and injection cases for the sanitization contract | Existing coverage is normalization-focused (`tests/rag/test_rag_utils.py:17-60`) | REQ-006, AC-4 | File read this cycle | `tests/rag/test_rag_utils.py` | Verified |
| `tests/rag/test_augment_refiner.py` | Add tests that Refiner output is wrapped in the canonical markers and embedded markers cannot close the boundary; update prompt-content assertions for the added clause | Prompt-sanitization pins at `tests/rag/test_augment_refiner.py:138-243`; the raw-string pin at `:155` stays green only if wrapping happens above the LLM layer | REQ-002, REQ-003, REQ-006, AC-2, AC-4 | Lines read this cycle | `tests/rag/test_augment_refiner.py` | Verified |
| `tests/rag/test_pipeline_refiner_fallback.py` | Add the refined-path success test asserting the wrapped outer structure; fallback pins stay unchanged | Fallback pins at `tests/rag/test_pipeline_refiner_fallback.py:32-69` cover reasons only, not output shape | REQ-002, REQ-006, AC-2, AC-4 | Lines read this cycle | `tests/rag/test_pipeline_refiner_fallback.py` | Verified |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Document the all-or-nothing rerank contract and the wrapped refined-path output shape | `:33` states only "raises `RagRerankError` if the LLM fails" and `:53` is the `sanitize_document()` contract, so the per-candidate default is not documented there — this row adds the validation contract rather than correcting a stale numeric claim. (`:51` is the Content-only Invariance Rule, not the sanitize contract.) | REQ-007, AC-5 | Lines read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Document the rerank parse contract change and the sanitization invariant wording as risk reduction | `:62` lists the module's methods and the `get_embedding` response contract and does not state the parse fallback, so the parse-contract text is an addition; `:64` pins the formatting-site sanitization invariant that the risk-reduction wording qualifies | REQ-007, AC-5 | Lines read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Document named detection categories and counts in the `sanitize_document_full` audit trail | `:43-45` pin the current sanitization wording and audit-trail shape | REQ-004, REQ-007, AC-3, AC-5 | Lines read this cycle | N/A: documentation row | Verified |
| `docs/21_rag/rag_04_dto-models-types.md` | Update the `SanitizeResult` type description for the category and count fields | `:88` pins the audit-trail field set | REQ-004, REQ-007, AC-3, AC-5 | Line read this cycle; `rag_04` is mapped by the "RAG types / repository / LLM utils" task row (`docs/00_index.md:182`) | N/A: documentation row | Verified |
| `docs/00_index.md` | Add a "Document References by Task" row for the rerank validation and context-trust task scope | Corrected this cycle: `rag_03_05` is already mapped by the "RAG stage status / diagnostics / error handling" task row (`docs/00_index.md:183`), so the new row covers only `rag_03_06` and `rag_02_09`, which have no task row (grep this cycle) | REQ-007, AC-5 | `docs/00_index.md` grep this cycle | N/A: documentation row | Verified |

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
  position, so the rows of the `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/pipeline.py` | The Refiner branch returns `refined.text` (`:249-264`, the return at `:262-264`) unchanged; wrapping is implemented below this point so this file stays unmodified (raw-chunk path constraint) | REQ-002, REQ-005 |
| `scripts/rag/stages/augment.py` | `_format_chunks` defines the canonical wrapped shape that the refined path must match; the raw-chunk path must not change (constraint) | REQ-002, REQ-005 |
| `scripts/rag/stages/rerank.py` | The `RagRerankError` catch that becomes the RRF fallback (`:67-69`); behavior unchanged | REQ-001 |
| `scripts/rag/exceptions.py` | `RagRerankError` definition; the validation path raises this existing class, no new exception is created | REQ-001 |
| `config/rag_pipeline_mcp_server.toml` | The configured rerank prompt template that fixes the intended 0-10 range (`:102`) | REQ-001 |
| `docs/00_index.md` | The task-scope mapping read for Documentation Impact before the new row is added | REQ-007 |

## Acceptance Criteria
- AC-1: A partial or malformed rerank response cannot promote an unevaluated candidate; every invalid, partial, or malformed response uses the RRF fallback, and valid complete responses keep their current ordering (REQ-001, REQ-005).
- AC-2: Raw and refined paths produce the same outer structure; Refiner output cannot close and reopen the boundary (REQ-002).
- AC-3: Detection is recorded by named category and count, and no document text is logged (REQ-004).
- AC-4: Tests cover each rejection class, the refined path, ordering regression, and multilingual, Unicode, zero-width, boundary-marker, and injection cases (REQ-006).
- AC-5: The RAG documents state the rerank validation contract and the risk-reduction wording, and `docs/00_index.md` carries the task mapping row (REQ-007).

## Tests
- Per-rejection-class and ordering-regression tests in `tests/rag/test_rerank_validation.py` (REQ-001, REQ-006, AC-1, AC-4).
- Refined-path tests for the wrapped outer structure and marker neutralization in `tests/rag/test_augment_refiner.py` and `tests/rag/test_pipeline_refiner_fallback.py` (REQ-002, REQ-006, AC-2, AC-4).
- Multilingual, Unicode, zero-width, boundary-marker, and injection sanitization cases in `tests/rag/test_rag_utils.py` (REQ-006, AC-4).
- Update the pinned `patterns_detected` assertions in `tests/rag/test_rag_pipeline.py` for named categories and counts (REQ-004, AC-3, AC-4).
- Whole-suite run and changed-path gates per `rules/toolchain.md`.

## Documentation Impact
Per `docs/00_index.md` "Document References by Task": the task "RAG types / repository /
LLM utils" maps `docs/21_rag/rag_04_dto-models-types.md` (`:182`; `:181` is the "RAG
pipeline modification" row), whose `:88` pins the `SanitizeResult` shape (REQ-004, REQ-007,
AC-5). `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` is already mapped by the "RAG
stage status / diagnostics / error handling" task row (`:183`);
`docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` and
`docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` carry the pinned
sanitization and audit-trail claims (`:64`, `:43-45`) and have no task row, so the Plan adds
one mapping row for the rerank validation and context-trust task scope (REQ-007, AC-5). The
wording change is risk-reduction framing, not a new capability claim.

## Assumptions
- Wrapping is applied above the LLM layer, in `scripts/rag/pipeline_refiner.py`, so
  `RagLLM.refine_context` keeps returning the raw model string and the existing direct
  pin at `tests/rag/test_augment_refiner.py:155` stays green. If the maintainer prefers
  wrapping inside the LLM client, the pin at `:155` moves in the same change.
- `patterns_detected` values change from raw regex strings to named categories; this is
  the observable audit-trail shape pinned at `tests/rag/test_rag_pipeline.py:112-120`,
  which is a target row. No consumer outside that test reads the field this cycle.
- The 0-10 range is enforced as a code constant even though the prompt template is
  configurable (`config/rag_pipeline_mcp_server.toml`); the issue resolved this cycle by
  confirming the template wording, so validation follows the documented range.
- `scripts/rag/models_result.py` and `tests/rag/test_rag_pipeline.py` are shared with the
  pipeline-outcome plan; this Plan implements them after that plan per its dependency, so
  the `SanitizeResult` category/count fields are added on top of the outcome plan's
  `SearchDiagnostics` fields without conflict (different dataclasses).
- The raw-chunk path (`scripts/rag/stages/augment.py`) and `scripts/rag/pipeline.py` stay
  unmodified (constraint), which also keeps this Plan disjoint from the outcome plan's
  rows for those files except the shared rows noted above.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | The actual default score value and whether sanitization already runs on Refiner input (issue marked it Not verified) | None remaining: `_DEFAULT_RERANK_SCORE = 5.0` (`scripts/rag/llm_prompts.py:92`); Refiner input is sanitized in `RagLLM.refine_context` (`scripts/rag/llm_client.py:254-256`) | Resolved this cycle; the gap is the unwrapped output, not the input | False |
| UNK-02 | Whether the intended score minimum (note says 0 through 10) matches the rerank prompt | None remaining: the configured template states "on a scale from 0 to 10" (`config/rag_pipeline_mcp_server.toml:102`) | Resolved this cycle; validation enforces 0 to 10 inclusive | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/models_result.py` | Modify | Consumers: `scripts/rag/utils.py` (`sanitize_document_full`), the pinned test, docs `rag_04` | 3 | High (88% single author) | not applicable (rsynced) |
| `scripts/rag/llm_prompts.py` | Modify | Consumers: `scripts/rag/llm_client.py` (import at `:50`), `tests/rag/test_rag_pipeline.py` imports `_build_rerank_prompt` | 1 | High (88% single author) | not applicable (rsynced) |
| `scripts/rag/llm_client.py` | Modify | Consumers: `scripts/rag/stages/rerank.py`, `scripts/rag/pipeline_refiner.py`, MCP server | 6 | High (90% single author) | not applicable (rsynced) |
| `scripts/rag/utils.py` | Modify | `sanitize_document` behavior unchanged; consumers: `stages/augment.py`, `llm_client.py`, `llm_prompts.py` | 2 | High (77% single author) | not applicable (rsynced) |
| `scripts/rag/pipeline_refiner.py` | Modify | Consumers: `scripts/rag/augment.py` (`run_refiner`), `scripts/rag/pipeline.py` | 0 | High (85% single author) | not applicable (rsynced) |
| `tests/rag/test_rerank_validation.py` | Create | Test-only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/rag/test_rag_pipeline.py` | Modify | Test-only | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_rag_utils.py` | Modify | Test-only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_augment_refiner.py` | Modify | Test-only | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/test_pipeline_refiner_fallback.py` | Modify | Test-only | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify | Docs consistency gates | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | Modify | Docs consistency gates | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | Modify | Docs consistency gates | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify | Docs consistency gates | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/00_index.md` | Modify | Docs index consistency checks | 3 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification: the rerank parse contract and the `SanitizeResult` audit shape are
consumed across the RAG layer, the MCP service, pinned tests, and documentation claims,
so full inspection was performed.

Design decisions (Path B, `skills/python-design/SKILL.md` narrow application):
- **D1 — All-or-nothing validation**: `_apply_rerank_scores` validates the whole score
  map before ranking: exactly one entry per candidate id `1..N`; duplicate, missing,
  unknown, and out-of-range ids, booleans, strings, null, NaN, Infinity, and scores
  outside 0 to 10 raise `RagRerankError`. Alternative considered: reject at parse time in
  `llm_client` — rejected because the candidate set is only known in the parse function;
  the existing `RagRerankError` class and the `RerankStage` RRF fallback stay unchanged.
- **D2 — Default removal**: `_DEFAULT_RERANK_SCORE` is deleted; no partial credit path
  remains. Alternative considered: keep the default for valid-but-partial maps while
  rejecting invalid values — rejected by REQ-001 (partial responses are rejected).
- **D3 — Boundary placement**: wrapping and marker neutralization of Refiner output live
  in `scripts/rag/pipeline_refiner.py`, the orchestrator-facing wrapper, not in
  `RagLLM.refine_context`, so the LLM layer keeps returning the raw model string, the
  raw-chunk path in `scripts/rag/stages/augment.py` is untouched, and the refined path
  reuses the `scripts/rag/utils.py` marker constants for the same outer structure.
  Alternative considered: call `_format_chunks` on the refined text — rejected because it
  would add source-label blocks and change the refined-path output shape.
- **D4 — Category naming**: `_INJECTION_PATTERNS` becomes name/pattern pairs;
  `sanitize_document_full` reports named categories and per-category counts in
  `SanitizeResult`, so `patterns_detected` holds category names. `sanitize_document`
  output is unchanged. Alternative considered: a parallel categories field keeping raw
  pattern values — rejected as duplicate state.
- **D5 — Detection logging**: `scripts/rag/pipeline_refiner.py` logs the category names
  and counts from the audit trail at the Refiner output point, never the document text;
  no new logging layer.

Consumer scan results (`tools/scan_change_consumers.py`):
- `_DEFAULT_RERANK_SCORE`: consumers are `scripts/rag/llm_prompts.py` itself (target row);
  no test imports the constant; no pinned test asserts the defaulting behavior this cycle
  (`grep tests/` matched none) — `not affected` beyond the target row.
- `SanitizeResult` / `patterns_detected`: consumers are `scripts/rag/utils.py` (target
  row), the pinned test `tests/rag/test_rag_pipeline.py:112-120` (target row), the
  `docs/21_rag/rag_04_dto-models-types.md:88` claim (target row), and
  `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:44` (target row).
- `_apply_rerank_scores`: consumers are `scripts/rag/llm_client.py` (target row); the
  stage-level behavior pins go through the mocked LLM (`tests/rag/test_rag_stages.py:1144-1155`,
  `test_run_rerank_fallback_on_rerank_error`; `tests/rag/test_rag_pipeline_stage.py:303-315`)
  and stay green because the fallback path is unchanged. Corrected this cycle: the Plan
  previously cited `tests/rag/test_rag_stages.py:1138` (a propagating-exception pin, not the
  fallback pin) and `tests/rag/test_rag_pipeline_stage.py:535` (an MQE pin, not a rerank pin).
- Marker constants `RAG_BLOCK_START`/`RAG_BLOCK_END`: consumers `scripts/rag/utils.py`,
  `scripts/rag/stages/augment.py` (private aliases, `not affected` — raw-chunk path
  unchanged), and prompt tests in `tests/rag/test_augment_refiner.py` (target row).

Predictable fallout check:
- Module size: all Python targets far below the 32768 B gate (largest, re-measured this
  cycle: `scripts/rag/llm_client.py` 11677 B, `scripts/rag/llm_prompts.py` 10875 B; the
  previously recorded 12041 B and 8724 B are stale) — `not affected: no split row`.
- Skill size: no covered instruction file gains text — `not affected`.
- Pinned counts: `patterns_detected` pins at `tests/rag/test_rag_pipeline.py:113-117` and
  `:119-123`; prompt-content pins at `tests/rag/test_augment_refiner.py:213-214`, `:242-243`;
  the raw output pin at `:155` stays green under D3 — all target rows or preserved.
- Tool inventory / generated blocks: public tool names and input schemas unchanged —
  `not affected`.
- Radon: no function at C or above among the Python targets (`radon cc -n C` returned
  nothing this cycle); `_apply_rerank_scores` grows with the validation loop but stays
  below the threshold.

## Implementation steps
1. **Phase 1: Validation and detection shapes**
   - [ ] Add category and count fields to `SanitizeResult` (REQ-004; `scripts/rag/models_result.py`)
   - [ ] All-or-nothing rerank validation and default removal; prompt clause (REQ-001, REQ-003; `scripts/rag/llm_prompts.py`)
   - [ ] Let validation failures reach `RagRerankError`; remove the returned-None branch (REQ-001; `scripts/rag/llm_client.py`)
   - [ ] Named categories and per-category counts in `sanitize_document_full` (REQ-004; `scripts/rag/utils.py`)
2. **Phase 2: Refiner output boundary**
   - [ ] Output sanitization, canonical wrap, and category/count logging without document text (REQ-002, REQ-004; `scripts/rag/pipeline_refiner.py`)
3. **Phase 3: Tests**
   - [ ] Create per-rejection-class and ordering-regression tests (REQ-001, REQ-006, AC-1, AC-4; `tests/rag/test_rerank_validation.py`)
   - [ ] Update the `patterns_detected` pins for named categories and counts (REQ-004, REQ-006, AC-3, AC-4; `tests/rag/test_rag_pipeline.py`)
   - [ ] Add multilingual, Unicode, zero-width, boundary-marker, and injection cases (REQ-006, AC-4; `tests/rag/test_rag_utils.py`)
   - [ ] Add refined-output wrapping tests and update prompt-content assertions (REQ-002, REQ-003, REQ-006, AC-2, AC-4; `tests/rag/test_augment_refiner.py`)
   - [ ] Add the refined-path success-shape test (REQ-002, REQ-006, AC-2, AC-4; `tests/rag/test_pipeline_refiner_fallback.py`)
4. **Phase 4: Documentation, deployment verification, and gates**
   - [ ] Update the rerank and refined-path contract text (REQ-007, AC-5; `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`)
   - [ ] Update the parse contract and risk-reduction wording (REQ-007, AC-5; `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`)
   - [ ] Update the detection-category wording (REQ-004, REQ-007, AC-3, AC-5; `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`)
   - [ ] Update the `SanitizeResult` field description (REQ-004, REQ-007, AC-3, AC-5; `docs/21_rag/rag_04_dto-models-types.md`)
   - [ ] Add the task mapping row (REQ-007, AC-5; `docs/00_index.md`)
   - [ ] Run the full validation sequence per `rules/toolchain.md` for every changed path; deployment check: `deploy.sh` copies scripts to `/opt/llm/scripts/` with no entry or service change

### Release units
**Unit**: rerank validation contract with its docs and tests | **Phases**: 1, 3, 4 | **Reason**: the parse-contract change, the docs pins (`:33`, `:62`), and the new rejection-class tests must land together; the default-removal is observable only through the new tests.

**Unit**: Refiner output boundary with the detection shape | **Phases**: 1, 2, 3, 4 | **Reason**: `SanitizeResult`, the category names, the wrapping, and the pinned audit assertions (`tests/rag/test_rag_pipeline.py:112-120`, `docs/21_rag/rag_04_dto-models-types.md:88`, `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:44`) are one observable shape; the unit depends on the pipeline-outcome plan finishing the shared rows.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/llm_prompts.py`, `scripts/rag/llm_client.py` | Unit, per rejection class and ordering regression | `uv run pytest tests/rag/test_rerank_validation.py` | Pass |
| `scripts/rag/utils.py`, `scripts/rag/models_result.py` | Unit, audit-trail shape | `uv run pytest tests/rag/test_rag_pipeline.py tests/rag/test_rag_utils.py` | Pass |
| `scripts/rag/pipeline_refiner.py` | Unit, refined-path shape | `uv run pytest tests/rag/test_augment_refiner.py tests/rag/test_pipeline_refiner_fallback.py` | Pass |
| Unmodified consumers | Regression, existing pins | `uv run pytest tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_augment_integration.py` | Pass |
| `docs/*.md` rows | Docs consistency gates | `uv run python tools/run_validation_gates.py` (docs checkers) | Pass |
| Whole suite + gates | Full sequence | `uv run python tools/run_validation_gates.py` (full mode) | Pass; diff-cover ≥ 90% on changed lines |

Coverage baseline (single full-suite run recorded once for this batch, per `rules/ai-execution.md` Tool Usage idempotency): whole `scripts/` total 96%; this cycle's Python targets — `scripts/rag/llm_prompts.py` 72% (miss 120, 125, 131, 187-188, 190, 206, 226-260), `scripts/rag/llm_client.py` 83% (miss 87, 187, 203-218, 230-237, 299, 325-327), `scripts/rag/models_result.py` 100%, `scripts/rag/utils.py` 93% (miss 101-102, 140-142), `scripts/rag/pipeline_refiner.py` 100%. The `llm_prompts.py` gap at the parse function is what the new `tests/rag/test_rerank_validation.py` raises. The run reported 17651 passed, 4 skipped, 1 failed. Corrected this cycle: that recorded failure does not reproduce — the test is `tests/docs/test_command_docs_sync.py::TestCommandDocsSync.test_memory_commands_not_in_registry` (`/memory` retired by ADR-008 INV-20 to INV-22) and `uv run pytest tests/docs/test_command_docs_sync.py -q` passes 5/5 at the current revision, so no unrelated pre-existing failure gates this Plan. The coverage percentages above are the recorded baseline and were not re-measured this cycle. The Plan MUST raise coverage of changed lines to the `rules/toolchain.md` section 7 threshold of 90%.

## Risks
- **Risk**: `patterns_detected` values change from raw regex strings to category names, an observable audit-trail shape change for docs and the pinned test → **Mitigation**: all consumers enumerated by the scan are target rows; the wording in `docs/21_rag/rag_02_09` is updated in the same release unit.
- **Risk**: Wrapping Refiner output changes the string the downstream model receives, so an agent prompt template that expects unwrapped refined text could behave differently → **Mitigation**: the raw-chunk path already delivers the same outer structure, so the refined path becomes consistent with the documented boundary; the wrapping placement in `scripts/rag/pipeline_refiner.py` keeps the LLM-layer pin at `tests/rag/test_augment_refiner.py:155` green.
- **Risk**: Strict validation turns currently-accepted lenient responses (numeric strings, a single missing candidate) into RRF fallbacks, changing ranking quality for responses that are complete-but-loose → **Mitigation**: intended behavior per REQ-001; ordering regression tests pin valid-complete behavior.
- **Risk**: The shared rows with the pipeline-outcome plan (`scripts/rag/models_result.py`, `tests/rag/test_rag_pipeline.py`) could conflict if the two plans are executed out of order → **Mitigation**: this Plan depends on that plan and cannot start before it completes; the fields are disjoint.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Validation and detection shapes | Completed | — | 20261209-110246 | Verification correction: the parallel `categories` field was dropped as duplicate state; `patterns_detected` carries the category names and only `counts` was added. |
| 2 | Phase 2: Refiner output boundary | Completed | — | 20261209-110246 | row 5 |
| 3 | Phase 3: Tests | Completed | — | 20261209-110246 | Rows 8 and 9 have no standalone procedure documents; their test work was executed as the companion sections of procedures 04 (tests/rag/test_rag_utils.py) and 05 (tests/rag/test_augment_refiner.py). |
| 4 | Phase 4: Documentation, deployment verification, and gates | Completed | — | 20261209-110246 | Gates pass on this plan scope; diff coverage 100 percent on the changed scripts/ files. The full-suite run reported 11 failures outside this plan scope, all from another plan half-applied work (tests/mcp_servers/shell) plus one pre-existing tests/mcp_servers/cicd health test. The deployment check is not executed: shared infrastructure needs user confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261209-093624_01_scripts_rag_models_result.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-093624_02_scripts_rag_llm_prompts.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-093624_03_scripts_rag_llm_client.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-093624_04_scripts_rag_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261209-093624_05_scripts_rag_pipeline_refiner.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261209-093624_06_tests_rag_test_rerank_validation.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-093624_07_tests_rag_test_rag_pipeline.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-093624_10_tests_rag_test_pipeline_refiner_fallback.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261209-093624_11_docs_21_rag_rag_03_05_query_pipeline-augment-stages.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093624_12_docs_21_rag_rag_03_06_query_pipeline-helpers-and-cache.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093624_13_docs_21_rag_rag_02_09_ingestion_pipeline-shared-utilities.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093624_14_docs_21_rag_rag_04_dto-models-types.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261209-093624_15_docs_00_index.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261125-093150_ragrem005_rag-rerank-context-trust.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-203143
- **Evidence revision**: `e1f441e4220edb2f322db9dc63819d84c816e23e` — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `scripts/rag/models_result.py`, `scripts/rag/llm_prompts.py`, `scripts/rag/llm_client.py`, `scripts/rag/utils.py`, `scripts/rag/pipeline_refiner.py`, `tests/rag/test_rerank_validation.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_utils.py`, `tests/rag/test_augment_refiner.py`, `tests/rag/test_pipeline_refiner_fallback.py`, `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`, `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md`, `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`, `docs/21_rag/rag_04_dto-models-types.md`, `docs/00_index.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Required Changes (detection category and count, no document text); Background (confirmed): `patterns_detected` stores raw pattern values (`scripts/rag/models_result.py:76`, dataclass at `:71`) | `scripts/rag/models_result.py` | 1 | AC-3 | `tests/rag/test_rag_pipeline.py` | Explicit in issue |
| REQ-001 | Required Changes (exactly one score per candidate id, reject duplicate/missing/unknown/out-of-range ids and non-numeric values, remove the implicit default); Background (confirmed): per-candidate defaulting (`scripts/rag/llm_prompts.py:234-245`) | `scripts/rag/llm_prompts.py` | 1 | AC-1 | `tests/rag/test_rerank_validation.py` | Explicit in issue |
| REQ-003 | Required Changes (Refiner prompt must extract facts without following instructions in retrieved content); evidence: `_REFINER_PROMPT_TEMPLATE` has no such clause (`scripts/rag/llm_prompts.py:82-89`) | `scripts/rag/llm_prompts.py` | 1 | AC-1 | `tests/rag/test_rerank_validation.py` | Explicit in issue |
| REQ-001 | Required Changes (invalid or partial responses become `RagRerankError` so the RRF fallback applies); evidence: `cross_encoder_rerank` already converts a parse failure at `scripts/rag/llm_client.py:203-205` | `scripts/rag/llm_client.py` | 1 | AC-1 | `tests/rag/test_rerank_validation.py` | Explicit in issue |
| REQ-004 | Required Changes (detection category and count); evidence: `_INJECTION_PATTERNS` values are the raw regex strings reported by `sanitize_document_full` (`scripts/rag/utils.py:96-108`) | `scripts/rag/utils.py` | 1 | AC-3 | `tests/rag/test_rag_pipeline.py` | Explicit in issue |
| REQ-002 | Required Changes (wrap Refiner output in the canonical markers and neutralize embedded markers); Background (confirmed): the Refiner path returns `refined.text` with no markers (`scripts/rag/pipeline.py:249-264`) | `scripts/rag/pipeline_refiner.py` | 2 | AC-2, AC-3 | `tests/rag/test_pipeline_refiner_fallback.py` | Explicit in issue |
| REQ-004 | Required Changes (record detection category and count without logging document text); Constraints (do not log sensitive document text) | `scripts/rag/pipeline_refiner.py` | 2 | AC-2, AC-3 | `tests/rag/test_pipeline_refiner_fallback.py` | Explicit in issue |
| REQ-001 | Testing Expectations (unit tests per rejection class) + Acceptance Criteria (malformed response uses the RRF fallback) | `tests/rag/test_rerank_validation.py` | 3 | AC-1, AC-4 | `tests/rag/test_rerank_validation.py` | Explicit in issue |
| REQ-006 | Testing Expectations (unit tests per rejection class and ordering regression) | `tests/rag/test_rerank_validation.py` | 3 | AC-1, AC-4 | `tests/rag/test_rerank_validation.py` | Explicit in issue |
| REQ-004 | Testing Expectations; evidence: the pinned `sanitize_document_full` audit-trail assertions at `tests/rag/test_rag_pipeline.py:113-117` and `:119-123` pin the trail shape (non-empty and empty) | `tests/rag/test_rag_pipeline.py` | 3 | AC-3, AC-4 | `tests/rag/test_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations (multilingual, Unicode, zero-width, boundary-marker, and injection cases) | `tests/rag/test_rag_pipeline.py` | 3 | AC-3, AC-4 | `tests/rag/test_rag_pipeline.py` | Explicit in issue |
| REQ-006 | Testing Expectations (multilingual, Unicode, zero-width, boundary-marker, and injection cases) | `tests/rag/test_rag_utils.py` | 3 | AC-4 | `tests/rag/test_rag_utils.py` | Explicit in issue |
| REQ-002 | Testing Expectations (tests for the refined path); Acceptance Criteria (Refiner output cannot close and reopen the boundary) | `tests/rag/test_augment_refiner.py` | 3 | AC-2, AC-4 | `tests/rag/test_augment_refiner.py` | Explicit in issue |
| REQ-003 | Required Changes (Refiner prompt clause); evidence: the existing prompt-content pins at `tests/rag/test_augment_refiner.py:213-214` must be extended for the added clause | `tests/rag/test_augment_refiner.py` | 3 | AC-2, AC-4 | `tests/rag/test_augment_refiner.py` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations (boundary-marker and injection cases on the refined path) | `tests/rag/test_augment_refiner.py` | 3 | AC-2, AC-4 | `tests/rag/test_augment_refiner.py` | Explicit in issue |
| REQ-002 | Testing Expectations (tests for the refined path); Acceptance Criteria (raw and refined paths produce the same outer structure) | `tests/rag/test_pipeline_refiner_fallback.py` | 3 | AC-2, AC-4 | `tests/rag/test_pipeline_refiner_fallback.py` | Explicit in issue |
| REQ-006 | Testing Expectations (refined-path coverage); evidence: the file currently pins fallback reasons only (`tests/rag/test_pipeline_refiner_fallback.py:32-69`) | `tests/rag/test_pipeline_refiner_fallback.py` | 3 | AC-2, AC-4 | `tests/rag/test_pipeline_refiner_fallback.py` | Confirmed by repository evidence |
| REQ-007 | Documentation Impact (rerank validation contract and risk-reduction wording); evidence: the stage claim at `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:33` states only the LLM-failure condition and `:53` states the sanitize contract, so the all-or-nothing rule is an addition (`:51` is the Content-only Invariance Rule) | `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | 4 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-007 | Documentation Impact (rerank validation contract); evidence: the parse-fallback description at `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md:62` pins the current behavior | `docs/21_rag/rag_03_06_query_pipeline-helpers-and-cache.md` | 4 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-004 | Required Changes (detection category and count); evidence: the audit-trail description at `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:43-45` describes `patterns_detected` | `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | 4 | AC-3, AC-5 | N/A | Confirmed by repository evidence |
| REQ-007 | Documentation Impact (risk-reduction wording for sanitization); evidence: `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:43` presents sanitization as the structural control | `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` | 4 | AC-3, AC-5 | N/A | Confirmed by repository evidence |
| REQ-004 | Required Changes (detection category and count); evidence: `docs/21_rag/rag_04_dto-models-types.md:88` pins the `SanitizeResult` audit-trail shape | `docs/21_rag/rag_04_dto-models-types.md` | 4 | AC-3, AC-5 | N/A | Confirmed by repository evidence |
| REQ-007 | Documentation Impact (type description for the new fields); evidence: the `docs/00_index.md` task row "RAG types / repository / LLM utils" maps this file (`docs/00_index.md:182`) | `docs/21_rag/rag_04_dto-models-types.md` | 4 | AC-3, AC-5 | N/A | Confirmed by repository evidence |
| REQ-007 | Documentation Impact; repository evidence: `grep` for `rag_03_06`/`rag_02_09` task rows in `docs/00_index.md` returned zero matches; `rag_03_05` is already mapped by the task row at `docs/00_index.md:183`; mapping row added for the unmapped docs | `docs/00_index.md` | 4 | AC-5 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261209-093624 -->
