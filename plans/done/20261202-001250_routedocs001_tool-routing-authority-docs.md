# Plan: Tool routing authority and registry responsibility wording

## Goal
- Make the tool responsibility model unambiguous in the source docstrings, ADR-003, and the shared and MCP documentation: static ownership reference (`ToolRegistry`), live runtime routing (`RuntimeToolRegistry`), producer-owned LLM schemas, and the per-call scheduler projection (`ToolSpec`) are four distinct concepts with one named owner each. Documentation and docstring text only.

## Priority
High

## Scope
- **In-Scope**:
  - Reword `scripts/shared/tool_registry.py` (module docstring, `ToolRegistry` class docstring, `ToolDefinition` docstring) and `scripts/shared/tool_spec.py` (`ToolSpec` docstring).
  - Rewrite ADR-003's Summary, the deleted-configuration-key sentence in Decision Detail #18, and add one state/effect subsection with the evaluation order and restart-versus-dynamic-recovery statements.
  - Correct the confirmed defects in the two shared-layer docs and the three `docs/22_mcp/` docs.
- **Out-of-Scope**:
  - Any routing, health, discovery, approval, or `ToolSpec` behavior change.
  - Removing the `ToolDefinition` fields `description` and `input_schema` (separate code-cleanup issue, id `tooldef001`).
  - Stale wording that presents the removed configuration keys `tool_safety_tiers` and `approval_risk_rules` as live inputs, including the rows in `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:48`, `docs/22_mcp/mcp_03_02_tool-registry.md:59-61`, `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md:40,53,75`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md:24`, `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md:67`, `docs/40_shared/shared_01_overview.md:142`, `docs/91_security/security_01_architecture-and-trust-boundaries.md:153,162`, and `docs/22_mcp/mcp_01_tool_ownership_matrix.md` (separate documentation issue, id `stalekeydocs001`).
  - `mcp_06_10` health-schema content, dedup and replay documentation, and residual Markdown and link cleanup.
  - Hand-editing generated guard blocks.
- **Dependencies**: none for the start. This Plan settles the terminology that `dedupdocs002` reuses, so that issue runs after this Plan; `tooldef001` must not remove fields before this Plan documents the contract, and `stalekeydocs001` runs after this Plan because its rows overlap two target rows here.
  - **Depends on**: N/A: none

## Background
RouteDocs001 bundles four components: registry wording, the ADR-003 rewrite, startup exclusion versus runtime health, and `ToolSpec.is_write` wording. Each claim was re-verified against current source before this Plan was written.

Verified current state (checked in Step 2):

- `scripts/shared/tool_registry.py:5` states that `RuntimeToolRegistry` is the sole runtime routing authority, while line 18 of the same module calls the module "the primary registry of all MCP tools". The module's only verified production role is drift-validation input; `get_server_for_tool()` is used only by drift validation and tests, which confirms it as a static ownership lookup.
- The same module docstring carries dated implementation-history commentary (lines 14-15) and `ToolDefinition`'s docstring carries unused-field, future-removal, and zero-caller text.
- `ToolDefinition.description` and `input_schema` have no consumer: no construction site populates them (`scripts/shared/tool_registry.py:254-259` and every test site pass only `name` and `server_key`), and no code reads the attributes. The docstring asserts an unimplemented `/v1/tools` compatibility purpose.
- `scripts/shared/tool_spec.py:25` describes `is_write` as "True when the tool has write/delete side effects". `RuntimeToolRegistry._build_tool_spec()` (`scripts/shared/runtime_tool_registry.py:225-240`) copies `tool.is_write` unchanged, so `is_write` is a producer-declared boolean, not a value derived from `side_effect_class`. `ToolSpec` carries `call_id`, `name`, `args`, `resource_scopes`, `requires_serial`, `is_write` only.
- `scripts/shared/tool_metadata.py` defines `SideEffectClass` as `read_only` / `local_write` / `external_write`. `scripts/mcp_servers/shell/shell_tools.py:59-60` declares `is_write: True` with `side_effect_class: "local_write"`, so a side-effecting tool is not a filesystem write.
- `scripts/agent/tool_policy.py:86-104` (`classify_operation_type()`) uses the declared `side_effect_class` as the decision input and treats the `tool_constants.py` sets as reference data only; it fails closed to `UNKNOWN` when no runtime registry is present.
- `RuntimeToolRegistry.__init__` takes `allowed_servers`, `unavailable_servers`, and `degraded_capabilities`; exclusions are decided once at construction (reasons `unavailable`, `disabled`, `posture`, `capability`) and membership never changes afterward. Only `apply_policy()` rebinds visibility. This confirms the memo's startup-exclusion claim.
- ADR-003 line 36 claims sole authority over Dynamic Health, approval state, and execution eligibility, contradicting its own Responsibility Boundaries (lines 94-95), where `McpServerHealthRegistry`/`ToolExecutor` own health and the approval subsystem owns approval. `config/adr_authority.toml` limits ADR-003 to RuntimeToolRegistry, tool ownership, and routing authority, so the Summary is the part that is out of alignment. Decision Detail #18 names the deleted `config/mcp_dedup.toml [retry_class]` key as history. The pending-amendment entries cited by the ADR (AAL-021, AAL-022, AAL-023) are in the Approval section and are labelled pending, so the memo's claim that pending text appears as approved normative text is not confirmed. No state/effect table exists in the ADR.
- `scripts/agent/llm_turn_runner.py` raises `RuntimeError` when `RuntimeToolRegistry` is absent ("no config-driven fallback"), which contradicts `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:106`.

## Problem
- Current documentation can be read as having two routing authorities, and `ToolRegistry` can be read as a runtime fallback.
- `ToolDefinition` documentation carries implementation-history text that does not define the current contract.
- ADR-003's Summary assigns owners that its Responsibility Boundaries assign elsewhere, and it mixes implementation history with the current decision.
- Static posture failure, registry exclusion, startup unavailability, and post-startup circuit state are described without an evaluation order or a state/effect distinction.
- `ToolSpec.is_write` is described as filesystem write/delete only, and the issue's wording assumes a derivation from `side_effect_class` that the code does not perform.
- Three documentation rows state facts that current code contradicts: routing ownership, a config fallback, and the input of `classify_operation_type()`.

## Reason for Change
A reader can take a wrong action from the current text, for example adding a static-registry fallback to routing or assuming a down server stays routable after startup. Routing authority is the foundation the health and dedup documentation refer to, so this Plan runs before them. The three code-contradicting doc rows are factual errors that must be corrected in the same pass.

## Implementation Intent
Reword only; preserve behavior, approved ADR invariants, front matter, the approved Approval Record, and generated guard blocks. State the four concepts separately with one owner each, state that `RuntimeToolRegistry` is the only runtime routing authority with no runtime fallback, describe `ToolRegistry` as a static ownership reference and drift-validation input, and add the state/effect table with the evaluation order. Remove history, deprecation, and future-cleanup commentary from the changed current sections. Where the issue's wording conflicts with current source, write the code-verified fact.

## Requirements
- `REQ-001`: In `scripts/shared/tool_registry.py`, describe the module as the reference seed for tool ownership and drift validation, not as a primary registry, and describe `get_server_for_tool()` as a static ownership lookup rather than a runtime route resolver.
- `REQ-002`: Remove dated history, deprecation, and future-cleanup commentary from `scripts/shared/tool_registry.py`; document `ToolDefinition` as exactly the fields that validation reads, with no speculative purpose for fields that have no consumer.
- `REQ-003`: In `scripts/shared/tool_spec.py`, describe `ToolSpec` as the per-call scheduler projection of a `RuntimeTool` entry; state that `is_write` is the producer-declared boolean carried unchanged, that it covers non-filesystem side effects, that `RuntimeTool` is the metadata authority, and that `ToolSpec` carries no retry policy, reconciliation policy, approval tier, or full tool definition.
- `REQ-004`: Rewrite ADR-003 around one decision with explicit owners, no comparison with earlier routing mechanisms, no dates or task names describing implementation evolution, no deleted configuration key except a current prohibition stated directly, and the existing Approval Record unchanged.
- `REQ-005`: Add one state/effect subsection to ADR-003 covering configured disablement, posture exclusion, discovery or startup unavailability, capability degradation, post-startup circuit state, and restart-required recovery, each stating registration, LLM visibility, routability, execution behavior, and restart requirement, plus the evaluation order for posture, registry construction, and startup abort.
- `REQ-006`: Align the shared-layer documentation with `REQ-001` to `REQ-005`, including the `ToolSpec` section and the `ToolRegistry` responsibility sentence.
- `REQ-007`: Correct `docs/22_mcp/mcp_01_system_overview.md` so that routing has one owner (`RuntimeToolRegistry` through `ToolRouteResolver`) and `ToolExecutor` is described as execution and health-registry ownership.
- `REQ-008`: Correct `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` so that it states the no-fallback behavior that `scripts/agent/llm_turn_runner.py` implements instead of a configuration fallback.
- `REQ-009`: Correct `docs/22_mcp/mcp_03_02_tool-registry.md` so that `classify_operation_type()` is described by its actual input (the declared `side_effect_class`, with the reference sets as reference data only) and the reserved-field sentence states the current contract without a future purpose.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 checks passed on 2026-12-02: `tools/check_workitem_structure.py`, `tools/audit_plan_target_paths.py`, `tools/check_plan_target_overlaps.py --plan`; every row is `Verified`).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/tool_registry.py` | Modify (docstring text only) | Module and class docstrings present the module as a primary registry and carry dated history; `ToolDefinition` docstring carries future-removal text and an unimplemented purpose | REQ-001, REQ-002; AC-001, AC-002 | `scripts/shared/tool_registry.py:5`, `:18`, `:14-15`, `:24`, `:49-58`, `:74`, `:254-259` (checked in Step 2) | `tests/shared/test_tool_registry.py`, `tests/shared/test_tool_registry_counts.py` | Verified |
| `scripts/shared/tool_spec.py` | Modify (docstring text only) | `is_write` is described as filesystem write/delete; the docstring does not state that the value is copied unchanged from `RuntimeTool` or that `ToolSpec` is a scheduler projection | REQ-003; AC-005 | `scripts/shared/tool_spec.py:14-26`, `scripts/shared/runtime_tool_registry.py:225-240`, `scripts/mcp_servers/shell/shell_tools.py:59-60` (checked in Step 2) | `tests/shared/test_tool_spec.py` | Verified |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify (Summary, Decision Detail #18, new state/effect subsection) | Summary claims authority over Dynamic Health and approval, contradicting Responsibility Boundaries and the authority model; Decision Detail #18 names a deleted config key as history; no state/effect table exists | REQ-004, REQ-005; AC-003, AC-004 | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md:36`, `:86`, `:88`, `:94-95`, `:333-337`; `config/adr_authority.toml:21` (checked in Step 2) | `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_adr_preservation.py`, `tests/tools/test_generate_adr_authority.py` | Verified |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify | `ToolSpec` section omits the scheduler-projection role and `RuntimeTool` as the metadata authority; `ToolDefinition` section describes fields as reserved for future use | REQ-003, REQ-006, REQ-009; AC-005, AC-006 | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:40`, `:66`, `:68` (checked in Step 2) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Modify | `ToolRegistry` is described as handling server resolution for tool names, which reads as runtime routing; the reserved-field sentence states a future purpose | REQ-001, REQ-006, REQ-009; AC-001, AC-006 | `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:35`, `:40` (checked in Step 2) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/22_mcp/mcp_01_system_overview.md` | Modify | The Major Components list attributes routing ownership to `ToolExecutor` while the next bullet states `RuntimeToolRegistry` is the sole routing authority | REQ-007; AC-007 | `docs/22_mcp/mcp_01_system_overview.md:118`, `:119-120` (checked in Step 2) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | States a fallback to `ctx.cfg.tool.tool_definitions` when no registry is available; the code raises `RuntimeError` and names no config-driven fallback | REQ-008; AC-008 | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:106`; `scripts/agent/llm_turn_runner.py` (`RuntimeError`, "no config-driven fallback") (checked in Step 2) | `tests/agent/test_llm_turn_runner.py` | Verified |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify | Describes `classify_operation_type()` as checking the reference sets first, and describes `description` / `input_schema` as reserved fields | REQ-009; AC-009 | `docs/22_mcp/mcp_03_02_tool-registry.md:21`, `:22`; `scripts/agent/tool_policy.py:86-104` (checked in Step 2) | `tests/agent/test_tool_policy.py`, `tests/shared/test_tool_registry.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/runtime_tool_registry.py` | Confirms construction-time exclusions, the reasons, and that membership never changes after construction; confirms `ToolSpec` is built from `RuntimeTool` fields | REQ-003, REQ-005 |
| `scripts/shared/runtime_tool.py` | Confirms `RuntimeTool` as the metadata authority and that `is_write` and `side_effect_class` are separate declared fields | REQ-003 |
| `scripts/shared/tool_metadata.py` | Defines `SideEffectClass` (`read_only` / `local_write` / `external_write`) | REQ-003 |
| `scripts/shared/resource_scope.py` | Confirms that `ToolSpec.resource_scopes` are resolved per call | REQ-003 |
| `scripts/shared/route_resolver.py` | Confirms `ToolRouteResolver` consults `RuntimeToolRegistry` only and raises `ValueError` | REQ-001, REQ-008 |
| `scripts/shared/tool_routing_validation.py` | Confirms the drift functions read only `name`, `server_key`, and the declared tier, and that no configuration map is an input | REQ-001, REQ-009 |
| `scripts/agent/tool_policy.py` | Confirms the decision input of `classify_operation_type()` and the fail-closed `UNKNOWN` case | REQ-009 |
| `scripts/agent/llm_turn_runner.py` | Confirms the no-fallback behavior that replaces the stale fallback claim | REQ-008 |
| `scripts/agent/services/mcp_tool_discovery.py` | Confirms that discovery builds the runtime registry once at startup | REQ-004, REQ-005 |
| `scripts/agent/startup_validation.py` | Confirms the startup-abort path and the drift-validation wiring | REQ-005 |
| `scripts/agent/services/routing_drift.py` | Confirms the drift functions' caller and that no configuration map feeds them | REQ-009 |
| `scripts/shared/mcp_health.py` | Confirms `McpServerHealthRegistry` as the circuit-state owner named by the ADR boundaries | REQ-004, REQ-005 |
| `scripts/mcp_servers/shell/shell_tools.py` | Shows a declared `is_write` with `local_write`, which is the case the current `is_write` wording omits | REQ-003 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Owns the startup-abort consequence restated by the ADR's posture row | REQ-005 |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Owns the removed-key and posture-contract boundaries referenced by the state/effect table | REQ-005 |
| `docs/10_adr/adr_01_index.md` | Generated authority graphs; must not be hand-edited, only regenerated after a model change | REQ-004 |
| `config/adr_authority.toml` | Defines ADR-003's authority limit that the rewritten Summary must stay inside | REQ-004 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Approval ledger entries AAL-021, AAL-022, AAL-023 cited by the ADR's pending bullets | REQ-004 |
| `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | Already states construction-time exclusions and `exclusion_reason()`; the state/effect table must not contradict it | REQ-005 |
| `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` | Already separates static visibility from dynamic health; the ADR wording must match it | REQ-005 |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Status-display rows that the state/effect table must stay consistent with | REQ-005 |
| `docs/40_shared/shared_01_overview.md` | Names the shared-layer doc that the corrected shared rows belong to | REQ-006 |
| `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | Generated from `registry/manifests/`; confirms the ownership facts the corrected MCP rows must not contradict | REQ-007 |
| `tests/shared/test_tool_registry_counts.py` | Pinned registry count test that must keep passing after the docstring change | REQ-002 |
| `tests/shared/test_route_resolver.py` | Confirms the no-fallback route resolution behavior | REQ-001, REQ-008 |

## Acceptance Criteria
- `AC-001` (REQ-001): no changed file describes `ToolRegistry` as a primary registry or as a runtime route resolver; `get_server_for_tool()` is described as a static ownership lookup.
- `AC-002` (REQ-002): no changed current section contains dated history, deprecation, future-removal, or zero-caller commentary.
- `AC-003` (REQ-004): ADR-003 states one decision; routing, Dynamic Health, approval, visibility, and execution eligibility each have one named owner, and the owners match `config/adr_authority.toml`'s limit for ADR-003.
- `AC-004` (REQ-005): the state/effect subsection states registration, LLM visibility, routability, execution behavior, and restart requirement for each of the six states, and states the posture, construction, and startup-abort order.
- `AC-005` (REQ-003): `ToolSpec.is_write` is not limited to filesystem writes, `ToolSpec` is described as the per-call scheduler projection, and `RuntimeTool` as the metadata authority.
- `AC-006` (REQ-006): the shared-layer rows describe the four concepts as separate and name one owner each.
- `AC-007` (REQ-007): `docs/22_mcp/mcp_01_system_overview.md` names one routing owner.
- `AC-008` (REQ-008): the MCP routing doc states the no-fallback behavior that `scripts/agent/llm_turn_runner.py` implements.
- `AC-009` (REQ-009): the MCP tool-registry doc states the declared `side_effect_class` as the input of `classify_operation_type()` and states the field contract without a future purpose.
- `AC-010` (all): `tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_adr_authority.py`, `tools/check_docs_consistency.py --domain shared --domain mcp`, `tools/check_docs_content_policy.py --strict`, `ruff`, and `mypy` pass on the changed files.

## Tests
No behavior change, so no new behavior test is required.

- `AC-002`, `AC-010`: `ruff` and `mypy` on `scripts/shared/tool_registry.py` and `scripts/shared/tool_spec.py`, because their docstrings change.
- `AC-001`, `AC-005`: impact-based test run of `tests/shared/test_tool_registry.py`, `tests/shared/test_tool_registry_counts.py`, `tests/shared/test_tool_spec.py`, `tests/shared/test_route_resolver.py`, `tests/agent/services/test_routing_drift.py`, `tests/agent/test_tool_policy.py`.
- `AC-003`, `AC-004`, `AC-006`, `AC-007`, `AC-008`, `AC-009`: the documentation checks listed in `AC-010`.
- Word search: `rg -n "primary registry|fallback|owns routing|reserved" scripts/shared/tool_registry.py scripts/shared/tool_spec.py docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md docs/40_shared/ docs/22_mcp/` must return no current-section occurrence in the changed rows.
- Diff coverage: record the current `diff-cover` baseline with `uv run diff-cover coverage.xml --compare-branch=master` before the change and keep the result at the threshold in `rules/toolchain.md` (90). The baseline recorded on 2026-12-02 is 0 covered diff lines because no change exists yet.

## Documentation Impact
Documentation must be updated; this Plan is the documentation change. Target docs are named through `docs/00_index.md`'s "Document References by Task" rows: the MCP server spec row, the Shared infra spec row, and the governance documentation-policy row for the ADR. Information to record: responsibility boundaries and owners, startup-versus-runtime availability, restart requirement, failure behavior, and the evaluation order. Any item that cannot be confirmed becomes a Needs Confirmation entry registered in the governance issue-and-uncertainty document per `rules/tool-gates.md`.

## Assumptions
- `skills/DESIGN.md` Output language: documentation text is English regardless of the chat language.
- A new `### State and Effect` subsection inside `## Decision` is allowed, because `tools/check_adr_structure.py` validates only the level-2 heading sequence (`_top_level_headings`).
- The Approval Record content is preserved verbatim; only the normative Summary and Decision Detail #18 wording change.
- `scripts/shared/tool_registry.py` (9967 B) and `scripts/shared/tool_spec.py` (1056 B) are below the 24576 B module size gate, so no baseline entry change is needed.
- No test asserts docstring content, so docstring changes cannot break a test; verified by searching the test files for the asserted phrases.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `ToolDefinition.description` and `input_schema` have a current supported purpose. | None: no construction site populates them and no code reads them. | Resolved as no current purpose. Field removal is filed as issue `tooldef001`; this Plan documents only the fields validation reads. | False |
| UNK-02 | Whether `ToolSpec.is_write` derives from `side_effect_class`, as the issue's Required Changes state. | None; the code contradicts the claim. | Resolved by the owner on 2026-12-02: the Plan states the code-verified fact that the value is copied unchanged from the producer-declared field, with `side_effect_class` as a separate declared classification. | False |
| UNK-03 | Whether the memo's claim that ADR-003 presents pending decisions as approved normative text holds. | None; the pending entries are in the Approval section and are labelled pending. | Recorded as not confirmed. The Plan does not move that text; the change report states the finding. | False |
| UNK-04 | Whether the stale deleted-config-key wording belongs to this Plan's authority-separation scope. | None; the rows exist and are listed in Out-of-Scope. | Resolved by the owner on 2026-12-02: out of scope, filed as issue `stalekeydocs001`. | False |
| UNK-05 | Whether `docs/10_adr/adr_01_index.md` needs regeneration after the Summary rewrite. | None expected: the graphs are generated from `config/adr_authority.toml`, which this Plan does not change. | Run `uv run python tools/check_adr_authority.py` and `uv run python tools/generate_adr_authority.py --check`; regenerate only if drift is reported. | False |
| UNK-06 | Whether the normative-keyword count in ADR-003's Decision section decreases when the history sentence is removed. | Counting against HEAD at the time of the edit. | If `tools/check_adr_preservation.py` reports a WARNING, add the required sentence-level mapping to the change report. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/tool_registry.py` | Modify | Low — docstring text only; 469 files reference the path (documentation and checks), no runtime consumer of the docstring | 1 | High (97% single author) | not applicable (rsynced) |
| `scripts/shared/tool_spec.py` | Modify | Low — docstring text only; 8 direct importers, 49 files reference the path | 0 | High (83% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify | High — 69 files reference the ADR; the authority model and the generated index graphs depend on it | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify | Medium — 31 files reference the path | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Modify | Medium — 41 files reference the path | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_01_system_overview.md` | Modify | Medium — 77 files reference the path | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | High — 230 files reference the path, the largest MCP reference surface in this Plan | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify | High — 151 files reference the path | 2 | High (100% single author) | not applicable (rsynced) |

## Design
Four concepts stay separate, each with one owner:

1. Static ownership reference — `ToolRegistry` in `scripts/shared/tool_registry.py`. It is the seed data for drift validation and documentation generation. Its only runtime-adjacent use is startup drift validation; `get_server_for_tool()` is a lookup of that seed, not a route decision.
2. Live runtime routing — `RuntimeToolRegistry`, built once by `McpToolDiscoveryService` from live `/v1/tools` discovery. Exclusions are decided at construction from `allowed_servers`, `unavailable_servers`, and `degraded_capabilities`, and membership never changes afterward; `apply_policy()` rebinds visibility only. There is no runtime fallback to the seed.
3. Producer-owned LLM schema — each server's `TOOL_LIST`; the seed registry is not the schema source.
4. Per-call scheduler projection — `ToolSpec`, built per approved call from a `RuntimeTool` entry. `RuntimeTool` is the metadata authority for retry policy, reconciliation policy, tier, and the full definition; `ToolSpec` carries the scheduler's inputs only.

Owners stated in ADR-003's Responsibility Boundaries and carried into the Summary: routing and discovered metadata to `RuntimeToolRegistry`; reachability and circuit state to `McpServerHealthRegistry` and `ToolExecutor`; per-call approval to `agent/tool_policy.py` and `agent/tool_approval.py`; execution eligibility to the policy and runtime gates. The Summary must stay inside `config/adr_authority.toml`'s limit for ADR-003.

Dependency graphing (Step 5): the two Python targets have no runtime consumer of their docstrings, so the only propagation path is the documentation consistency checks and the pre-commit gates. `scripts/shared/tool_registry.py` is imported by `scripts/agent/config_builders.py`, `scripts/agent/production_config_validator.py`, `scripts/agent/services/config_validators.py`, `scripts/shared/tool_routing_validation.py`, and `tests/agent/_config_test_defaults.py`; `scripts/shared/tool_spec.py` is imported by six agent modules and `scripts/shared/runtime_tool_registry.py`. No import contract change: `shared` remains a leaf layer.

Predicted fallout: no pinned count changes, no generated block is touched, `docs/10_adr/adr_01_index.md` is regenerated only by `tools/generate_adr_authority.py`, and `docs/22_mcp/mcp_01_tool_ownership_matrix.md` is not a target row here.

Validation quality baseline (2026-12-02, the two Python targets):

- `radon cc`: all functions and classes grade A; the highest complexity is 2 (`ToolRegistry.get_server_for_tool`).
- `vulture --min-confidence 80`: no findings on the two files.
- `bandit -c pyproject.toml`: no findings.
- `diff-cover` against `master`: 0 diff lines at the time of the baseline; the plan keeps the result at the `rules/toolchain.md` threshold of 90.
- `tools/check_docs_structure.py`: all checks pass before the change.

## Implementation steps
1. **Phase 1: Source docstrings**
   - [ ] Rewrite the module docstring and the `ToolRegistry` class docstring in `scripts/shared/tool_registry.py` as the reference seed for ownership and drift validation, remove the dated history sentences, and describe `get_server_for_tool()` as a static ownership lookup (REQ-001, REQ-002; `scripts/shared/tool_registry.py`)
   - [ ] Rewrite the `ToolDefinition` docstring to state only the fields with a current consumer and no speculative purpose (REQ-002; `scripts/shared/tool_registry.py`)
   - [ ] Rewrite the `ToolSpec` docstring in `scripts/shared/tool_spec.py` as the per-call scheduler projection, with `is_write` as the producer-declared boolean carried unchanged from `RuntimeTool` (REQ-003; `scripts/shared/tool_spec.py`)
2. **Phase 2: ADR-003**
   - [ ] Rewrite the Summary so the owners match the Responsibility Boundaries and the authority limit in `config/adr_authority.toml` (REQ-004; `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`)
   - [ ] Restate Decision Detail #18 as a current prohibition without naming the deleted key as history (REQ-004; `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`)
   - [ ] Add the `### State and Effect` subsection and the posture, construction, and startup-abort order, including the restart-versus-dynamic-recovery statements (REQ-005; `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`)
3. **Phase 3: Shared-layer documentation**
   - [ ] Update the `ToolSpec` and `ToolDefinition` sections so the four concepts and their owners are stated, with no reserved-for-future wording (REQ-003, REQ-006, REQ-009; `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`)
   - [ ] Update the `ToolRegistry` section so server resolution is described as a static ownership lookup and the field sentence states the current contract (REQ-001, REQ-006, REQ-009; `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`)
4. **Phase 4: MCP documentation**
   - [ ] Correct the routing-ownership bullet so `ToolExecutor` owns execution and the health registry while routing has one owner (REQ-007; `docs/22_mcp/mcp_01_system_overview.md`)
   - [ ] Correct the tool-resolution paragraph to state the no-fallback behavior implemented in `scripts/agent/llm_turn_runner.py` (REQ-008; `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`)
   - [ ] Correct `classify_operation_type()`'s described input and the reserved-field sentence (REQ-009; `docs/22_mcp/mcp_03_02_tool-registry.md`)
5. **Phase 5: Verification**
   - [ ] Run `ruff` and `mypy` on the two Python targets, the documentation checks in `AC-010`, and the impact-based test run in Tests (all requirements; `scripts/shared/tool_registry.py`, `scripts/shared/tool_spec.py`)
   - [ ] Confirm the deployed copies are current: `docs/` and `scripts/` are rsynced by `deploy/deploy.sh`, so run the deployment validation check for the changed files before the change is considered complete (all requirements; `deploy/deploy.sh`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/tool_registry.py` | Static checks on changed docstrings plus impact-based tests | `uv run ruff check scripts/shared/tool_registry.py`, `uv run mypy scripts/shared/tool_registry.py`, `uv run pytest tests/shared/test_tool_registry.py tests/shared/test_tool_registry_counts.py` | No findings; tests pass unchanged |
| `scripts/shared/tool_spec.py` | Static checks on changed docstrings plus impact-based tests | `uv run ruff check scripts/shared/tool_spec.py`, `uv run mypy scripts/shared/tool_spec.py`, `uv run pytest tests/shared/test_tool_spec.py` | No findings; tests pass unchanged |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Structure, preservation, and authority checks against HEAD | `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_preservation.py`, `uv run python tools/check_adr_authority.py` | Pass; a Decision-section wording change or a normative-keyword count decrease is reported as a WARNING and answered by a sentence-level mapping in the change report |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Docs consistency and content-policy checks | `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_structure.py` | Pass with no warning |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Docs consistency and content-policy checks | `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_content_policy.py --strict` | Pass with no warning |
| `docs/22_mcp/mcp_01_system_overview.md` | Docs consistency and content-policy checks | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass with no warning |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Docs consistency and content-policy checks | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass with no warning |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Docs consistency and content-policy checks | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass with no warning |
| Changed work item files | Work item structure and traceability | `uv run python tools/check_workitem_structure.py --file plans/20261202-001250_routedocs001_tool-routing-authority-docs.md`, `uv run python tools/check_workitem_traceability.py --active-only` | No findings for this Plan or the two follow-up issues |
| All changed files | Full gate sequence | `uv run python tools/run_validation_gates.py --full` | Pass |

## Risks
- **Risk**: removing the history sentence from Decision Detail #18 or rewording the Summary can decrease a normative-keyword count in the Decision section, which `tools/check_adr_preservation.py` reports as a WARNING requiring a sentence-level mapping. → **Mitigation**: keep one normative statement per rule, map each changed sentence against HEAD in the change report, and do not change invariant IDs or the Approval Record.
- **Risk**: the field contract is documented as name and `server_key` only, while the fields remain in the dataclass until issue `tooldef001` is executed, so the two documents can be read as inconsistent. → **Mitigation**: state the current contract as what validation reads, and record the pending removal in the follow-up issue rather than in the changed sections.
- **Risk**: `scripts/shared/tool_registry.py`'s `ToolRegistry` class docstring says "Single source of truth for tool ownership", which several documentation checks and tests cite as evidence; rewording it changes citation text without changing behavior. → **Mitigation**: keep the ownership-fact sentence, replace only the "primary registry" and route-resolver framing, and re-run `tools/check_docs_consistency.py`.
- **Risk**: the ADR state/effect table can contradict `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` or `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, which already state the construction-time exclusions correctly. → **Mitigation**: write the table from the code-verified reasons (`unavailable`, `disabled`, `posture`, `capability`) and check the two docs for drift rather than editing them.
- **Risk**: `docs/10_adr/adr_01_index.md` and `docs/22_mcp/mcp_01_tool_ownership_matrix.md` are generated; a hand edit would fail the drift gates. → **Mitigation**: do not edit them; regenerate only when a generator check reports drift.
- **Risk**: the stale deleted-config-key rows overlap two target rows in this Plan. → **Mitigation**: keep those rows out of this Plan's scope and run the follow-up documentation issue after this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: source docstrings (`scripts/shared/tool_registry.py`, `scripts/shared/tool_spec.py`) | Completed | — | 20261202-172426 | Procedures 20261202-153418_01/_02 executed; Files: scripts/shared/tool_registry.py, scripts/shared/tool_spec.py (docstring text only). Field comments at :65/:68 were added to row 1 scope by the Step 3a finding; the em-dash separator required by tools/check_docstrings.py made one grandfathered baseline entry stale and it was removed. Word search clean; mypy/ruff clean. |
| 2 | Phase 2: ADR-003 rewrite | Completed | — | 20261202-172426 | Procedure 20261202-153418_03 executed. Files: docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md (Summary paragraph 2, Decision Detail #18, new ### State and Effect subsection); Approval Record byte-identical to HEAD; docs/10_adr/adr_01_index.md not hand-edited (generate_adr_authority --check: no drift). Size finding: 31804 B at HEAD against the 32768 B limit, so the table could not fit; compacted to 33418 B and the per-file ceiling recorded in tools/_docs_size_exceptions.py with owner approval. |
| 3 | Phase 3: shared-layer documentation | Completed | — | 20261202-172426 | Procedures _04/_05 executed. Files: docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md (sections 7a, 7e), docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md (section 4a :35, :37). Step 3a finding: the per-call ToolSpec build is in agent/tool_preparation.py via RuntimeToolRegistry.tool_spec_for_call(), not agent/tool_runner.py; the Plan citation :40 for row 5 resolves to a blank line, the field sentence is at :37. Four-concept owners sentence added to satisfy AC-006. |
| 4 | Phase 4: MCP documentation | Completed | — | 20261202-172426 | Procedures _06/_07/_08 executed. Files: docs/22_mcp/mcp_01_system_overview.md (:118), docs/22_mcp/mcp_03_01_dispatch-and-routing.md (:106), docs/22_mcp/mcp_03_02_tool-registry.md (:21). Out-of-scope rows left untouched: the stale deleted-key wording at mcp_03_01:158 and mcp_03_02:59-61 (stalekeydocs001), and the generated mcp_01_tool_ownership_matrix.md. Observation: mcp_03_01:162 states classify_operation_type() checks the reference sets first, which contradicts scripts/agent/tool_policy.py:86-104; not in this Plan scope, reported to the user. |
| 5 | Phase 5: verification and deployment check | Completed | — | 20261202-172426 | End-of-batch run once for the batch: full suite 17375 passed, 4 skipped, 1 failed (pre-existing, environment-caused: tests/tools/test_inprocess_checks.py globs plans/*.md and plans/ has only plans/done at HEAD), coverage TOTAL 96%, diff-cover 100% against threshold 90; ruff and mypy clean on the two Python targets; the AC-010 documentation checks pass; word search returns no occurrence in the changed rows; targeted runs: 16 + 4 + 47 + 280 passed. Deployment check: the eight changed files differ from their /opt/llm copies because the change is not deployed yet; deploy was not performed (runs only on user request after push; no scripts/ file added, removed, or renamed). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| `tooldef001` | 1 | Issue (code cleanup, out of this Plan's scope) | Open | N/A | N/A |
| `stalekeydocs001` | 3 | Issue (documentation, out of this Plan's scope) | Open | N/A | N/A |
| implementations/20261202-153418_01_scripts_shared_tool_registry.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261202-153418_02_scripts_shared_tool_spec.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261202-153418_03_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-153418_04_docs_40_shared_shared_02_02_types_and_protocols-tool-and-execution-dto.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-153418_05_docs_40_shared_shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-153418_06_docs_22_mcp_mcp_01_system_overview.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261202-153418_07_docs_22_mcp_mcp_03_01_dispatch-and-routing.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261202-153418_08_docs_22_mcp_mcp_03_02_tool-registry.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-001250
- **Evidence revision**: `f294ecd31ab3c277c58954b2f61ad34e70dbdf8d` — the HEAD at which the evidence was verified (`tools/check_evidence_freshness.py record`)
- **Related target files**: `scripts/shared/tool_registry.py`, `scripts/shared/tool_spec.py`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`, `docs/22_mcp/mcp_01_system_overview.md`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/22_mcp/mcp_03_02_tool-registry.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, first bullet; `scripts/shared/tool_registry.py:5`, `:18`, `:24` | `scripts/shared/tool_registry.py` | Phase 1 | AC-001 | `tests/shared/test_tool_registry.py` | Confirmed by repository evidence |
| REQ-001 | `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:35` | `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Phase 3 | AC-001, AC-006 | `tools/check_docs_consistency.py --domain shared` | Confirmed by repository evidence |
| REQ-002 | Problem, second bullet; `scripts/shared/tool_registry.py:14-15`, `:49-58` | `scripts/shared/tool_registry.py` | Phase 1 | AC-002 | `tests/shared/test_tool_registry_counts.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes, fifth bullet; `scripts/shared/tool_spec.py:25`, `scripts/shared/runtime_tool_registry.py:225-240` | `scripts/shared/tool_spec.py` | Phase 1 | AC-005 | `tests/shared/test_tool_spec.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes, fifth bullet; `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:40` | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Phase 3 | AC-005, AC-006 | `tools/check_docs_consistency.py --domain shared` | Confirmed by repository evidence |
| REQ-004 | Required Changes, fourth bullet; `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md:36`, `:88`, `config/adr_authority.toml:21` | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Phase 2 | AC-003 | `tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_adr_authority.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes, fourth and fifth bullets; `scripts/shared/runtime_tool_registry.py` construction exclusions | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Phase 2 | AC-004 | `tools/check_adr_structure.py` | Confirmed by repository evidence |
| REQ-006 | Implementation Intent; `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:66-68` | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Phase 3 | AC-006 | `tools/check_docs_content_policy.py --strict` | Confirmed by repository evidence |
| REQ-007 | Verified defect; `docs/22_mcp/mcp_01_system_overview.md:118-120` | `docs/22_mcp/mcp_01_system_overview.md` | Phase 4 | AC-007 | `tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-008 | Verified defect; `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:106` against `scripts/agent/llm_turn_runner.py` | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Phase 4 | AC-008 | `tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-009 | Verified defect; `docs/22_mcp/mcp_03_02_tool-registry.md:21-22` against `scripts/agent/tool_policy.py:86-104` | `docs/22_mcp/mcp_03_02_tool-registry.md` | Phase 4 | AC-009 | `tools/check_docs_consistency.py --domain mcp` | Confirmed by repository evidence |
| REQ-009 | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:66` | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Phase 3 | AC-009 | `tools/check_docs_content_policy.py --strict` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-153418 -->
