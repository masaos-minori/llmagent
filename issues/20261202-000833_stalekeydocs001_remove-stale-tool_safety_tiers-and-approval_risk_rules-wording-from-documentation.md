# Remove stale tool_safety_tiers and approval_risk_rules wording from documentation

## Priority
Medium

## Summary
`tool_safety_tiers` and `approval_risk_rules` are removed configuration keys: the production config validator rejects them as unknown keys and each tool's producer declares `agent_safety_tier`. Several documentation rows still present the keys as live inputs, including the safety-tier drift functions and the approval risk source. Rewrite those rows to state the current contract, and record the removal only where a migration mapping is intended.

## Background
ADR-003's Current Decision Approval (amendment, 2026-11-21) moved risk authority from per-tool configuration maps to the tier each tool's producer declares, and reworded the ADR's Summary and Context accordingly. ADR-002's Agent configuration row and the Agent documentation already state the removal correctly. The rest of the documentation was not updated, so the stale wording survives in areas that the ADR amendment did not touch. This issue is the documentation-side follow-up that PlanRouteDocs001 explicitly excluded from its own scope because it is outside the routing-authority boundary.

Code facts checked on 2026-12-02:

- `scripts/agent/production_config_validator.py:68-69` lists both keys among the removed keys; `scripts/agent/production_config_validator.py:82-83` names the replacement for each (the per-tool `agent_safety_tier` declaration as the single risk source).
- `scripts/shared/tool_routing_validation.py:47-73` (`check_tool_safety_tiers()`) compares the reference seed with live declared tiers and returns an empty list when no runtime registry is available; `scripts/shared/tool_routing_validation.py:74-118` (`check_unknown_tool_safety_tiers()`) is its mirror for live entries naming a tool absent from the seed. Neither reads a configuration map.
- `scripts/agent/services/routing_drift.py:21` states that the removed `tool_safety_tiers` map no longer feeds the check.
- `scripts/agent/config_dataclasses.py:300-301` (Agentcfg003 REQ-005) records the per-tool maps as removed.
- `tests/agent/test_tool_approval_risk.py:95` (`test_removed_maps_are_unknown_keys_for_the_validator`) asserts the validator rejects both maps as unknown keys.

## Problem
Documentation currently asserts behavior that no longer exists:

- `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:48` — the two tier functions "short-circuit when `tool_safety_tiers` is empty or unset (an opt-in feature)". There is no opt-in gate; the functions compare the seed with live declared tiers.
- `docs/22_mcp/mcp_03_02_tool-registry.md:59-61` — describes the functions as warning about tools "not declared in `tool_safety_tiers`" and detecting keys in that map, and states both return an empty list when the map is empty/unset.
- `docs/40_shared/shared_01_overview.md:142` — the production config validator "validates required keys, `tool_safety_tiers`, and `allowed_tools`".
- `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md:67` — "tools missing from `tool_safety_tiers` are rejected at startup".
- `docs/91_security/security_01_architecture-and-trust-boundaries.md:153` — "`tool_safety_tiers` entries must match registered tools exactly"; line 162 states approval risk is "overridable per tool by `approval_risk_rules`".
- `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md:40,53,75` and `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md:24` — instruct adding a `tool_safety_tiers` entry in `config/agent.toml` for every new tool, which the validator rejects.
- `docs/22_mcp/mcp_01_tool_ownership_matrix.md:26,27,35,36` — the approval column attributes effective risk to `approval_risk_rules` entries.
- `config/documentation_canonical_sources.toml:113` — the canonical-source note describes "Shipped approval_risk_rules/tool_safety_tiers/concurrency posture", presenting removed keys as shipped.
- `scripts/agent/config_dataclasses.py:187` — code comment still says `tool_safety_tiers` entry is not `READ_ONLY`, describing a map that no longer exists.

Rows that are already correct and must not be changed:

- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:262-263` (removed-key to replacement mapping table).
- `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md:83,102,129`.
- `docs/91_security/security_02_high-risk-tool-common-policy.md:157`.
- `docs/10_adr/adr_02_01_002_platform-config-isolation.md:85`.
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md:333` (Approval Record history of the amendment).
- `registry/manifests/agent_config_migration.yaml:6,9` (migration record of the removed keys).

## Reason for Change
Stale rows instruct a reader to add configuration that startup rejects, and describe drift checks whose input no longer exists. The documentation-authority rules require current sections to state the current contract, with removal history only in the places designated for it.

## Implementation Intent
Documentation-only correction, one row per stale claim, using the code facts above as the single source of truth.

- Restate the tier-drift functions as declared-tier versus reference-seed comparisons with no configuration input and no opt-in gate.
- Restate approval risk as the declared `agent_safety_tier`; removed keys appear only in the migration mapping rows that already exist.
- Remove the new-server instructions that require a config entry, replacing them with the declared-tier requirement the tool metadata contract already enforces.
- Fix the stale code comment in `scripts/agent/config_dataclasses.py`.

## Target Files or Areas
- `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
- `docs/40_shared/shared_01_overview.md`
- `docs/22_mcp/mcp_03_02_tool-registry.md`
- `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md`
- `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
- `docs/22_mcp/mcp_01_tool_ownership_matrix.md` (generated file — see Constraints)
- `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md`
- `docs/91_security/security_01_architecture-and-trust-boundaries.md`
- `config/documentation_canonical_sources.toml`
- `scripts/agent/config_dataclasses.py` (comment only)

## Required Changes
- Rewrite the cited rows so no current section presents `tool_safety_tiers` or `approval_risk_rules` as a live input.
- Keep the removal visible only in the existing migration mapping rows and ADR Approval Records.
- Confirm the `mcp_01_tool_ownership_matrix.md` approval column is hand-authored prose inside a generated file before editing it; if it is inside a guard block, fix the generator or the manifest instead of hand-editing.
- Update the `scripts/agent/config_dataclasses.py:187` comment to name the declared tier.

## Constraints
- No behavior change; no test asserts the removed keys as inputs, so no test change is expected.
- `docs/22_mcp/mcp_01_tool_ownership_matrix.md` is generated from `registry/manifests/`; hand-editing a generated block is not allowed.
- `docs/10_adr/` rows listed above are approval evidence and must not be reworded.
- Documentation content policy per `skills/DESIGN.md` (no implementation-history wording in current sections).

## Acceptance Criteria
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/ config/ scripts/` returns only migration-mapping rows, ADR Approval Records, generator/manifest sources, and the registry migration manifest.
- `uv run python tools/check_docs_structure.py`, `tools/check_docs_content_policy.py --strict`, and `tools/check_documentation_authority.py` pass.
- `uv run python tools/generate_reference_table.py --check` reports no manifest-vs-block drift.

## Testing Expectations
- Documentation checks only; no behavior change.
- Run `uv run python tools/check_canonical_source_registry.py` because the canonical-source note changes.
- Run `uv run python tools/check_docs_structure.py`, `tools/check_docs_content_policy.py --strict`, and `tools/check_docs_consistency.py --domain shared --domain mcp`.
- Run `uv run python tools/generate_reference_table.py --check` to confirm no manifest-vs-block drift in `docs/22_mcp/mcp_01_tool_ownership_matrix.md`.
- Existing `tests/agent/test_tool_approval_risk.py::test_removed_maps_are_unknown_keys_for_the_validator` must continue to pass.

## Documentation Impact
Current-section factual correction in the rows listed under Problem. No new Needs Confirmation markers are expected; if the `mcp_01_tool_ownership_matrix.md` column is generated, its source must be identified and recorded before the wording changes.

## Out of Scope
- PlanRouteDocs001's routing-authority wording, which already excludes these rows.
- Any change to safety-tier behavior or to the approval subsystem.
- Re-adding configuration-based risk input.

## Dependencies
- Related to: `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md` (excluded this scope).
- Depends on: none.

## Unresolved Questions
- Whether the `mcp_01_tool_ownership_matrix.md` approval column is inside a generated guard block; this must be confirmed before choosing the fix location.

## AI Implementation Instruction
Change only the stale rows listed under Problem. Do not modify the already-correct rows. Do not hand-edit generated blocks; resolve generated content through its generator or manifest. State the current contract as fact, with no implementation-history wording.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-000833
- **Related target files**: docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md, docs/40_shared/shared_01_overview.md, docs/22_mcp/mcp_03_02_tool-registry.md, docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md, docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md, docs/22_mcp/mcp_01_tool_ownership_matrix.md, docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md, docs/91_security/security_01_architecture-and-trust-boundaries.md, config/documentation_canonical_sources.toml, scripts/agent/config_dataclasses.py
