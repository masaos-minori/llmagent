# Runtime routing, tool metadata and scheduling authority: report skipped drift checks explicitly

## Priority
High

## Summary
Issue `SHARED-C02` (execution order 2 of 6; original requirements `SHARED-H03`, `SHARED-M04`, `SHARED-M05`). Keep the static `ToolRegistry` as a drift-validation reference, keep `RuntimeToolRegistry` as the single routing authority, and add a typed verification outcome to the shared routing drift checks so that a check that did not run (no discovery, no live data) is reported as skipped instead of as an empty, successful result, without changing the return shapes that existing agent-layer callers consume. Verify the closed metadata vocabulary and the `ToolSpec` scheduling projection against code and generated references, and remove only compatibility entry points that are proven unused.

## Background
Evidence labels follow `skills/DESIGN.md` Evidence labels. The source is `memo-issue.md` (Issue 02); each claim below was re-checked against the repository on 2026-12-04.

- `Explicit in code`: `shared.tool_routing_validation.validate_routing_against_live()` returns an empty dict when `live_tool_lists` is `None`, and `check_tool_safety_tiers()` and `check_unknown_tool_safety_tiers()` return an empty list when the runtime registry is missing or empty. An empty result is therefore the same value for "no drift found" and "nothing was compared".
- `Explicit in code`: those return shapes are consumed by agent-layer callers that this issue treats as read-only: `scripts/agent/services/mcp_tool_discovery.py` (drift dict from `validate_routing_against_live`), `scripts/agent/services/tool_validation.py` (drift dict, then per-message warnings) and `scripts/agent/services/routing_drift.py` (`check_tool_safety_tiers` list, consumed by `scripts/agent/startup_validation.py`). Tests that reference `validate_routing_against_live`: `tests/shared/test_tool_registry.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` and `tests/agent/test_repl_health.py`. Changing a return type in place would break files outside this issue's ownership (impact-radius check, `rules/toolchain.md`).
- `Verified by test`: `tests/shared/test_tool_registry.py` asserts that `validate_routing_against_live(registry, None)` returns `{}`, so the current behavior is pinned as intended.
- `Explicit in code`: the pre-discovery startup stage (`scripts/agent/startup_validation.py`, step 5b) runs `check_routing_safety_tiers`, whose docstring states that an empty live registry has nothing to compare and returns no findings; the stage comment says it "reports nothing until tools exist". The startup status vocabulary (`StartupCheckStatus` in `scripts/agent/shared/health_models.py`) already has an `OK`, `WARNING`, `FATAL` and `SKIPPED` member, but the shared drift functions return plain containers and cannot express "skipped".
- `Explicit in code`: the live-versus-static comparison in `scripts/agent/services/tool_validation.py` returns an empty `HealthCheckResult` and logs at INFO when no server is reachable (non-strict) or no server responds, so a skipped ownership check is indistinguishable from a passed one for the caller.
- `Explicit in code`: `RuntimeToolRegistry` is the routing authority (`resolve`, `get`, `tool_spec_for_call`); `ToolRegistry` is the static ownership and drift reference (`get_all_tool_names`, `validate_live_tools_match`) and is read by discovery, startup validation and the production config validator.
- `Explicit in code`: `ToolSpec` is a frozen scheduling projection (call id, name, args, resource scopes, `requires_serial`, `is_write`); its docstring names `RuntimeTool` as the authority for retry policy, reconciliation policy, safety tier and the full definition. The closed metadata vocabulary lives in `scripts/shared/tool_metadata.py` as one `Literal` alias plus one `frozenset` per dimension.
- `Documentation only` (already done elsewhere): the wording of the registry docstring, ADR-003 and the `ToolSpec.is_write` description was rewritten by the archived `issues/done/20261201-180759_routedocs001_tool-routing-authority-docs.md`, which excluded any behavior change. The unused `ToolDefinition` fields were removed by the archived `issues/done/20261202-000706_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md`. Those two issues do not cover the typed verification status.
- `Needs confirmation`: `RuntimeToolRegistry.tool_spec_map` has no caller under `scripts/` (two tests reference it). Whether it is a compatibility-only entry point or intended diagnostics API is not established.
- Re-verification (2026-12-06, memo unchanged): the empty-result behavior, the `StartupCheckStatus` members and the `tool_spec_map` caller search hold. The ownership conflict between the typed outcome and the read-only callers (the callers bullet above) was missing from the first draft.

Original requirement text, kept for the implementer:

- `SHARED-H03`: the static `ToolRegistry` is used for ownership and drift reference while `RuntimeToolRegistry` is the routing authority; a drift check over an empty runtime registry can return an empty finding list that is mistaken for a successful verification. Keep the static registry while it has a validation role; represent PASS, SKIPPED and FAILED, including discovery-not-run; remove only proven unused compatibility routing APIs.
- `SHARED-M04`: closed-vocabulary metadata and the runtime DTO may be duplicated in prose and generated references, risking schema drift. Keep policy meaning and safety-tier authority in design; derive field-level lists from code or schema.
- `SHARED-M05`: `ToolSpec` describes scheduling concerns while `RuntimeToolRegistry` owns routing; conflating them creates duplicate authority. Document boundaries and invariants, not every DTO field.

## Problem
- A drift or ownership check that did not run returns the same empty value as a check that found nothing. A caller, an operator reading the log, or a later reader of the startup report can take a skipped check for a verified one.
- It is not established whether the metadata vocabulary and the `ToolSpec` projection are described consistently across `scripts/shared/tool_metadata.py`, the shared DTO document and generated references, or whether some of those descriptions duplicate field lists that code already owns.
- One public `RuntimeToolRegistry` method has no production caller, and it is unknown whether any other compatibility-only routing entry point remains.

## Reason for Change
The empty-result ambiguity affects startup validation, which is a safety-integrity gate, so a skipped check must be visible before further tool-routing work builds on it. The ordering after `SHARED-C01` comes from the memo; no time-sensitive trigger exists beyond it.

## Implementation Intent
- Introduce one typed verification outcome for the shared drift checks that distinguishes PASS, SKIPPED (with a reason such as discovery not run or live data absent) and FAILED, and let the existing agent startup status vocabulary consume it without changing which findings are fatal. Add it additively, as a new typed result beside the existing functions: those keep their signatures and return shapes until their agent-layer owners migrate, because the callers are outside this issue's files.
- Preserve the static registry's validation role and the single routing authority; do not add a fallback from routing to the static registry.
- Compare the metadata vocabulary, validators, manifests and consumers once; where prose or a generated reference restates a field-level list that code owns, replace the list with a pointer to the owner and keep the policy meaning in design text.
- Keep the `ToolSpec` projection limited to scheduling invariants (resource scope and serialization); remove a field or method only after a caller, test and security review proves it unused.
- Do not change an approved ADR decision. A conflict between approved design and implementation is reported separately.

## Target Files or Areas
- `scripts/shared/runtime_tool_registry.py`
- `scripts/shared/tool_registry.py`
- `scripts/shared/tool_routing_validation.py`
- `scripts/shared/tool_constants.py`
- `scripts/shared/tool_metadata.py`
- `scripts/shared/runtime_tool.py`
- `scripts/shared/tool_spec.py`
- `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`
- Evidence only (not edit targets): `scripts/agent/startup_validation.py`, `scripts/agent/services/routing_drift.py`, `scripts/agent/services/tool_validation.py`, `scripts/agent/services/mcp_tool_discovery.py`, `scripts/agent/shared/health_models.py`, `tests/shared/test_tool_registry.py`, `tests/shared/test_tool_routing_validation.py`, `tests/shared/test_tool_metadata.py`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`.

## Required Changes
- Trace startup discovery and drift validation and record, per exit, whether the check ran, was skipped, or failed.
- Define the typed verification outcome (PASS, SKIPPED with reason, FAILED with findings) in the shared routing validation module and provide it through new typed entry points; keep the existing functions' return shapes unchanged unless the owner decision in Unresolved Questions widens the scope.
- Update the callers' handling listed under evidence only through a documented handoff to their owner when the caller is not a Target File; record the handoff in the implementation notes instead of editing the caller twice.
- Test the three exits for each check: no discovery or live data, an empty but valid registry, and a mismatch; keep the existing `None` assertion unchanged and assert the typed variant separately.
- Inventory every reference to `RuntimeToolRegistry.tool_spec_map` and any other routing facade before removing it; remove only entries with no production caller and no contractual role.
- Compare the closed metadata vocabulary with validators, manifests and consumers; list mandatory versus optional fields from code, and add a drift test if none covers the vocabulary and the generated reference together.
- Remove field-level lists from the shared DTO document where code or a generated reference owns them; keep the routing/scheduling boundary and the invariants (resource scope, serialization, closed vocabulary).
- Update canonical ownership links in the owned document.

## Constraints
- The static `ToolRegistry` stays while discovery, startup validation or the production config validator use it for drift checks.
- No routing fallback to the static registry may be introduced (ADR-003).
- Safety-tier failures remain fail-closed at startup (ADR-004); a skipped check must not be reclassified as a pass or relax a fatal finding.
- `scripts/agent/startup_validation.py` is read-only here; any needed change is a handoff.
- The return shapes of `validate_routing_against_live`, `check_tool_safety_tiers` and `check_unknown_tool_safety_tiers` stay unchanged until their callers migrate (three agent-layer callers and three test files depend on them).
- Generated blocks are not hand-edited; regenerate from the generator owner.
- Documentation changes follow `skills/DESIGN.md` Docs content policy and "Avoid implementation-reference duplication".

## Acceptance Criteria
- [ ] The shared layer exposes a typed outcome in which a drift or ownership check that did not run is SKIPPED with a reason and never PASS; existing callers and tests keep working unchanged, and each caller's adoption is recorded as a handoff to its owner.
- [ ] Routing has one authority (`RuntimeToolRegistry`) and no fallback to the static registry exists.
- [ ] Required static validation (ownership, drift, safety tiers) still runs and still reports findings as before.
- [ ] Metadata semantics agree across the registry, code and generated references; any duplicated field-level list is removed or points to its owner.
- [ ] Scheduling and routing authorities are distinct in code docstrings and in the owned document.
- [ ] Every removed compatibility entry point has a recorded caller, test and security review.
- [ ] Documented behavior is checked against approved ADRs and tests; any implementation/design conflict is reported separately and not silently resolved.
- [ ] No unrelated file or generated block is hand-edited.
- [ ] Approved architecture and actual implementation are compared and discrepancies reported; the owned documentation focuses on intent, boundaries, constraints, decisions and operational cautions without obsolete issue names, dates or resolved alternatives.

## Testing Expectations
- Unit tests in `tests/shared/` for the typed outcome on no live data, an empty registry, a matching registry and each mismatch kind, including the existing `None` case.
- A schema-drift test covering the closed metadata vocabulary against its validator and the generated reference, if none exists.
- Regression run of `tests/shared/`, the startup validation tests and the discovery tests in `tests/agent/`.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on changed files, the module-size and architecture checks from `rules/toolchain.md`, and `uv run python tools/run_validation_gates.py` for the document change; report exact results and any blocked check.

## Documentation Impact
Yes, limited to `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`: state the routing versus scheduling authority boundary, the verification outcome meaning (pass, skipped, failed) as an operational caution, and point to code or generated references for field-level detail. No new class or signature index, file tree or implementation-location mapping. Needs Confirmation items found during tracing are recorded in the governance ledger rather than in the design text.

## Out of Scope
- Configuration isolation, secret-safe validation and rollback (`SHARED-C01`).
- Concurrency limits, health state and error propagation (`SHARED-C03`).
- Changes to `scripts/agent/startup_validation.py` and other agent-layer callers (handoff only).
- Changing an approved ADR decision, or adding a routing fallback.
- Documentation guide, overview, aggregate generation and cross-document cleanup (`SHARED-C06`).

## Dependencies
- Depends on `issues/20261204-102136_shared001_config-isolation-secret-safety.md` (`SHARED-C01`): execute after it, as ordered in the source memo. `Needs confirmation` whether the order is technically required: the two issues share no Target File.
- Blocks `issues/20261204-102137_shared003_concurrency-health-error-contract.md` (`SHARED-C03`, which reads `runtime_tool_registry.py` as evidence) and `issues/20261204-102137_shared006_shared-docs-cleanup.md` (`SHARED-C06`).
- Sibling check (open issues, in-flight plans, recent archives, 2026-12-04): no open issue or in-flight plan targets these files. Archived `issues/done/20261201-180759_routedocs001_tool-routing-authority-docs.md` and `issues/done/20261202-000706_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md` changed the registry and `ToolSpec` wording and removed unused `ToolDefinition` fields; they do not cover the typed verification outcome and are not blockers. The implementer must re-verify the wording items against current source because those issues landed first.

## Unresolved Questions
- `不明` (`Needs confirmation`): is `RuntimeToolRegistry.tool_spec_map` a compatibility-only entry point or an intended diagnostics API? It has no `scripts/` caller; check the two referencing tests and operator tooling before removal.
- `不明` (`Needs confirmation`): is a typed outcome shared across the agent startup status vocabulary the right shape, or should `SKIPPED` map onto the existing `StartupCheckStatus.SKIPPED` at the call site only? The decision belongs to the implementer after tracing the call sites.
- `不明` (`Needs confirmation`): does any generated reference restate the metadata vocabulary? The shared DTO document contains no vocabulary table, so the duplication risk is unconfirmed outside `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` and the MCP dispatch documents.
- `不明` (decision needed): additive typed outcome (this issue's default) versus an in-place return-type change with the three agent-layer callers and three test files migrated in the same change. The in-place option crosses file ownership (`scripts/agent/...`) and needs an owner decision before it is chosen.
- Assumption: ordering after `SHARED-C01` is retained from the source memo.

## AI Implementation Instruction
- Keep changes within the Target Files; treat the listed evidence files as read-only and write handoffs for their owners.
- Do not change which startup findings are fatal; only make skipped checks visible.
- Do not change the return type of an existing drift or safety-tier function; add a typed outcome beside it.
- Remove a compatibility entry point only after a recorded caller search, test review and security-impact check; stop and report if a caller is found.
- Do not hand-edit generated blocks or add field tables, signature indexes or file-location mappings to documentation.
- Report implementation/design conflicts separately instead of resolving them silently, and stop and report open questions that block the typed outcome design.
- Do not include secrets or credential values in code, tests or documents.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261204-102137
- **Related target files**: `scripts/shared/runtime_tool_registry.py`, `scripts/shared/tool_registry.py`, `scripts/shared/tool_routing_validation.py`, `scripts/shared/tool_constants.py`, `scripts/shared/tool_metadata.py`, `scripts/shared/runtime_tool.py`, `scripts/shared/tool_spec.py`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`
