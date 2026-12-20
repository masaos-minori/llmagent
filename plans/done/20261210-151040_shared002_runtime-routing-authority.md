## Goal
- Give the shared routing drift checks a typed three-state verification outcome so a check that did not run is reported as skipped with a reason instead of as an empty, successful result, keep the static registry as the drift-reference input and `RuntimeToolRegistry` as the single routing authority, and state the closed metadata vocabulary and the `ToolSpec` scheduling projection as boundaries that point to code for field-level detail.

## Priority
High

## Scope
- **In-Scope**: the typed verification outcome in `scripts/shared/tool_routing_validation.py` added beside the existing functions; the vocabulary-dimension statement in `scripts/shared/tool_metadata.py`; the reference-data consumer statement in `scripts/shared/tool_constants.py`; the routing-authority and shape-inspection statements in `scripts/shared/runtime_tool_registry.py` and `scripts/shared/tool_registry.py`; the typed-outcome tests in `tests/shared/test_tool_routing_validation.py`; the owned shared DTO documentation page.
- **Out-of-Scope**: the agent-layer callers of the drift functions (handoff only); `scripts/agent/startup_validation.py`; changing which startup findings are fatal; changing an approved ADR decision; adding a routing fallback to the static registry; the `SecurityCheckStatus` contract consumed by the health and posture documents; removing `RuntimeToolRegistry.tool_spec_map()` without an owner decision; documentation guide, overview, aggregate and cross-document cleanup.
- **Dependencies**: one ordering dependency from the source memo; no shared target file with it.
  - **Depends on**: `issues/done/20261204-102136_shared001_config-isolation-secret-safety.md` | phase all | the memo's consolidated execution order puts the settled configuration boundary and the safe error contract first; the two issues share no target file, so the order is an ordering decision, not a technical prerequisite. The dependency is satisfied: that Plan is Frozen.
  - Blocks the concurrency, health and error-contract issue, which reads `scripts/shared/runtime_tool_registry.py` as evidence, and the shared documentation-cleanup issue. Record as ordering only; nothing here waits on them.

## Background
Evidence labels follow `skills/DESIGN.md` Evidence labels. Claims were re-checked against current source at the recorded `Evidence revision`.

- `Explicit in code`: `validate_routing_against_live()` returns `{}` when `live_tool_lists` is `None` (`scripts/shared/tool_routing_validation.py:35-36`), and `check_tool_safety_tiers()` and `check_unknown_tool_safety_tiers()` return `[]` when the runtime registry is missing or empty (`scripts/shared/tool_routing_validation.py:63-64`, `scripts/shared/tool_routing_validation.py:85-86`). The same empty value therefore means both "nothing compared" and "nothing found".
- `Verified by test`: `tests/shared/test_tool_registry.py:71-72` pins `{}` for a `None` input, and `tests/shared/test_tool_safety_tiers.py:53-58` pins empty lists for a missing or empty registry, so the current shape is pinned as intended and must keep passing.
- `Explicit in code`: `StartupCheckStatus` already has `OK`, `WARNING`, `FATAL` and `SKIPPED` (`scripts/agent/shared/health_models.py:77-83`), while the shared functions return plain containers that cannot express a skipped state.
- `Explicit in code`: `scripts/agent/services/tool_validation.py:154-162` returns a bare `HealthCheckResult()` and logs at INFO when no server responds, so the caller cannot tell a skipped ownership check from a passed one.
- `Explicit in code`: `scripts/shared/route_resolver.py` consults `RuntimeToolRegistry` only and states that `ToolRegistry` is no longer consulted, so the no-fallback constraint of ADR-003 already holds in code.
- `Explicit in code`: `scripts/shared/tool_metadata.py` declares one `Literal` alias plus one `frozenset` per vocabulary dimension, but `RETRY_POLICY_RETRYABLE_VALUES` is a derived classification subset of the retry dimension rather than a value set, so the module's own statement is narrower than its contents.
- `Explicit in code`: `scripts/agent/tool_policy.py:93-105` sub-classifies a declared side-effect class with the `scripts/shared/tool_constants.py` membership sets, while that module's docstring states that no runtime decision reads them; the consumer statement is the conflict recorded in `UNK-05`.
- `Not confirmed`: no generated reference restates the metadata vocabulary. The generated blocks are the MCP server-port table, the DB path table and the agent/memory/eventbus API reference tables, and `uv run python tools/generate_reference_table.py --check` reports no drift; the shared DTO page contains no vocabulary table. Prose field lists for `ToolSpec` exist only in `docs/22_mcp/mcp_03_02_tool-registry.md:75` and `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:131`, which this Plan does not own.
- `Explicit in code`: `RuntimeToolRegistry.tool_spec_map()` has no caller under `scripts/` (`scripts/shared/runtime_tool_registry.py:242`); its two test references are `tests/shared/test_runtime_tool_registry.py:95` and `tests/shared/test_tool_routing_validation.py:96`. Its documented role is shape inspection, and the sibling `diagnostics()` method does have production callers (`scripts/agent/commands/cmd_mcp.py:286`, `scripts/agent/commands/registry.py:104`).

Original requirements `SHARED-H03`, `SHARED-M04`, `SHARED-M05` are carried below as `REQ-001`..`REQ-011`.

## Problem
- A drift or ownership check that did not run returns the same empty container as a check that found nothing, so a caller, an operator reading the startup report, or a later reader can take a skipped safety-tier check for a verified one; startup validation is a safety-integrity gate.
- The shared vocabulary module states a rule its own contents do not hold, and the reference-data module states that nothing reads its sets while a policy function uses them for sub-classification.
- The owned documentation page carries a field-level list that code owns, and the routing and scheduling boundaries are stated in prose that no test covers.
- One public registry method has no production caller, and whether it is a compatibility entry point or an intended diagnostics API is not established.

## Reason for Change
The empty-result ambiguity is in the startup gate, so a skipped check must be made visible before later tool-routing work builds on the current shape. This is the second issue in the consolidated execution order.

## Implementation Intent
Add the typed outcome beside the existing functions rather than changing them, because three agent-layer callers and three test files depend on the current return shapes and those files are outside this Plan's ownership. Keep the outcome inside `shared` and let the agent startup vocabulary consume it at the call site through a recorded handoff. Make the outcome states closed and construction-checked: a skipped result must name its reason, and a passed result must mean the comparison actually ran. State boundaries and invariants in code docstrings and in the owned document, and replace a field-level list with a pointer to the file that owns it. Report any implementation-versus-design conflict separately instead of resolving it silently.

## Requirements
- `REQ-001`: The shared routing checks expose one typed verification outcome with three states, and a check that did not run is reported as skipped, never as passed.
- `REQ-002`: The outcome is added additively: `validate_routing_against_live()`, `check_tool_safety_tiers()` and `check_unknown_tool_safety_tiers()` keep their signatures and return shapes until their owners migrate.
- `REQ-003`: The outcome carries a closed status vocabulary, a closed reason set for the skipped state, and the findings of a failed check; it names the check, never a supplied value.
- `REQ-004`: The agent startup status vocabulary consumes the outcome at the call site without changing which findings are fatal; `shared` keeps no import edge to `agent`, and the existing `SKIPPED` status needs no new member.
- `REQ-005`: Routing keeps one authority (`RuntimeToolRegistry`), no fallback to the static registry exists, and the static registry keeps its drift-reference role.
- `REQ-006`: The metadata vocabulary module states one value set per dimension and names a derived classification set as derived, so the rule matches the contents.
- `REQ-007`: The reference-data module states its consumer role as it actually is: membership is an operation-type sub-classification input, while the declared field remains the authority and the sets decide no class by themselves.
- `REQ-008`: A compatibility entry point is removed only with a recorded caller search, test review and security review; `RuntimeToolRegistry.tool_spec_map()` is retained and its contractual role stated.
- `REQ-009`: `ToolSpec` stays a scheduling-only projection; the owned documentation keeps the routing/scheduling boundary and the invariants and points to code for field-level detail.
- `REQ-010`: Tests cover the three exits for each check, keep the existing `None` pin unchanged, and assert the typed outcome separately.
- `REQ-011`: Conflicts with approved ADRs, with code, and with the issue's own statements are reported, not resolved silently, and no generated block is hand-edited.

## Implementation Target Files
**Freeze status**: Frozen (issue-to-plan Step 8 Implementation Target Files Validation passed at `uv run python tools/finalize_plan.py --stage pre-freeze`; every row `Verified`, 20261210).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/tool_routing_validation.py` | modify | Add the typed verification outcome and typed entry points beside the existing functions; keep the existing return shapes | `REQ-001`, `REQ-002`, `REQ-003`; AC-01, AC-02, AC-03 | `scripts/shared/tool_routing_validation.py:35-36`, `scripts/shared/tool_routing_validation.py:63-64`, `scripts/shared/tool_routing_validation.py:85-86` | `tests/shared/test_tool_routing_validation.py` | Verified |
| `scripts/shared/tool_metadata.py` | modify | State the dimension rule as it holds: one value set per dimension plus derived classification sets; state that a check outcome is not tool-declaration vocabulary | `REQ-003`, `REQ-006`; AC-05 | `scripts/shared/tool_metadata.py:3-15`, `scripts/shared/tool_metadata.py:44-49` | `tests/shared/test_tool_metadata.py` | Verified |
| `scripts/shared/tool_constants.py` | modify | Reword the per-consumer status so membership-based operation-type sub-classification is named as the consumer role while the declared field remains the authority | `REQ-007`; AC-06 | `scripts/shared/tool_constants.py:6-24`; `scripts/agent/tool_policy.py:93-105`; `docs/22_mcp/mcp_03_02_tool-registry.md:21` | `tests/shared/test_tool_constants.py` | Verified |
| `scripts/shared/runtime_tool_registry.py` | modify | State the routing-authority boundary and the contractual shape-inspection role of `tool_spec_map()`; remove nothing | `REQ-005`, `REQ-008`; AC-04, AC-07 | `scripts/shared/runtime_tool_registry.py:5-9`, `scripts/shared/runtime_tool_registry.py:242-251`; `scripts/shared/route_resolver.py:5-11` | `tests/shared/test_tool_routing_validation.py` | Verified |
| `scripts/shared/tool_registry.py` | modify | Point the drift-detection statement at the typed outcome so an empty container is not read as a verified check | `REQ-001`, `REQ-005`; AC-01, AC-04 | `scripts/shared/tool_registry.py:3-14`, `scripts/shared/tool_registry.py:31-34` | `tests/shared/test_tool_registry.py` | Verified |
| `tests/shared/test_tool_routing_validation.py` | modify | Add the three exits for each typed entry point: no discovery or live data, an empty but valid registry, and a mismatch | `REQ-010`; AC-01, AC-08 | `tests/shared/test_tool_routing_validation.py:23-56` | `tests/shared/test_tool_routing_validation.py` | Verified |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | modify | Replace the `ToolSpec` field-level list with a pointer to its owner, keep the routing and scheduling boundary, add the verification-outcome caution, and update the canonical ownership links | `REQ-009`, `REQ-011`; AC-09, AC-10 | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:38-40`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:52-58` | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain shared` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Single routing authority, no fallback, and the static registry's drift-reference role; read, never edited | `REQ-005`, `REQ-011` |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Fail-closed safety-tier policy at startup; a skipped check must not relax a fatal finding | `REQ-004`, `REQ-011` |
| `scripts/agent/shared/health_models.py` | The existing startup status vocabulary the outcome is mapped onto at the call site | `REQ-004` |
| `scripts/agent/startup_validation.py` | The pre-discovery stage that reports nothing until tools exist; read-only here, change by handoff | `REQ-004` |
| `scripts/agent/services/routing_drift.py` | Consumes `check_tool_safety_tiers()` as a plain list | `REQ-002` |
| `scripts/agent/services/tool_validation.py` | Consumes the drift dict and reports a skipped ownership check as an empty result | `REQ-001`, `REQ-002` |
| `scripts/agent/services/mcp_tool_discovery.py` | Consumes the drift dict at startup discovery | `REQ-002` |
| `scripts/agent/tool_policy.py` | The consumer that uses reference-set membership for operation-type sub-classification | `REQ-007` |
| `scripts/shared/route_resolver.py` | Confirms no routing fallback to the static registry | `REQ-005` |
| `scripts/shared/runtime_tool.py` | Metadata authority boundary and the intentional safety-tier duplication | `REQ-006`, `UNK-03` |
| `scripts/shared/tool_spec.py` | Field-level owner for the scheduling projection; its fields have consumers, so nothing is removed | `REQ-009` |
| `scripts/shared/resource_scope.py` | `validate_tool_schema_v2()` reads the vocabulary from `scripts/shared/tool_metadata.py` and cannot drift | `REQ-006` |
| `scripts/shared/security/result_dto.py` | The existing shared pattern for a construction-checked closed-vocabulary result; read for shape, not modified | `REQ-003`, `UNK-01` |
| `scripts/shared/tool_registry.py` and `scripts/shared/tool_constants.py` consumer statements in `docs/22_mcp/mcp_03_02_tool-registry.md` | The MCP-owned description of the same boundaries; read to keep the shared page consistent | `REQ-007`, `UNK-03` |
| `tests/shared/test_tool_registry.py` | Pins the `None` result; must keep passing unchanged | `REQ-002`, `REQ-010` |
| `tests/shared/test_tool_safety_tiers.py` | Pins the empty-list results for a missing or empty registry; must keep passing unchanged | `REQ-002`, `REQ-010` |
| `tests/shared/test_tool_metadata.py` | The existing closed-vocabulary contract test; read to decide whether a guard is already covered | `REQ-006`, `UNK-03` |
| `tests/agent/test_safety_tier_single_source.py` | The single-source safety-tier test; it agrees consumers with declarations but does not compare the two vocabulary definitions | `UNK-03` |
| `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Exercises the drift dict directly; pins the current shape | `REQ-002` |
| `tests/agent/test_repl_health.py` | Patches the tool-validation call; pins the current shape | `REQ-002` |
| `docs/00_index.md` | "Document References by Task" mapping for the documentation row | `REQ-009` |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | States the current empty-container behavior for the retained functions; read, no change needed | `REQ-001`, `UNK-04` |
| `rules/toolchain.md` | Validation sequence, module-size gate, and the `diff-cover` baseline | `REQ-010`, `REQ-011` |
| `rules/skill-runtime.md` | Change-impact table schema and Output language for the documentation row | `REQ-009` |
| `skills/DESIGN.md` | Docs content policy and "Avoid implementation-reference duplication" | `REQ-009`, `REQ-011` |

## Acceptance Criteria
- AC-01 (`REQ-001`): each typed entry point reports passed, skipped with a reason, or failed with findings, and the tests show that no discovery, no live data, and an empty registry each report skipped rather than passed.
- AC-02 (`REQ-002`): the existing functions and the existing assertions in `tests/shared/test_tool_registry.py` and `tests/shared/test_tool_safety_tiers.py` pass unchanged.
- AC-03 (`REQ-003`): the outcome is constructed checked: a skipped state without a reason and a passed state that did not run are rejected at construction, and no message carries a supplied value.
- AC-04 (`REQ-005`): no code path routes through the static registry, and the drift, ownership and safety-tier reports still produce the same findings as before.
- AC-05 (`REQ-006`): the vocabulary module's stated rule matches its contents, and the existing contract test still passes.
- AC-06 (`REQ-007`): the reference-data statement names operation-type sub-classification as the consumer role and still states that the sets decide no class by themselves.
- AC-07 (`REQ-008`): the caller inventory for `tool_spec_map()` is recorded, the method is retained, and its role is stated in the module.
- AC-08 (`REQ-010`): the new tests pass and the full suite shows no regression.
- AC-09 (`REQ-009`): the owned documentation page carries no field-level list that code owns and keeps the routing and scheduling boundaries.
- AC-10 (`REQ-011`): the documentation gates, the import-layer check and `uv run python tools/generate_reference_table.py --check` pass, and each reported conflict is recorded separately rather than resolved by a code change.

## Tests
- `REQ-001`, `REQ-003`, `REQ-010`: `tests/shared/test_tool_routing_validation.py` — three exits per typed entry point: no discovery or live data, an empty but valid registry, and each mismatch kind; plus the construction guards for a skipped state without a reason.
- `REQ-002`: `tests/shared/test_tool_registry.py` and `tests/shared/test_tool_safety_tiers.py` run unchanged as regression pins for the retained shapes.
- `REQ-006`: `tests/shared/test_tool_metadata.py` keeps its closed-set and no-agent-import assertions; the safety-tier parity guard is a handoff, not a change in this Plan (`UNK-03`).
- Consumer scan: `tools/scan_change_consumers.py` (testmon used, `.testmondata` 0.7 days old) names `tests/agent/test_repl_health.py` and `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` as consumers of the retained shape; the full suite is run before finishing, per `rules/toolchain.md`, so the targeted set alone is not sufficient.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts/ -c pyproject.toml`, the module-size and architecture checks from `rules/toolchain.md`, and `uv run python tools/run_validation_gates.py` for the documentation change; report exact results and any blocked check.

## Documentation Impact
Target doc named through `docs/00_index.md` "Document References by Task" → Shared infra spec row and the `ToolSpec / tool_spec.py` row: `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` is the shared page this issue owns. Driven by `REQ-009`: the routing versus scheduling authority boundary, the verification-outcome meaning (passed, skipped, failed) as an operational caution, and a pointer to code for field-level detail. No history, no REQ-style identifiers, no implementation-location mapping, no class or signature index, no file tree and no port numbers (`skills/DESIGN.md` Docs content policy). `Needs confirmation` items stay registered in the governance ledger rather than in the design text. The MCP-owned pages that restate the `ToolSpec` field list are a handoff, not an edit target here.

## Assumptions
- No external consumer parses the drift functions' return values beyond the recorded test pins; the outcome is additive, so callers keep working.
- `scripts/shared/runtime_tool.py` and `scripts/shared/tool_spec.py` need no change: verification found their boundary statements already correct and every `ToolSpec` field consumed by `scripts/agent/tool_scheduler.py` and `scripts/agent/tool_run_recorder.py`, so they moved from the issue's target list to `Reference Files`.
- The issue lists three test files as evidence-only while its Testing Expectations require unit tests in `tests/shared/`; this Plan resolves that tension by adding exactly one test row, `tests/shared/test_tool_routing_validation.py`, and keeping the existing pins unchanged.
- `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:48` stays correct for the retained functions, so it is not edited here (`UNK-04`).
- No active plan targets these files; `uv run python tools/check_plan_target_overlaps.py` reports no findings at the current HEAD.
- **Step 3a citation verification (20261211).** `uv run python tools/check_plan_citations.py` resolves every cited `path:LINE` in this Plan (exit 0). Four cited files changed since the recorded `Evidence revision` (`bab45b67c50c442424f50d8f8e2f1501fe5f74e5`): `scripts/agent/startup_validation.py`, `scripts/db/episodic_retention.py`, `tools/TOOL_DESCRIPTIONS.md`, and `tools/generate_reference_table.py`. No target file changed. Re-verification at the current HEAD: the recorded claim about the pre-discovery drift stage still holds (`scripts/agent/startup_validation.py:219-224` — the live registry is empty there, so the stage reports nothing until tools exist; the added change is a separate embedding-dimension stage); `uv run python tools/generate_reference_table.py --check` still reports no drift; and `uv run bandit -r scripts/ -c pyproject.toml` now reports 44 low and 0 medium findings, because the four medium `B608` findings the Plan recorded in `scripts/db/episodic_retention.py` are gone after that file changed. The `Validation plan` expectation that bandit stays at the recorded baseline (44 low, 4 medium outside these files) is read as a ceiling, so 44 low and 0 medium satisfies it, and no target file is involved. The earlier statement that `check_plan_target_overlaps.py` reported a `tools/TOOL_DESCRIPTIONS.md` overlap between two other plans is no longer true: no active Plan targets that file, and the tool reports no findings.
- Module size: the largest target is `scripts/shared/runtime_tool_registry.py` at 16523 B, under the 32768 B gate, so no split row is needed.
- Tool inventory, skill size ceilings and pinned counts are unchanged; `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD, and the target documentation page has no generated block.
- The documentation size gate reports one existing finding for `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, outside this Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the typed outcome is a new shared type, an extension of the existing `SecurityCheckStatus`, or a `StartupCheckStatus.SKIPPED` mapping at the call site only | None remains: `shared` cannot import `agent` (the import-layer contract, `uv run lint-imports` reports the contract kept), so a shared type cannot reuse `StartupCheckStatus`; `SecurityCheckStatus` is the Security Validation domain vocabulary published through the health contract and has no `SKIPPED` member | Resolved by evidence. Recommended option: a construction-checked outcome type inside `scripts/shared/tool_routing_validation.py` with a closed status and reason set, mirroring the existing pattern in `scripts/shared/security/result_dto.py`, and a call-site mapping recorded as a handoff; do not add a member to the health contract | False |
| UNK-02 | Whether `RuntimeToolRegistry.tool_spec_map()` is a compatibility-only entry point or intended diagnostics API | No production caller under `scripts/`; no operator tooling reads it; its documented role is shape inspection | Recommended option: retain it and state its role, because it has a documented contractual role and two test pins while its sibling `diagnostics()` has production callers; removal needs an owner decision, and the required caller, test and security review is recorded in `Design` | False |
| UNK-03 | Whether any generated reference restates the closed metadata vocabulary | None remains: the generated blocks are the MCP port table, the DB path table and the agent/memory/eventbus API tables; `check_docs_content_policy.py` reports no finding and the shared docs contain no vocabulary table. The residual gap is the intentional safety-tier duplication between `scripts/shared/runtime_tool.py` and `scripts/agent/tool_policy.py:78` | Recommended option: do not add a generated-reference drift test, because the condition is vacuous; report the parity gap and hand the guard to the tool-policy owner, since the comparing test file is outside this Plan's ownership | False |
| UNK-04 | Whether the shared page that states the current empty-container behavior must change | None remains: `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:48` describes the retained functions, which keep their behavior | Recommended option: leave it unchanged and keep the operational caution in the owned page; add a cross-link only if the shared-page owner decides the caution belongs there | False |
| UNK-05 | `scripts/shared/tool_constants.py` states that no runtime decision reads its sets, while `scripts/agent/tool_policy.py:93-105` uses membership for operation-type sub-classification | None remains; both statements are in the repository. Only the intent of the sub-classification is a design question: whether membership is a decision input or a reporting aid | Reported as an implementation-versus-design conflict per `REQ-011`. Recommended option: reword the shared module to name membership as the operation-type sub-classification input while the declared field remains the authority, which matches `docs/22_mcp/mcp_03_02_tool-registry.md:21`; do not change `scripts/agent/tool_policy.py` | False |
| UNK-06 | Whether the three agent-layer callers and the startup stage should adopt the typed outcome in this change | The callers are outside this Plan's files and their owners have not decided | Recommended option: additive only, with the adoption recorded as handoffs in `Design` and in Phase 6; no caller is edited twice | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/tool_routing_validation.py` | modify | 7 importers, 3 test files, grimp fan-in 3; additive, so no existing caller is affected until it adopts the outcome | 2 | High (single author, commit-name variants) | not applicable (rsynced) |
| `scripts/shared/tool_metadata.py` | modify | 31 importers, 10 test files, grimp fan-in 18; the widest shared vocabulary, so a wording change must not be read as a value change | 2 | High (single author, commit-name variants) | not applicable (rsynced) |
| `scripts/shared/tool_constants.py` | modify | 27 importers, 18 test files, grimp fan-in 8; docstring only, reference data unchanged | 9 | High (single author, commit-name variants) | not applicable (rsynced) |
| `scripts/shared/runtime_tool_registry.py` | modify | 44 importers, 34 test files, grimp fan-in 10; the routing authority for every process that discovers tools | 6 | High (single author, commit-name variants) | not applicable (rsynced) |
| `scripts/shared/tool_registry.py` | modify | 24 importers, 18 test files, grimp fan-in 4; docstring only. Its coverage baseline is 0.8955, below every other target, so a new uncovered statement could lower the gate | 3 | High (single author, commit-name variants) | not applicable (rsynced) |
| `tests/shared/test_tool_routing_validation.py` | modify | 3 test-file references, including its own pins of the registry authority | 2 | High (single author, commit-name variants) | not applicable (rsynced) |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | modify | 96-line shared page; read through `check_docs_structure.py` cross-links from `shared_02_01`, `shared_02_03` and the shared guide | 4 | High (single author, commit-name variants) | not applicable (rsynced) |

## Design
- **Three-state outcome, additive (D1).** `scripts/shared/tool_routing_validation.py` gains one construction-checked outcome type: a closed status, a closed reason set for the skipped state, and the findings for a failed state. A skipped result must name its reason (`discovery not run`, `live data absent`), and a passed result means the comparison actually ran. The existing three functions keep their signatures and shapes, so the three agent-layer callers and the three pinned test files continue to pass. The shape follows the pattern already in `scripts/shared/security/result_dto.py`: reject at construction, not at consumption, and never echo a supplied value in a message.
- **No new import edge (D2).** The outcome lives in the module that owns the checks, so nothing in `shared` imports `agent`; `scripts/shared/tool_metadata.py` keeps its no-agent rule and its own test. Mapping to `StartupCheckStatus.SKIPPED` happens at the agent call site, where the member already exists, so no vocabulary change is needed and no fatal finding changes (ADR-004 fail-closed tiers stay as they are).
- **Consumer role stated as it is (D3).** Membership in the reference sets is an operation-type sub-classification input in `scripts/agent/tool_policy.py`; the declared field remains the authority for the side-effect class. The shared module's wording is brought in line with that, and no code decision changes.
- **`tool_spec_map()` retained (D4).** Caller inventory: definition `scripts/shared/runtime_tool_registry.py:242`; tests `tests/shared/test_runtime_tool_registry.py:95`, `tests/shared/test_tool_routing_validation.py:96`; no `scripts/` caller, no deploy or operator tooling. `vulture --min-confidence 80` reports nothing in the target files. It is retained as a shape-inspection API with its role stated; removal is not taken without an owner decision, because the issue's rule requires an entry point with no contractual role.
- **Field-level lists replaced by pointers (D5).** The owned page keeps the boundary and invariants and points to `scripts/shared/tool_spec.py` for the fields. The prose field lists in `docs/22_mcp/mcp_03_02_tool-registry.md` and `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` are MCP-owned and recorded as a handoff.
- **Handoffs to record.** Adoption of the typed outcome by `scripts/agent/services/mcp_tool_discovery.py`, `scripts/agent/services/tool_validation.py`, `scripts/agent/services/routing_drift.py` and the pre-discovery stage in `scripts/agent/startup_validation.py`; the safety-tier parity guard for `scripts/agent/tool_policy.py`; the field-list removal in the two MCP documents. Each is recorded once, in this Plan, and no caller is edited twice.
- **Predictable fallout.** Module-size gate: all targets pass, no split. Skill size ceilings: N/A, no instruction file gains text. Tool inventory: unchanged. Pinned counts: none changed beyond the new tests. Generated blocks: no drift at HEAD; the target page has no generated block. Import graph: `scripts/shared/tool_routing_validation.py` already imports `shared.runtime_tool_registry` and `shared.tool_registry`, and no cycle touches any target module, so a construction guard that reads the existing shared helper would add no cycle; the decision is not to add the edge, so the module keeps its current fan-out.
- **Operational dependency.** Only the EventBus service is long-lived (listener `127.0.0.1:8015`); the routing and safety-tier checks run inside a process start, so no live process holds these files and no restart is required for the change. Nothing here opens or closes a port, changes a schedule, or touches the database.
- **Validation baseline at HEAD.** `uv run lint-imports` reports the contracts kept, including `shared-is-leaf`; `radon cc` grades every target A except `check_tool_safety_tiers()` at B (7); `vulture --min-confidence 80` reports no finding in the target files; `bandit -r scripts/ -c pyproject.toml` reports 44 low and 4 medium, all four medium `B608` in `scripts/db/episodic_retention.py` outside these files; `diff-cover` reports "No lines with coverage information in this diff" at HEAD, so the coverage baseline is the per-file line rate in `coverage.xml`: every target at 1.0 except `scripts/shared/tool_registry.py` at 0.8955, overall 0.9663. New code must stay at full line coverage.
- **Reported conflicts, not resolved.** `UNK-05` (reference-data consumer statement versus the policy function that reads membership), `UNK-03` (the intentional safety-tier duplication with no parity guard), and the issue's own evidence-only test list against its Testing Expectations, recorded in `Assumptions`. No ADR is edited and no generated block is hand-edited.

## Implementation steps

1. **Phase 1: Typed verification outcome**
   - [ ] Define the construction-checked outcome and the closed status and reason sets in `scripts/shared/tool_routing_validation.py`, and add the typed entry points beside the existing functions without changing their shapes (REQ-001, REQ-002, REQ-003)

2. **Phase 2: Vocabulary and reference-data statements**
   - [ ] Bring the dimension rule in `scripts/shared/tool_metadata.py` in line with its contents and state that a check outcome is not tool-declaration vocabulary (REQ-006, `UNK-05` boundary decision)
   - [ ] Reword the per-consumer status in `scripts/shared/tool_constants.py` to name operation-type sub-classification while the declared field stays the authority (REQ-007); no decision code changes

3. **Phase 3: Routing-authority and drift-reference statements**
   - [ ] State the shape-inspection role of `tool_spec_map()` in `scripts/shared/runtime_tool_registry.py` and keep the single routing authority (REQ-005, REQ-008)
   - [ ] Point the drift-detection statement in `scripts/shared/tool_registry.py` at the typed outcome (REQ-001, REQ-005)

4. **Phase 4: Tests**
   - [ ] `tests/shared/test_tool_routing_validation.py` — three exits per typed entry point plus the construction guards, keeping the existing registry-authority tests (REQ-010, AC-01)

5. **Phase 5: Documentation**
   - [ ] Update `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`: replace the field-level list with a pointer, keep the routing and scheduling boundaries, add the passed/skipped/failed caution, and update the canonical ownership links (REQ-009, REQ-011, AC-09)

6. **Phase 6: Handoffs, deployment and verification**
   - [ ] Record the four caller handoffs and the two MCP documentation handoffs named in `Design`, and confirm that `scripts/agent/startup_validation.py` is not edited and that no fatal finding changes (REQ-004, REQ-006, AC-10)
   - [ ] Deployment check: every target is rsynced by `deploy/deploy.sh`; no `cp` line is added or removed, so no `deploy.sh` change is required (`rules/skill-runtime.md` Change-impact table)
   - [ ] Run the targeted tests, then the full suite, and the documentation gates through `uv run python tools/run_validation_gates.py` with `git add -N` for the test module if it becomes new; report the exact commands run and any blocked check (REQ-010, AC-08)
   - [ ] Report the recorded conflicts separately, including `UNK-05` and `UNK-03`, and confirm no ADR or generated block was edited (REQ-011)

### Release units
**Unit**: typed outcome and its tests | **Phases**: 1, 4 | **Reason**: the new tests assert the outcome that Phase 1 introduces, so the phase pair validates only together; the existing pins in the regression files pass in either order.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/tool_routing_validation.py` | unit | `uv run pytest tests/shared/test_tool_routing_validation.py` | passes; skipped, passed and failed exits asserted for each typed entry point |
| `scripts/shared/tool_routing_validation.py` (retained shapes) | regression | `uv run pytest tests/shared/test_tool_registry.py tests/shared/test_tool_safety_tiers.py tests/mcp_servers/cicd/test_tool_server_layer_consistency.py tests/agent/test_repl_health.py` | pass unchanged |
| `scripts/shared/tool_metadata.py` | unit | `uv run pytest tests/shared/test_tool_metadata.py` | passes; closed sets and the no-agent rule still hold |
| `scripts/shared/tool_constants.py` | unit | `uv run pytest tests/shared/test_tool_constants.py` | passes; reference data unchanged |
| `scripts/shared/runtime_tool_registry.py` | unit | `uv run pytest tests/shared/test_runtime_tool_registry.py` | passes; `tool_spec_map()` pins keep passing |
| `scripts/shared/tool_registry.py` | unit | `uv run pytest tests/shared/test_tool_registry.py` | passes; findings identical to the baseline |
| full suite | integration | `uv run pytest` | no regression beyond the new tests |
| every target | static | `uv run ruff format && uv run ruff check && uv run mypy && uv run bandit -r scripts/ -c pyproject.toml` | clean; bandit stays at the recorded baseline (44 low, 4 medium outside these files) |
| import layer | architectural | `uv run lint-imports` | contracts kept, including `shared-is-leaf`; no new edge added by this Plan |
| module size | gate | the module-size check from `rules/toolchain.md` | every target under 32768 B |
| coverage | gate | `uv run python tools/run_validation_gates.py` and `uv run diff-cover` | new lines covered; documentation gates pass |
| test quality | per `rules/toolchain.md` | `uv run python tools/check_docstrings.py` after touching `scripts/` | no new finding |

## Risks
- **Risk**: an external consumer parses the empty-container results and breaks when a new entry point appears → **Mitigation**: no existing function changes; adoption is a handoff, and the recorded pins keep running.
- **Risk**: a skipped state is read as a soft failure and weakens the startup gate → **Mitigation**: fatal findings stay fatal; the outcome only makes the state visible, and ADR-004's fail-closed tiers are unchanged (`REQ-004`).
- **Risk**: the reason set becomes an open string that carries a value → **Mitigation**: a closed reason set plus a construction guard that rejects a reason outside it and any message that echoes a supplied value.
- **Risk**: `tool_spec_map()` is removed by a later pass on the strength of this Plan's caller inventory → **Mitigation**: the Plan records it as retained with a role statement; removal needs an owner decision (`UNK-02`).
- **Risk**: rewording the reference-data module could be read as changing a decision input → **Mitigation**: wording only; `scripts/agent/tool_policy.py` is read, not edited, and its test pins stay as they are.
- **Risk**: the documentation row's field-list removal makes the page less specific than the MCP pages that keep their lists → **Mitigation**: the page points to the code owner, and the duplication in the MCP-owned pages is recorded as a handoff rather than silently diverging.
- **Risk**: the test blast radius was measured through `testmon`, which lists candidates only → **Mitigation**: run the full suite in Phase 6.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see `templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: typed verification outcome | Completed | — | 20261211-034109 |  |
| 2 | Phase 2: vocabulary and reference-data statements | Completed | — | 20261211-034109 |  |
| 3 | Phase 3: routing-authority and drift-reference statements | Completed | — | 20261211-034109 |  |
| 4 | Phase 4: tests | Completed | — | 20261211-034109 |  |
| 5 | Phase 5: documentation | Completed | — | 20261211-034109 |  |
| 6 | Phase 6: handoffs, deployment and verification | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-003605_01_scripts_shared_tool_routing_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-003605_02_scripts_shared_tool_metadata.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-003605_03_scripts_shared_tool_constants.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261211-003605_04_scripts_shared_runtime_tool_registry.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-003605_05_scripts_shared_tool_registry.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-003605_06_tests_shared_test_tool_routing_validation.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261211-003605_07_docs_40_shared_shared_02_02_types_and_protocols-tool-and-execution-dto.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261204-102137_shared002_runtime-routing-authority.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-151040
- **Evidence revision**: bab45b67c50c442424f50d8f8e2f1501fe5f74e5 — the 40-hex HEAD at which the evidence was verified (`tools/check_evidence_freshness.py record`)
- **Related target files**: `scripts/shared/tool_routing_validation.py`, `scripts/shared/tool_metadata.py`, `scripts/shared/tool_constants.py`, `scripts/shared/runtime_tool_registry.py`, `scripts/shared/tool_registry.py`, `tests/shared/test_tool_routing_validation.py`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`

### Requirement Traceability
Canonical column format: see `templates/requirement-traceability.md`.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `SHARED-H03`; `scripts/shared/tool_routing_validation.py:35-36`, `scripts/shared/tool_routing_validation.py:63-64`, `scripts/shared/tool_routing_validation.py:85-86`; `Required Changes` | `scripts/shared/tool_routing_validation.py` | 1 | AC-01 | `tests/shared/test_tool_routing_validation.py` | Confirmed by repository evidence |
| REQ-001 | Issue `SHARED-H03`; `Required Changes` (record per exit whether the check ran) | `scripts/shared/tool_registry.py` | 3 | AC-01, AC-04 | `tests/shared/test_tool_registry.py` | Confirmed by repository evidence |
| REQ-001 | Issue `Documentation Impact` (verification outcome as an operational caution) | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | 5 | AC-01, AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Explicit in issue |
| REQ-002 | Issue `Constraints`; `tests/shared/test_tool_registry.py:71-72`, `tests/shared/test_tool_safety_tiers.py:53-58` | `scripts/shared/tool_routing_validation.py` | 1 | AC-02 | `tests/shared/test_tool_registry.py` and `tests/shared/test_tool_safety_tiers.py` | Confirmed by repository evidence |
| REQ-003 | Issue `SHARED-H03` (closed status and reason sets); pattern in `scripts/shared/security/result_dto.py` | `scripts/shared/tool_routing_validation.py` | 1 | AC-03 | `tests/shared/test_tool_routing_validation.py` | Confirmed by repository evidence |
| REQ-003 | Issue `SHARED-M04`; `scripts/shared/tool_metadata.py:3-15`, `scripts/shared/tool_metadata.py:44-49` | `scripts/shared/tool_metadata.py` | 2 | AC-03, AC-05 | `tests/shared/test_tool_metadata.py` | Confirmed by repository evidence |
| REQ-004 | Issue `Unresolved Questions` (call-site mapping); `scripts/agent/shared/health_models.py:77-83` | `scripts/shared/tool_routing_validation.py` | 1, 6 | AC-04 | `uv run lint-imports` (shared-is-leaf contract kept) | Derived from confirmed evidence |
| REQ-005 | Issue `SHARED-H03` and `Constraints` (ADR-003); `scripts/shared/route_resolver.py:5-11` | `scripts/shared/runtime_tool_registry.py` | 3 | AC-04 | `tests/shared/test_runtime_tool_registry.py` | Confirmed by repository evidence |
| REQ-005 | Issue `SHARED-H03` (static registry keeps its drift-reference role) | `scripts/shared/tool_registry.py` | 3 | AC-04 | `tests/shared/test_tool_registry.py` | Confirmed by repository evidence |
| REQ-006 | Issue `SHARED-M04`; `scripts/shared/tool_metadata.py:44-49` (`RETRY_POLICY_RETRYABLE_VALUES` is a derived subset) | `scripts/shared/tool_metadata.py` | 2 | AC-05 | `tests/shared/test_tool_metadata.py` | Confirmed by repository evidence |
| REQ-007 | Issue `SHARED-M04`; `scripts/shared/tool_constants.py:6-24` against `scripts/agent/tool_policy.py:93-105` (`UNK-05`) | `scripts/shared/tool_constants.py` | 2 | AC-06 | `tests/shared/test_tool_constants.py` | Confirmed by repository evidence |
| REQ-008 | Issue `Unresolved Questions` (`tool_spec_map` role, `UNK-02`); `scripts/shared/runtime_tool_registry.py:242-251` | `scripts/shared/runtime_tool_registry.py` | 3 | AC-07 | `tests/shared/test_runtime_tool_registry.py:95` | Confirmed by repository evidence |
| REQ-009 | Issue `SHARED-M05`; `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:38-40` | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | 5 | AC-09 | N/A: documentation row; documentation gates in `Validation plan` | Explicit in issue |
| REQ-010 | Issue `Testing Expectations`; `tests/shared/test_tool_routing_validation.py:23-56` | `tests/shared/test_tool_routing_validation.py` | 4 | AC-08 | `tests/shared/test_tool_routing_validation.py` | Confirmed by repository evidence |
| REQ-011 | Issue `Implementation Intent` and `AI Implementation Instruction` (report conflicts, no hand-edited generated block); `scripts/shared/tool_constants.py:6-24` | `scripts/shared/tool_constants.py` | 2 | AC-10 | `uv run python tools/check_docs_content_policy.py` | Derived from confirmed evidence |
| REQ-011 | Issue `Documentation Impact` (policy and content-policy constraints) | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | 5 | AC-10 | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/generate_reference_table.py --check` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-003605 -->
