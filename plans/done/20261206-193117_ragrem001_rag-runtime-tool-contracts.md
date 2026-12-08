## Goal
- Build the RAG MCP runtime from one validated, immutable configuration object, validate boolean settings strictly, and make `rag_pipeline_tools.py` the single, tightly bounded definition of the four RAG tools.

## Priority
High

## Scope
- **In-Scope**: one frozen runtime DTO built once after validation; strict boolean validation at the config boundary; numeric range validation at startup; posture view, service configuration, and fingerprint derived from the same DTO instance; tightened tool input schemas; blank-after-trim query/URL rejection at the service boundary; removal of the undeclared `debug` read from `rag_debug_pipeline`; a registry-versus-`TOOL_LIST` comparison test; documentation updates for the new bounds and the single configuration object.
- **Out-of-Scope**: comparing Agent and RAG MCP database paths at startup; health and readiness behavior (issue ragrem002); pipeline outcomes (issue ragrem004).
- **Dependencies**: this Plan blocks the startup-posture, consistency-probes, and pipeline-outcomes Plans (issue ragrem002, issue ragrem003, issue ragrem004); those Plans must wait for this Plan's DTO.

## Background
Verified against current master at plan time (source: the Issue, itself a verified note). Confirmations from Step 2/3:
- `RagPipelineMCPService.start()` builds two configuration views from one `RagPipelineConfig`: `build_rag_cfg_adapter()` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:163`) and `_build_module_cfg()` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:80`). The module dict carries only 10 keys and omits `use_mqe`, `use_rerank`, `use_refiner`, `top_k_*`, and the refiner settings, so which value reaches the pipeline depends on `resolve_rag_config` layering (confirmed; the Issue's line citation `79-164` is stale — the function definition is at `scripts/rag/config_resolution.py:187`).
- Booleans are coerced with `bool()` in `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:84-88`, so a TOML string `"false"` becomes `True`. Numeric fields use `get_typed()`, which already rejects `bool` for numeric types (`scripts/shared/config_utils.py` — confirmed).
- `rag_debug_pipeline` reads an undeclared `debug` argument (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:255`); `rag_delete_document` declares `resource_scope_keys` as `{}` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py:132`).
- Confirmed by `rg`: no `page` or `page_size` tool parameter exists in `scripts`, `config`, or `tests` (only unrelated DB and EventBus uses); the Agent builds its tool view from the MCP-published `TOOL_LIST` through the runtime registry (`scripts/agent/services/mcp_tool_discovery_registry.py`).
- Correction to the Issue's `resource_scope_keys` example: `scripts/mcp_servers/mdq/mdq_tools.py` currently holds only empty mappings; non-empty mapping examples live in `scripts/mcp_servers/file/read_tools.py` (`{"path": "path"}`) and `scripts/mcp_servers/cicd/cicd_tools.py`. The closed `ResourceKeyKind` set (`scripts/shared/tool_metadata.py:61-63`) has no `"url"` kind, so the delete-tool mapping MUST use a permitted kind — `non_escalating` is the matching kind for a key no escalation rule reads.
- `config/agent.toml` boolean keys are already native TOML booleans (checked in Step 3); the strict-boolean requirement is a boundary defense against string values, and no `config/agent.toml` key changes.

## Problem
The effective runtime configuration cannot be proven from one place, string booleans are silently accepted as `True`, and the tool inputs of `rag_list_documents`, `rag_debug_pipeline`, and `rag_delete_document` are loosely bounded or inconsistently declared.

## Reason for Change
A misread boolean can enable an expensive or unsafe stage that the operator disabled, and an unbounded `limit` or blank query reaches the service. The later RAG remediation plans (issues ragrem002, ragrem003, ragrem004) depend on one trustworthy configuration object.

## Implementation Intent
- One frozen runtime DTO, built once after validation, used for the security posture, the service configuration, and the non-secret fingerprint.
- Strict boolean validation at the config boundary with field-specific errors; keep the existing `get_typed` numeric behavior.
- Keep `rag_pipeline_tools.py` as the canonical tool definition and tighten it: `lang` in `ja` or `en`, `limit` integer 1 to 200 (default 20), `minLength: 1` for queries and URLs, bounded `history_context`, a declared resource scope for delete in the repository's mapping format.
- The debug tool always collects debug output; keep `rag_run_pipeline.debug` because the response difference is documented in the published tool description and implemented (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:179` — checked in Step 3).
- Keep the intentional decision not to compare the Agent and RAG MCP database paths at startup.

## Requirements
- `REQ-001`: Replace the adapter plus `module_cfg` pair with one frozen DTO covering stage flags, prompts, top-k values, thresholds, RRF, MQE, Refiner, URLs, DB settings, and timeouts; the layering gap in `resolve_rag_config` disappears for this path because the complete DTO is the only input.
- `REQ-002`: Reject non-boolean values for boolean keys (strings, integers, null) with the key name in the error; keep `get_typed` behavior for numerics.
- `REQ-003`: Validate numeric ranges at startup: positive retries, workers, top-k values; non-negative busy timeout; score ranges.
- `REQ-004`: Derive the posture view, the service configuration, and the non-secret fingerprint from the same DTO instance.
- `REQ-005`: Tighten the four tool schemas: `lang` enum `ja`/`en`, `limit` integer 1-200 default 20, `minLength: 1` for query and URL properties, bounded `history_context`, and a declared `resource_scope_keys` mapping for `rag_delete_document`.
- `REQ-006`: Reject blank-after-trim query and URL values at the service boundary.
- `REQ-007`: Remove the undeclared `debug` read from `rag_debug_pipeline` (the debug tool always collects debug output).
- `REQ-008`: A test compares the Agent-visible schema built from the registry with `TOOL_LIST` for name, properties, required, types, enums, bounds, write metadata, serial metadata, and resource scope.
- `REQ-009`: Update the RAG configuration reference and the RAG MCP tool reference for the new bounds and the single configuration object.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).
Amended 2026-12-08 (fallout): added tests/shared/test_config_validator.py — Add startup numeric range validation tests (retries, workers, top-k, busy timeout, score ranges) that the Plan's Tests section assigns to this file but no row listed
Plan correction 2026-12-08 (owner approval): `scripts/mcp_servers/rag_pipeline/rag_pipeline_security.py` and `tests/mcp_servers/rag_pipeline/test_rag_security_validation.py` are demoted to Reference Files because no change is required there; the posture-view derivation (REQ-004) is implemented in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (`_rag_security_view` duplicates `RagPipelineConfig.non_secret_view()` under different keys) and its test.
Amended 2026-12-08 (scope): added scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py — Replace the hand-built _rag_security_view with RagPipelineConfig.non_secret_view() so the posture view derives from the same DTO instance; the fingerprint keys change from *_configured to *_present (owner approval 2026-12-08)
Amended 2026-12-08 (scope): added tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py — Update the posture-view assertions that call rag_pipeline_server._rag_security_view to the DTO view keys

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/config_utils.py` | Modify | Add strict boolean validation (reject non-bool for boolean keys, key name in error); keep `get_typed` numeric behavior | REQ-002 | `get_typed` def and bool-for-numeric rejection, `scripts/shared/config_utils.py:56-78` (checked in Step 3) | `tests/shared/test_config_utils.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Modify | Replace `bool()` coercions and `build_rag_cfg_adapter()` with one frozen DTO built after validation; `non_secret_view()` reads the same instance | REQ-001, REQ-002, REQ-004 | `bool()` calls at lines 84-88 and `build_rag_cfg_adapter()` at line 163 (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Verified |
| `scripts/shared/config_validator.py` | Modify | Add startup numeric range validation (retries, workers, top-k, busy timeout, score ranges); `validate()` currently has no range checks | REQ-003 | `grep` for range/bound rules in `scripts/shared/config_validator.py` found none (checked in Step 3) | `tests/shared/test_config_validator.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` | Modify | Tighten the four tool schemas and declare the delete resource scope mapping | REQ-005 | `resource_scope_keys: {}` at lines 45, 74, 105, 132; no enum/bounds present in `inputSchema` (checked in Step 2) | `tests/shared/test_rag_tools_consistency.py` | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Modify | `start()` uses the single DTO instance; remove `_build_module_cfg`; reject blank-after-trim query/URL; remove the undeclared `debug` read | REQ-001, REQ-004, REQ-006, REQ-007 | `_build_module_cfg` at line 80, used at lines 108-109; undeclared `debug` read at line 255 (checked in Step 2) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Verified |
| `tests/shared/test_config_utils.py` | Modify | Add boolean strict-validation tests (string, integer, null rejected with field-specific message) | REQ-002; Acceptance criterion 3 | Existing `get_typed` type-matrix tests, `tests/shared/test_config_utils.py:40-45` (checked in Step 3) | — | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Modify | Add DTO tests: single instance, immutability after posture validation, runtime values equal validated TOML values | REQ-001, REQ-004; Acceptance criteria 1, 2 | Existing file exists, no bool-assertion test present (`grep` found none, checked in Step 3) | — | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Modify | Add tests for `start()` deriving all views from one DTO and blank-after-trim rejection at the service boundary | REQ-004, REQ-006; Acceptance criterion 4 | Existing file exists (checked in Step 3) | — | Verified |
| `tests/shared/test_rag_tools_consistency.py` | Modify | Extend the membership-only tests with a registry-versus-`TOOL_LIST` schema comparison and tool schema bound tests | REQ-005, REQ-008; Acceptance criteria 4, 5 | Current tests assert registry membership only (checked in Step 3) | — | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Document the single configuration object and the strict boolean/numeric range rules | REQ-009 | RAG configuration reference exists (checked in Step 3); Issue Constraint requires the entry | — | Verified |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | Modify | Document the tightened RAG tool input bounds | REQ-009 | RAG MCP tool reference exists, `rag_list_documents` bounds described at line 33 (checked in Step 3) | — | Verified |
| `tests/shared/test_config_validator.py` | Modify | Add startup numeric range validation tests (retries, workers, top-k, busy timeout, score ranges) that the Plan's Tests section assigns to this file but no row listed | REQ-003 / AC-6 | Existing file; Plan Tests section and Validation plan name it for REQ-003, Step 3a found no row | — | Verified |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | Replace the hand-built _rag_security_view with RagPipelineConfig.non_secret_view() so the posture view derives from the same DTO instance; the fingerprint keys change from *_configured to *_present (owner approval 2026-12-08) | REQ-004 / AC-2 | scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py lines 67-118: _cfg is loaded once and _rag_security_view(_cfg) builds a second view with different keys; web_search_server uses cfg.non_secret_view() (checked in Step 3a) | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Verified |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Modify | Update the posture-view assertions that call rag_pipeline_server._rag_security_view to the DTO view keys | REQ-004 / AC-2 | tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py line 141 calls rag_pipeline_server._rag_security_view (checked in Step 3a) | — | Verified |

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
| `scripts/rag/config_resolution.py` | Layering semantics the DTO must satisfy; no modification needed for this path (see Design) | REQ-001 |
| `scripts/rag/models_config.py` | `RagConfigImpl` field set the DTO must match (`_DTO_FIELDS` consumers) | REQ-001 |
| `scripts/rag/pipeline.py` | Confirms `resolve_rag_config` call path and the DTO-as-cfg protocol shape | REQ-001 |
| `scripts/mcp_servers/rag_pipeline/document_manager.py` | Confirms no modification is required: blank-URL rejection lands at the service boundary, not in the manager (correction to the Issue's target list) | REQ-006 |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_security.py` | Posture checks read `cfg` attributes the DTO preserves; no modification needed (demoted from a target row on 2026-12-08) | REQ-004 |
| `tests/mcp_servers/rag_pipeline/test_rag_security_validation.py` | Existing `non_secret_view()` and posture tests that must keep passing unchanged | REQ-004 |
| `scripts/shared/resource_scope.py` | `validate_tool_schema_v2()` rules the new `resource_scope_keys` mapping must pass | REQ-005 |
| `scripts/shared/tool_metadata.py` | `ResourceKeyKind` closed value set (`path`, `branch`, `repo`, `issue`, `pull_request`, `non_escalating`) — no `"url"` kind exists (checked in Step 2) | REQ-005 |
| `scripts/agent/services/mcp_tool_discovery_registry.py` | Agent-side tool view built from the MCP-published `TOOL_LIST`; basis for the comparison test | REQ-008 |
| `tests/rag/test_config_resolution.py` | Pins `resolve_rag_config` layering behavior; must keep passing unchanged | REQ-001 |
| `config/rag_pipeline_mcp_server.toml` | Boolean keys are already native TOML booleans; read to confirm no key changes and no new key is added | REQ-002; Issue Constraint |
| `config/agent.toml` | Read only to confirm no affected key changes and the RAG tool registry route; no modification | REQ-002; Issue Constraint |

## Acceptance Criteria
- AC-1: Every supported configuration key maps to exactly one DTO field, and runtime values equal the validated TOML values in tests (REQ-001).
- AC-2: The DTO cannot be mutated after posture validation (REQ-001, REQ-004).
- AC-3: A string, integer, or null for a boolean key fails startup with a field-specific message (REQ-002).
- AC-4: Invalid `lang`, `limit`, blank query, and blank URL return argument errors (REQ-005, REQ-006).
- AC-5: A test compares the Agent-visible schema (from the registry) with `TOOL_LIST` for name, properties, required, types, enums, bounds, write metadata, serial metadata, and resource scope (REQ-008).
- AC-6: Numeric range violations (retries, workers, top-k, busy timeout, score ranges) fail startup validation (REQ-003).
- AC-7: The RAG configuration reference and RAG MCP tool reference state the new bounds and the single configuration object (REQ-009).
- AC-8: `rag_debug_pipeline` no longer reads an undeclared `debug` argument; the debug tool always collects debug output (REQ-007).

## Tests
- Unit tests for the DTO construction, immutability, and TOML-value equality (REQ-001, REQ-004) in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`.
- Unit tests for strict boolean validation with field-specific errors (REQ-002) in `tests/shared/test_config_utils.py`.
- Unit tests for startup numeric range validation (REQ-003) in `tests/shared/test_config_validator.py`.
- Unit tests for each tool schema bound and the delete resource scope mapping (REQ-005) in `tests/shared/test_rag_tools_consistency.py`.
- Registry-versus-`TOOL_LIST` comparison test (REQ-008) in `tests/shared/test_rag_tools_consistency.py`.
- Service boundary tests: one DTO instance drives all three views; blank-after-trim query/URL rejection; debug tool no longer reads `debug` (REQ-004, REQ-006, REQ-007) in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`.
- Whole-suite run per `rules/toolchain.md`; ruff, mypy, and the contract-manifest checks for changed paths.

## Documentation Impact
Per `docs/00_index.md` "Document References by Task" (RAG pipeline spec, MCP server spec): the RAG configuration reference must document the single configuration object and the strict boolean/numeric rules (REQ-009), and the RAG MCP tool reference must state the tightened input bounds (REQ-009). Intent and constraints only, per the Issue Constraint.

## Assumptions
- The Issue's `{"url": "url"}` scope-key example is invalid against the closed `ResourceKeyKind` set; `non_escalating` is assumed for the delete tool's `url` key because no escalation rule reads it (`scripts/shared/tool_metadata.py` — confirmed in Step 2).
- The Issue's stale line citation `scripts/rag/config_resolution.py:79-164` refers to the layering behavior confirmed at the current def site (`:187`).
- `config/agent.toml` needs no key changes because its booleans are already TOML booleans.
- The `debug` parameter of `rag_run_pipeline` stays: the response difference is documented in the tool's own published description and implemented (`rag_pipeline_service.py:179`).
- Step 8b overlap judgment (compatible): the audit intent-before-dispatch plan also targets `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, but only to restate the no-auto-retry rule for `outcome_unknown` (its own procedure for that file is already Completed); this Plan changes the RAG tool input bounds section of the same doc. The two designs do not contradict each other.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Intended `resource_scope_keys` value for `rag_delete_document` | Resolved by repository evidence: `ResourceKeyKind` has no `"url"` kind (`scripts/shared/tool_metadata.py:61-63`) | Use a permitted kind (`non_escalating`) in the mapping; confirmed by `validate_tool_schema_v2()` rules | False (resolved) |
| UNK-02 | Whether `rag_run_pipeline.debug` has a documented response difference | Resolved: the tool description documents the difference and `rag_pipeline_service.py:179` implements it; `docs/21_rag` shows no contradicting statement | Keep `debug` as implemented | False (resolved) |
| UNK-03 | Location of the Agent-side static tool definition mentioned in the source note | Resolved by `rg` and registry read: the Agent builds its view from `TOOL_LIST` via `scripts/agent/services/mcp_tool_discovery_registry.py`; no second hand-written Agent schema in this repository | No action; the comparison test targets the registry view | False (resolved) |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/config_utils.py` | Modify | High — imported by 16 modules across db, eventbus, mcp_servers, shared (dependency graph, checked in Step 3); only a new helper is added, existing behavior unchanged | 4 | High (89% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Modify | Medium — imported by document_manager, security, server, service within the package (checked in Step 3) | 4 | High (94% single author) | not applicable (rsynced) |
| `scripts/shared/config_validator.py` | Modify | Medium — consumers are production_config_validator and the RAG config path (checked in Step 3) | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` | Modify | Medium — single importer `rag_pipeline_server.py` plus the registry pipeline (checked in Step 3) | 1 | High (86% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Modify | Medium — single importer `rag_pipeline_server.py` (checked in Step 3) | 0 | High (90% single author) | not applicable (rsynced) |
| `tests/shared/test_config_utils.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_rag_tools_consistency.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_config_validator.py` | Modify | Not assessed (amendment 2026-12-08) | N/A | N/A | Not assessed (amendment 2026-12-08) |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Modify | Not assessed (amendment 2026-12-08) | N/A | N/A | Not assessed (amendment 2026-12-08) |
| `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Modify | Not assessed (amendment 2026-12-08) | N/A | N/A | Not assessed (amendment 2026-12-08) |

## Design
Path B. Architecture (layer contract per `.importlinter`, `lint-imports` pass: 10 contracts kept):
- `shared` is the leaf layer; the strict boolean helper added in `scripts/shared/config_utils.py` must not import other layers. `mcp_servers` may depend on `shared`; the DTO lives in `scripts/mcp_servers/rag_pipeline/` and satisfies the `RagConfig` protocol defined in `scripts/rag/models_config.py` without importing `rag` (the service already lazily imports `rag.pipeline` at runtime, an existing accepted pattern).
- Design decision (python-design, narrow): the DTO is passed as the single `cfg` input to `RagPipeline`; `resolve_rag_config` is not modified. Alternative considered: add a no-fallback branch inside `resolve_rag_config` — rejected because the layering gap exists only when keys are omitted, and a complete DTO removes it without touching a widely used function (`tests/rag/test_config_resolution.py` pins that layering behavior).
- `build_llm_url` / `build_embed_url` normalization remains at the service boundary; URL construction output is derived from the DTO values, so the DTO is still the single source.
- Consumer scan (Step 3, import scan per target): the DTO change reaches `scripts/mcp_servers/rag_pipeline/rag_pipeline_security.py` (reads `cfg` attributes the DTO preserves: not affected, Reference row) and `scripts/mcp_servers/rag_pipeline/document_manager.py` (not affected); `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` builds its own `_rag_security_view` and becomes a target row by the 2026-12-08 correction.
- Predictable fallout (Step 3): module sizes of all Python targets are between 865 B and 12,171 B, below the 32768 B gate — no split rows. No `tools/` inventory change. No pinned counts found in the RAG tests for the changed lists (`grep` of length assertions — checked in Step 3). No generated-reference-domain file content changes (`config/agent.toml` unchanged).
- Historical analysis (Path B): Churn/Bus Factor recorded by `tools/fill_affected_areas.py` into the Affected areas table.
- Operational dependency inspection (Path B): port 8013 (`[mcp_servers.rag_pipeline]` in `config/agent.toml:378`) shows no listening process on this host; the production DB path is `/opt/llm/db/rag.sqlite` and `fuser` reported the file does not exist on this dev host, so the lock check is recorded as not run against production. No dependency upgrade is planned, so `pip-audit` does not apply.
- Validation quality baseline (Step 5): radon complexity is grade A for every Python target file; `vulture --min-confidence 80` reports no findings in the target files (only pre-existing unused variables in unrelated files); `bandit -r scripts/ -c pyproject.toml` reports pre-existing low-severity findings only, none in the target files. Coverage baseline (single full-suite run recorded once for this batch): see Validation plan; the Plan MUST raise diff-cover to 90% on changed lines per `rules/toolchain.md` section 7.

## Implementation steps

1. **Phase 1: Config boundary — strict boolean validation**
   - [ ] Add strict boolean validation with field-specific error messages in `scripts/shared/config_utils.py` (REQ-002); keep `get_typed` numeric behavior unchanged.
   - [ ] Unit tests in `tests/shared/test_config_utils.py` (REQ-002).
2. **Phase 2: Single frozen DTO**
   - [ ] Replace `bool()` coercions and `build_rag_cfg_adapter()` with one frozen DTO built once after validation in `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`; `non_secret_view()` reads the same instance (REQ-001, REQ-004).
   - [ ] Startup numeric range validation in `scripts/shared/config_validator.py` (REQ-003); unit tests in `tests/shared/test_config_validator.py`.
   - [ ] DTO unit tests in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` (REQ-001, REQ-004).
   - [ ] Modify (REQ-003; `tests/shared/test_config_validator.py`) — amendment 2026-12-08
3. **Phase 3: Tool contract tightening**
   - [ ] Tighten the four schemas and the delete resource scope mapping in `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` (REQ-005).
   - [ ] Remove the undeclared `debug` read and add blank-after-trim rejection at the service boundary in `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`; `start()` derives posture, service configuration, and fingerprint from the DTO instance (REQ-004, REQ-006, REQ-007).
   - [ ] Schema bound and registry-versus-`TOOL_LIST` tests in `tests/shared/test_rag_tools_consistency.py` (REQ-005, REQ-008); service tests in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` (REQ-004, REQ-006).
   - [ ] Modify (REQ-004; `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`) — amendment 2026-12-08
   - [ ] Modify (REQ-004; `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`) — amendment 2026-12-08
4. **Phase 4: Documentation**
   - [ ] Update `docs/21_rag/rag_05_01-configuration-reference.md` (REQ-009).
   - [ ] Update `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` (REQ-009).
5. **Phase 5: Deployment & Verification**
   - [ ] Run the full validation sequence per `rules/toolchain.md` (format, lint, type, import-linter, bandit, tests, diff-cover ≥ 90% on changed lines, docs gates) for every changed path.
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change must be committed and pushed first, and deploying is the user's decision (approval gate). No `deploy.sh` `cp` line change is needed (`scripts/` is rsynced; no new `config/*.toml`). Prerequisite: this Plan's files are the only RAG-runtime scope (REQ-001-REQ-009).

### Release units
**Unit**: single-dto | **Phases**: 2, 3 | **Reason**: removing `build_rag_cfg_adapter` and `_build_module_cfg` breaks the service, its tests and the server posture view until the service and server rows land (Plan correction 2026-12-08).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/config_utils.py` | Unit (boolean rejection) | `uv run pytest tests/shared/test_config_utils.py -v`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | Field-specific `ValueError` for string/int/null booleans |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | Unit (DTO, immutability, TOML equality) | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py -v` | Frozen DTO; values equal validated TOML values |
| `scripts/shared/config_validator.py` | Unit (numeric ranges at startup) | `uv run pytest tests/shared/test_config_validator.py -v` | Range violations raise with the key name |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` | Unit (schema bounds) + consistency | `uv run pytest tests/shared/test_rag_tools_consistency.py -v` | Bounds and mapping pass `validate_tool_schema_v2()` |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Unit + integration (lifespan) | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py tests/mcp_servers/rag_pipeline/test_rag_pipeline_lifespan.py -v` | One DTO instance feeds all views; blank values rejected; debug tool reads no `debug` |
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_security.py` | Unit | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_security_validation.py -v` | Posture and fingerprint read the same instance |
| Whole suite + gates | Full sequence | `uv run python tools/run_validation_gates.py` (full mode) | Pass; diff-cover ≥ 90% on changed lines; baseline below |
| Docs | Consistency gates | `uv run python tools/check_docs_consistency.py --domain rag` and `--domain mcp` | Pass with the new bounds documented |

Coverage baseline (single full-suite run started at 20261206-193117; recorded once for this batch, per `rules/ai-execution.md` Tool Usage idempotency): whole `scripts/` total 96%; per target file — `scripts/shared/config_utils.py` 100%, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` 99% (miss line 115), `scripts/shared/config_validator.py` 100%, `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` 100%, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` 100%, `scripts/mcp_servers/rag_pipeline/rag_pipeline_security.py` 100%. The run reported 17651 passed, 4 skipped, 1 failed; the failure (`tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry`, `/memory` not registered) is pre-existing and unrelated to this Plan's scope. The Plan MUST raise coverage of changed lines to the `rules/toolchain.md` section 7 threshold of 90%.

## Risks
- **Risk**: `scripts/shared/config_utils.py` is imported by 16 modules; a behavior change to `get_typed` would ripple across db, eventbus, and every MCP config loader → **Mitigation**: add a new strict-boolean helper instead of changing `get_typed` semantics; existing type-matrix tests in `tests/shared/test_config_utils.py` pin current behavior.
- **Risk**: removing `_build_module_cfg` changes the keys `resolve_rag_config` sees for the MCP path; tests pinning layering could regress → **Mitigation**: complete DTO covers every DTO field; `tests/rag/test_config_resolution.py` is untouched and must keep passing.
- **Risk**: tightening tool schemas can break Agent-side callers that pass out-of-range `limit` or `lang` → **Mitigation**: the Issue restricts changes to input contract and scope metadata only; published names, status, and safety metadata stay unchanged, and the comparison test locks the contract.
- **Risk**: the `non_escalating` kind choice for `rag_delete_document` depends on escalation rules not reading the `url` key (`scripts/agent/tool_policy.py:182` reads only `path`-kind keys) → **Mitigation**: verified in Step 2/3; recorded in Assumptions and re-checked by the consistency test.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Config boundary — strict boolean validation (`scripts/shared/config_utils.py`, `tests/shared/test_config_utils.py`) | Completed | — | 20261208-142500 |  |
| 2 | Single frozen DTO + startup range validation (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `scripts/shared/config_validator.py`, tests) | Completed | — | 20261208-142500 |  |
| 3 | Tool contract tightening + service boundary + security derivation (rows 4-6, tests rows 7-10) | Completed | — | 20261208-142500 |  |
| 4 | Documentation (`docs/21_rag/rag_05_01-configuration-reference.md`, `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`) | Completed | — | 20261208-142500 |  |
| 5 | Deployment & verification (gates, deploy hand-off) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261208-140526_01_scripts_shared_config_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-140526_02_scripts_mcp_servers_rag_pipeline_rag_pipeline_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-140526_03_scripts_shared_config_validator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-140526_04_scripts_mcp_servers_rag_pipeline_rag_pipeline_tools.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-140526_05_scripts_mcp_servers_rag_pipeline_rag_pipeline_service.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-140526_10_docs_21_rag_rag_05_01-configuration-reference.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-140526_11_docs_22_mcp_mcp_04_03_rag-pipeline-and-cicd.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-140526_13_scripts_mcp_servers_rag_pipeline_rag_pipeline_server.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261125-093146_ragrem001_rag-runtime-tool-contracts.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-193117
- **Evidence revision**: 1fe240220a5cbe9f95388f7ef3e0d0188ac2107a
- **Related target files**: `scripts/shared/config_utils.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, `scripts/shared/config_validator.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py`, `tests/shared/test_config_utils.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py`, `tests/shared/test_rag_tools_consistency.py`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, `tests/shared/test_config_validator.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes; `bool()` coercion confirmed in Step 2 (`rag_pipeline_models.py:84-88`) | `scripts/shared/config_utils.py` | 1 | AC-3 | `tests/shared/test_config_utils.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; adapter/module-dict split confirmed in Step 2 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 2 | AC-1, AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; `bool()` coercion confirmed in Step 2 (`rag_pipeline_models.py:84-88`) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 2 | AC-3 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; `non_secret_view()` contract read in Step 3 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py` | 2 | AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; absence of range checks confirmed in Step 3 | `scripts/shared/config_validator.py` | 2 | AC-6 | `tests/shared/test_config_validator.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; the Issue's `{"url": "url"}` example corrected in Step 2 (closed `ResourceKeyKind` set) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py` | 3 | AC-4 | `tests/shared/test_rag_tools_consistency.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes; adapter/module-dict split confirmed in Step 2 | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; `start()` builds two views from one config (Step 2) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 3 | AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 3 | AC-4 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Explicit in issue |
| REQ-007 | Required Changes; undeclared `debug` read confirmed in Step 2 (`rag_pipeline_service.py:255`) | `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | 3 | AC-8 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; existing type-matrix tests read in Step 3 | `tests/shared/test_config_utils.py` | 1 | AC-3 | N/A: test row, exercised by the Unit test entry in Tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | 2 | AC-1, AC-2 | N/A: test row, exercised by the Unit test entry in Tests | Explicit in issue |
| REQ-004 | Required Changes | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` | 2 | AC-2 | N/A: test row, exercised by the Unit test entry in Tests | Explicit in issue |
| REQ-004 | Required Changes | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 3 | AC-2 | N/A: test row, exercised by the Unit test entry in Tests | Explicit in issue |
| REQ-006 | Required Changes | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_mcp_service.py` | 3 | AC-4 | N/A: test row, exercised by the Unit test entry in Tests | Explicit in issue |
| REQ-005 | Required Changes | `tests/shared/test_rag_tools_consistency.py` | 3 | AC-4 | N/A: test row, exercised by the Unit test entry in Tests | Explicit in issue |
| REQ-008 | Testing Expectations; registry-built Agent view confirmed in Step 2 | `tests/shared/test_rag_tools_consistency.py` | 3 | AC-5 | N/A: test row, exercised by the comparison test entry in Tests | Confirmed by repository evidence |
| REQ-009 | Documentation Impact | `docs/21_rag/rag_05_01-configuration-reference.md` | 4 | AC-7 | N/A: documentation row | Explicit in issue |
| REQ-009 | Documentation Impact | `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | 4 | AC-7 | N/A: documentation row | Explicit in issue |
| REQ-003 | Amendment 2026-12-08: Add startup numeric range validation tests (retries, workers, top-k, busy timeout, score ranges) that the Plan's Tests section assigns to this file but no row listed | tests/shared/test_config_validator.py | Phase 2 | AC-6 | — | Confirmed by repository evidence |
| REQ-004 | Amendment 2026-12-08: Replace the hand-built _rag_security_view with RagPipelineConfig.non_secret_view() so the posture view derives from the same DTO instance; the fingerprint keys change from *_configured to *_present (owner approval 2026-12-08) | scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py | Phase 3 | AC-2 | `tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py` | Confirmed by repository evidence |
| REQ-004 | Amendment 2026-12-08: Update the posture-view assertions that call rag_pipeline_server._rag_security_view to the DTO view keys | tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py | Phase 3 | AC-2 | — | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261208-140526 -->
