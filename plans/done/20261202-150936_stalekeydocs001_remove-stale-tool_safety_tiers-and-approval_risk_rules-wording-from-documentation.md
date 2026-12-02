## Goal
- Remove documentation wording that presents the removed configuration keys `tool_safety_tiers`
  and `approval_risk_rules` as live inputs, and restate each affected row as the current contract:
  the safety tier and approval risk come from the `agent_safety_tier` each tool's producer declares.
  Removal history stays only where the repository designates it (the migration mapping rows, the
  registry migration manifest, and ADR Approval Records).

## Priority
Medium

## Scope
- **In-Scope**:
  - One rewritten row per stale claim, in the files confirmed by Step 2: the two tier-drift function
    rows, the approval-risk source rows, the new-tool and new-server instruction rows, the
    canonical-source registry note, and the stale code comment.
  - The same-class rows the Issue's Problem list did not enumerate, confirmed by the Step 2 scan:
    `mcp_01_tool_ownership_matrix.md` rows `:40-43` and `:61`, `mcp_03_01_dispatch-and-routing.md:158`,
    `mcp_04_05_git.md:23,109`, `mcp_06_01_configuration-file-inventory.md:39`,
    `mcp_06_11_new-tool-registration-procedure.md:36`,
    `mcp_06_13_pre-production-fail-open-checklist.md:23-24` (user-confirmed scope decision, 2026-12-02).
  - Report the Issue claims Step 2 could not confirm; make no change for them.
  - Run the documentation gates and the canonical-source registry check on the changed files.
- **Out-of-Scope**:
  - The already-correct rows listed under Reference Files: no change, including rows that name the
    removed keys with a `removed` marker.
  - Implementation-history wording in a current section; the rewrite states the current contract as fact.
  - Any change to safety-tier behavior, the approval subsystem, or to re-adding configuration-based
    risk input.
  - Hand-editing content inside an `AUTO-GENERATED` guard block.
  - PlanRouteDocs001's routing-authority wording, which already excludes these rows.
- **Dependencies**: N/A: none. The Issue relates to PlanRouteDocs001, whose scope excludes these rows;
  no ordering dependency exists because no target row of this Plan is owned by that Plan's design except
  `docs/22_mcp/mcp_03_02_tool-registry.md`, which is judged compatible under Step 8b.

## Background
ADR-003's Current Decision Approval (amendment, 2026-11-21) moved risk authority from per-tool
configuration maps to the tier each tool's producer declares. `scripts/agent/production_config_validator.py:68-69`
lists both keys among the removed production keys and `:82-83` names each replacement, so a deployed
config that still carries one is rejected as an unknown key. `scripts/agent/config_dataclasses.py:300-301`
records the per-tool maps as removed (Agentcfg003 REQ-005), and `config/agent.toml` carries no entry for
either key. The documentation set was not updated in the areas the ADR amendment did not touch, so rows
still describe the keys as inputs a reader can set.

## Problem
Documentation currently asserts behavior that no longer exists. Confirmed rows (2026-12-02):

- `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:48` — the two tier
  functions "short-circuit when `tool_safety_tiers` is empty or unset (an opt-in feature)". There is no
  opt-in gate: `scripts/shared/tool_routing_validation.py:47-73` and `:74-118` compare the reference seed
  with the live declared tiers and return no findings when no runtime registry is available.
- `docs/22_mcp/mcp_03_02_tool-registry.md:59-61` — describes the functions as reading the `tool_safety_tiers`
  map, and `:60` states `check_unknown_tool_safety_tiers()` is called from `agent/production_config_validator.py`;
  `rg` over `scripts/` and `tools/` finds no production caller (only `tests/shared/test_tool_safety_tiers.py`),
  so the caller claim is also stale.
- `docs/40_shared/shared_01_overview.md:142` — the validator "validates required keys, `tool_safety_tiers`,
  and `allowed_tools`"; the key is rejected as unknown, not validated.
- `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md:67` — "tools missing from
  `tool_safety_tiers` are rejected at startup"; a tool with no declared tier cannot enter the registry
  (the strict builder rejects it), and a tool absent from the registry classifies `high` at call time.
- `docs/91_security/security_01_architecture-and-trust-boundaries.md:153` — "`tool_safety_tiers` entries must
  match registered tools exactly"; `:162` — approval risk "overridable per tool by `approval_risk_rules`".
- `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:158` — the risk priority is stated as
  `approval_risk_rules` → `tool_safety_tiers` → operation-type classification. `scripts/agent/tool_policy.py:461-474`
  resolves the declared tier through `_TIER_TO_RISK`, then the special case and the escalation rules; the
  removed maps do not contribute.
- `docs/22_mcp/mcp_04_05_git.md:23` — tiers owned by `[tool_safety_tiers]` in `config/agent.toml`; `:109` —
  the git write tools "have an explicit `high` override in `agent.toml::approval_risk_rules`". The git write
  tools are tiered `WRITE_DANGEROUS` by their producers and carry a declared-tier risk floor
  (`scripts/agent/production_config_validator.py:_check_approval_risk_floor`).
- `docs/22_mcp/mcp_01_tool_ownership_matrix.md:26,27,35,36,40-43` — the approval column attributes effective
  risk to `approval_risk_rules` entries; `:61` defines the Safety tier as the `tool_safety_tiers` map.
  Re-verified 2026-12-02: the same defect class also appears in the hand-authored prose after the table, which the
  Issue did not enumerate — `:62` states risk comes from an explicit `approval_risk_rules` entry first, `:64` states
  that such an entry can raise a tool above its tier default and that the matrix "reflects `config/agent.toml`",
  and `:68` states the approval flow follows `cfg.approval.tool_safety_tiers` and `cfg.approval.approval_risk_rules`,
  fields `ApprovalConfig` does not have (`scripts/agent/config_dataclasses.py:296-303`). All four lines are outside
  the `AUTO-GENERATED` guard block (`:84-99`), so they are editable under `REQ-007` and are part of this row for
  AC-001.
- Instruction rows that tell a reader to add a `config/agent.toml` entry the validator rejects:
  `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md:40,53,75`,
  `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md:24`,
  `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md:36`,
  `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md:23-24`, and the inventory row
  `docs/22_mcp/mcp_06_01_configuration-file-inventory.md:39`.
- `config/documentation_canonical_sources.toml:113` — the canonical-source note describes "Shipped
  approval_risk_rules/tool_safety_tiers/concurrency posture", presenting removed keys as shipped.
- `scripts/agent/config_dataclasses.py:187` — comment says plan-mode blocking extends to every tool whose
  `tool_safety_tiers` entry is not `READ_ONLY`; `scripts/agent/tool_policy.py:428-450`
  (`is_plan_mode_blocked()`) uses the declared tier. The symbol name recorded in the earlier pass
  (`is_plan_blocked()`, `:430-441`) is wrong: no such symbol exists in `scripts/` (re-verified 2026-12-02).

## Reason for Change
Stale rows instruct a reader to add configuration that startup rejects, and describe drift checks whose
input no longer exists. The documentation-authority rules require current sections to state the current
contract, with removal history only in the places designated for it.

## Implementation Intent
Documentation-only correction, one row per stale claim, using the code facts above as the single source of
truth, plus one comment correction in `scripts/`.

- Restate the tier-drift functions as declared-tier versus reference-seed comparisons with no configuration
  input and no opt-in gate, and state their actual callers.
- Restate approval risk as the declared `agent_safety_tier`; the removed keys appear only in the migration
  mapping rows that already exist.
- Replace the new-server and new-tool instructions that require a config entry with the declared-tier
  requirement the tool metadata contract already enforces.
- Fix the stale code comment to name the declared tier.

## Requirements
- `REQ-001`: Rewrite the tier-drift function rows as comparisons between the reference seed and the live
  declared tiers, with no configuration input and no opt-in gate, and state that they return drift findings
  only.
- `REQ-002`: Rewrite every row that attributes approval risk or the safety tier to a configuration map so it
  states the declared `agent_safety_tier` as the single risk source, deferring the evaluation order to the
  canonical policy document.
- `REQ-003`: Replace the new-tool, new-server, and configuration-inventory instructions that require a
  `config/agent.toml` entry with the per-tool declared-tier requirement enforced at registration.
- `REQ-004`: Update the canonical-source registry note so it describes the shipped approval posture without
  presenting a removed key as shipped, while keeping the deferral statement.
- `REQ-005`: Correct the `scripts/agent/config_dataclasses.py` comment to name the declared tier, matching
  `tool_policy.is_plan_mode_blocked()` (`scripts/agent/tool_policy.py:428-450`).
- `REQ-006`: Keep removal history only in the existing migration mapping rows, the registry migration
  manifest, and the ADR Approval Records; do not change the already-correct rows.
- `REQ-007`: Do not hand-edit content inside an `AUTO-GENERATED` guard block. The `mcp_01_tool_ownership_matrix.md`
  approval column is confirmed hand-authored, so it may be edited; the generated block in the same file is
  not a target.
- `REQ-008`: Run the documentation gates, the canonical-source registry check, the ruff gate for the `scripts/`
  target, and the existing approval test unchanged.
- `REQ-009`: Correct the `check_unknown_tool_safety_tiers()` caller claim to match the evidence: no production
  caller, drift findings only.

## Implementation Target Files
**Freeze status**: Frozen
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify (comment only) | Comment at `:187` describes the removed `tool_safety_tiers` map as the plan-mode rule | REQ-005; AC-005 | `scripts/agent/config_dataclasses.py:187`, `scripts/agent/tool_policy.py:428-450` (`is_plan_mode_blocked()`) | `tests/agent/test_config_dataclasses.py`, `tests/agent/test_tool_policy.py` | Verified |
| `config/documentation_canonical_sources.toml` | Modify | Note at `:113` presents the removed keys as shipped | REQ-004; AC-001, AC-002 | `config/documentation_canonical_sources.toml:113`, `config/agent.toml` (no entry for either key) | `tests/tools/test_check_canonical_source_registry.py`, `tests/tools/test_check_canonical_document_prose.py` | Verified |
| `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | Modify (hand-authored table rows and the hand-authored definition prose after the table) | Approval column attributes risk to `approval_risk_rules`; `:61` defines the tier as the config map; `:62`, `:64`, `:68` state the maps as the risk source and as `cfg.approval` fields | REQ-002, REQ-007; AC-001, AC-004 | `docs/22_mcp/mcp_01_tool_ownership_matrix.md:26,27,35,36,40-43,61,62,64,68`; guard block `:84-99` is the generated table; `scripts/agent/config_dataclasses.py:296-303` shows `ApprovalConfig` has no field for either map | `tests/tools/test_generate_reference_table.py` | Verified |
| `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md` | Modify | Fail-safe row states startup rejection through the removed map | REQ-002; AC-001 | `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md:67`; `scripts/shared/runtime_tool.py` strict builder, `scripts/agent/tool_policy.py:471-472` | `tests/agent/test_tool_approval_risk.py` | Verified |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Modify | Rows state the map as a live input and as an override source | REQ-002; AC-001 | `docs/91_security/security_01_architecture-and-trust-boundaries.md:153`, `:162` | `tests/agent/test_tool_approval_risk.py` | Verified |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | Risk priority chain starts with the removed maps | REQ-002; AC-001 | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:158`; `scripts/agent/tool_policy.py:461-474` | `tests/agent/test_tool_policy_comprehensive.py` | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Rows attribute tier ownership and the `high` override to the removed map | REQ-002; AC-001 | `docs/22_mcp/mcp_04_05_git.md:23`, `:109`; `scripts/agent/production_config_validator.py:_check_approval_risk_floor` | `tests/agent/test_production_config_validator.py` | Verified |
| `docs/40_shared/shared_01_overview.md` | Modify | Row lists a removed key as a validated key | REQ-002; AC-001 | `docs/40_shared/shared_01_overview.md:142`; `scripts/agent/production_config_validator.py:65-73` | `tests/agent/test_removed_config_keys_rejected.py` | Verified |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Modify | States an opt-in gate on the removed map | REQ-001; AC-001 | `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md:48`; `scripts/shared/tool_routing_validation.py:47-73`, `:74-118` | `tests/shared/test_tool_safety_tiers.py` | Verified |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify | Function rows read the removed map and name a non-existent caller | REQ-001, REQ-009; AC-001, AC-006 | `docs/22_mcp/mcp_03_02_tool-registry.md:59-61`; caller scan over `scripts/` and `tools/` finds only `tests/shared/test_tool_safety_tiers.py` | `tests/shared/test_tool_safety_tiers.py`, `tests/agent/services/test_routing_drift.py` | Verified |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Inventory row presents the key as a live config field | REQ-003; AC-001 | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md:39`; `config/tool_catalog.toml` declares only `owned_tools`, `capabilities`, `required_capability` (no tier field), so the row states the producer-declared `agent_safety_tier` from the tool definitions under `scripts/mcp_servers/` and defers to the designated migration mapping `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:263` | `tests/tools/test_check_docs_content_policy.py` | Verified |
| `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` | Modify | Procedure step requires a config entry the validator rejects | REQ-003; AC-001 | `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md:40,53,75` | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Verified |
| `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md` | Modify | Step 6 requires a config entry the validator rejects | REQ-003; AC-001 | `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md:36` | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Verified |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify | Checklist item requires a config entry the validator rejects | REQ-003; AC-001 | `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md:24` | `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` | Verified |
| `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | Modify | Checklist items test entries in the removed map | REQ-003; AC-001 | `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md:23-24` | `tests/agent/test_removed_config_keys_rejected.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | The generated Removed Key Migration Reference block (`:255-265`) is the designated place for removal history; the rewrite defers to it | REQ-006 |
| `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | Already states the removal correctly at `:83,102,129`; must not be changed | REQ-006 |
| `docs/91_security/security_02_high-risk-tool-common-policy.md` | Already states unknown-key rejection at `:157`; must not be changed | REQ-006 |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Agent configuration row at `:85` already states the removal; approval evidence | REQ-006 |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Approval Record at `:333` records the amendment; must not be reworded | REQ-006 |
| `registry/manifests/agent_config_migration.yaml` | Migration record of the removed keys (`:6,9`), read by `tools/generate_reference_table.py` | REQ-006, REQ-007 |
| `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | Canonical policy document for risk evaluation that the rewritten rows must defer to | REQ-002 |
| `scripts/agent/tool_policy.py` | Source of the current risk contract (`classify_risk()` `:453-476`, `is_plan_mode_blocked()` `:428-450`) | REQ-002, REQ-005 |
| `scripts/shared/tool_routing_validation.py` | Source of the current drift-check contract (`:47-73`, `:74-118`) | REQ-001, REQ-009 |
| `scripts/agent/services/routing_drift.py` | Confirms the only production caller of `check_tool_safety_tiers()` and that the removed map no longer feeds the check (`:21`) | REQ-001, REQ-009 |
| `scripts/agent/production_config_validator.py` | Removed-key set (`:65-73`) and the replacement mapping (`:76-86`) the rewritten rows must match | REQ-002, REQ-003 |
| `tests/agent/test_tool_approval_risk.py` | `test_removed_maps_are_unknown_keys_for_the_validator` (`:95`) must keep passing unchanged | REQ-008 |
| `tests/shared/test_shared_boundary_conditions.py` | Asserts the key is rejected as unknown, independent of the dataclass fields (`:142-176`) | REQ-008 |
| `tests/tools/test_check_docs_content_policy.py` | Shows the content-policy shapes the rewritten rows must keep (table row, `Fail-safe:` marker) (`:203-212`) | REQ-002, REQ-008 |
| `tests/agent/test_config_dataclasses.py` | Runs unchanged; the target row is comment-only | REQ-005, REQ-008 |

## Acceptance Criteria
- **AC-001** (REQ-001..REQ-004): no row under `docs/`, `config/`, or `scripts/` presents `tool_safety_tiers`
  or `approval_risk_rules` as a live input. `rg -n "tool_safety_tiers|approval_risk_rules" docs/ config/ scripts/`
  returns only the migration mapping rows and manifest, the ADR Approval Record, the generator source
  (`_REMOVED_KEY_REPLACEMENTS`), and rows that state the keys as removed with a `removed` marker. Read on
  2026-12-02, the criterion also requires two further categories that no rewrite can remove because they are not
  live-input claims: function-name references in `scripts/` (`scripts/shared/tool_routing_validation.py:47`, `:74`,
  `:80`, `scripts/agent/services/routing_drift.py:26`, `:30`), and test-file-name references inside ADR rows
  (`docs/10_adr/adr_01_index.md:193`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md:255`,
  both naming `tests/shared/test_tool_safety_tiers.py`). With AC-001 read as "no current section presents the keys as
  live inputs", these two categories are allowed and the remaining hits are the targets or the must-not-change rows;
  see `Unknowns` UNK-01 for the literal reading of the Issue's criterion.
- **AC-002** (REQ-004, REQ-008): the documentation gates pass on the changed files —
  `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py --strict`,
  `check_canonical_document_prose.py`, `check_canonical_source_registry.py`,
  `check_config_comment_length.py`, `check_docs_consistency.py --domain agent --domain mcp --domain shared`,
  `generate_reference_table.py --check`, `check_docstrings.py`, `check_compat_shims.py`, and
  `run_validation_gates.py`; `ruff format --check` and `ruff check` pass for the `scripts/` target.
- **AC-003** (REQ-008): `tests/agent/test_tool_approval_risk.py::test_removed_maps_are_unknown_keys_for_the_validator`
  passes unchanged, and no test is modified.
- **AC-004** (REQ-007): the `docs/22_mcp/mcp_01_tool_ownership_matrix.md` edit is outside the `AUTO-GENERATED`
  guard block (`:84-99`) and `generate_reference_table.py --check` reports no manifest-vs-block drift.
- **AC-005** (REQ-005): the `scripts/agent/config_dataclasses.py` comment names the declared
  `agent_safety_tier` and matches `tool_policy.is_plan_mode_blocked()` (`scripts/agent/tool_policy.py:428-450`); the
  recorded docstring baseline entry for the file (`tools/check_docstrings_baseline.txt:24`, a recorded `missing
  separator` violation rather than a passing docstring) is unchanged because no docstring is edited.
- **AC-006** (REQ-009): the corrected caller statement matches the scan — `check_tool_safety_tiers()` is called
  at startup from `scripts/agent/services/routing_drift.py`, and `check_unknown_tool_safety_tiers()` has no
  production caller.

## Tests
- Documentation gates only; no behavior change, so no test change is expected (the Issue's Constraint,
  confirmed: `tests/` uses the key names only as fixtures or as assertions that the keys are rejected, never as
  a live configuration input; `tests/agent/test_config_dataclasses.py` has no row for either field).
- `uv run python tools/check_canonical_source_registry.py` — run because the canonical-source note changes (REQ-004).
- `uv run python tools/check_canonical_document_prose.py` — the authority gate the Issue names as
  `tools/check_documentation_authority.py`, which does not exist in this repository (see Unknowns UNK-02);
  `uv run python tools/check_adr_authority.py` is the ADR-authority gate and runs unchanged.
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict` (REQ-002, REQ-008).
- `uv run python tools/check_docs_consistency.py --domain agent --domain mcp --domain shared` — the security
  domain has no `--domain` value, so `docs/91_security/security_01_architecture-and-trust-boundaries.md` is
  covered only by the quality and content-policy gates (REQ-008).
- `uv run python tools/generate_reference_table.py --check` — no manifest-vs-block drift in
  `docs/22_mcp/mcp_01_tool_ownership_matrix.md` (REQ-007).
- `uv run python tools/check_config_comment_length.py` — the changed `config/**/*.toml` file (REQ-004).
- `uv run ruff format --check scripts/agent/config_dataclasses.py` and `uv run ruff check scripts/agent/config_dataclasses.py` (REQ-005).
- `uv run pytest tests/agent/test_tool_approval_risk.py tests/agent/test_config_dataclasses.py
  tests/shared/test_tool_safety_tiers.py tests/shared/test_shared_boundary_conditions.py
  tests/agent/services/test_routing_drift.py tests/tools/test_check_canonical_source_registry.py
  tests/tools/test_check_canonical_document_prose.py` — all pass unchanged (REQ-008).
- `uv run python tools/run_validation_gates.py` for the changed files (REQ-008).

## Documentation Impact
This Plan is the documentation update: every row it changes is a documentation row already named in
`Implementation Target Files`. `docs/00_index.md`'s "Document References by Task" table maps the affected
areas to the domain guides the rewrite must stay consistent with — MCP server spec (`docs/22_mcp/mcp_00_document-guide.md`),
Shared infra spec (`docs/40_shared/shared_00_document-guide.md`), Agent spec
(`docs/23_agent/agent_00_document-guide.md`), and the security architecture documents
(`docs/91_security/security_01_architecture-and-trust-boundaries.md` is itself a target row). No additional
document needs updating, and no new Needs Confirmation marker is expected.

## Assumptions
- The rewrite keeps each row's existing shape (table row stays a table row, the `Fail-safe:` marker stays on
  the fail-safe row, the `:61-64` and `:68` vocabulary definitions stay bullet or paragraph lines) so
  `check_docs_content_policy.py` does not flag the rewritten text as a config-file inventory correspondence entry
  or a default-value restatement.
- `docs/22_mcp/mcp_01_tool_ownership_matrix.md` is treated as a hand-authored table for rows `:23-60`; the
  generated block is `:84-99` only. This resolves the Issue's Unresolved Question.
- `config/documentation_canonical_sources.toml` note wording is used by
  `tools/check_canonical_document_prose.py` only for subject extraction and reporting; no test pins the note's
  current wording, so the note change needs the registry schema check only.
- Report-only observation from this cycle's re-verification (no change, different defect class, out of scope):
  `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md:39-40` still instruct adding `tool_names` and
  `[[tool_definitions]]` in `config/agent.toml`, which `config/tool_catalog.toml` replaced as the static ownership
  registry. Not a removed-key row, so this Plan reports it and does not edit it.
- The rewritten risk rows do not restate the evaluation order in detail; they name the declared tier and defer
  to the canonical policy document, matching the existing deferral in `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`.
- Step 8b overlap judgment (`tools/check_plan_target_overlaps.py`, 2026-12-02, 3 findings, all compatible —
  no row is decided by two Plans and no ordering dependency):
  - `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`: the routing-authority plan (id `routedocs001`) corrects
    the tool-resolution paragraph at `:106`; this Plan rewrites the risk-priority row at `:158`. Different rows,
    and that plan's Out of Scope names these keys as a separate issue, so the designs do not contradict each other.
  - `docs/22_mcp/mcp_03_02_tool-registry.md`: `routedocs001` and the tool-definition plan (id `tooldef001`)
    target `:21` and the routing-authority wording; this Plan targets `:59-61`. `routedocs001`'s Out of Scope
    names `:59-61` as this issue's rows, so the three designs are compatible.
  - `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`: `routedocs001`
    rewrites the `ToolRegistry` server-resolution wording at `:35`, `:40`; this Plan rewrites the drift-function
    row at `:48`, which that plan's Out of Scope names as this issue's row. Compatible.
  - Neither overlapping plan is implemented yet, so the two sets of rows are applied independently in either
    order. Re-checked 2026-12-02 in this cycle: procedure documents for the routing-authority plan and the
    tool-definition plan now exist (`implementations/20261202-153418_07`, `20261202-153418_08`,
    `20261202-155546_03`), and both name this Plan's rows as theirs, so the judgment stands as a sequencing
    dependency; each document must not reverse wording the other records.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The Issue's Acceptance Criteria read literally cannot hold: `rg` over `docs/` would still return `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md:83,102,129` and `docs/91_security/security_02_high-risk-tool-common-policy.md:157`, which the same Issue lists as must-not-change and which name the keys as removed rather than as migration-mapping rows | No repository rule that separates "names the key as removed" from "migration-mapping row" beyond the content policy's historical marker (`tools/_compat_leftover_phrases.py` `_HISTORICAL_DOC_MARKERS`) | Read the criterion as AC-001 above (no current section presents the keys as live inputs) and verify with `check_docs_content_policy.py --strict` plus a manual read of the remaining hits; report the wording conflict to the user | False |
| UNK-02 | The Issue's Acceptance Criteria name `tools/check_documentation_authority.py`, which does not exist in the repository | `rg` over `tools/` finds `tools/check_canonical_document_prose.py` and `tools/check_adr_authority.py`; `rules/tool-gates.md` lists no documentation-authority script by that name | Use `check_canonical_document_prose.py` (canonical prose) and `check_adr_authority.py` (ADR authority) as the authority gates; report the naming | False |
| UNK-03 | Whether the additional same-class rows found in Step 2 are in scope for this Plan | The Issue's Problem list enumerates 10 files, and the same defect class appears in 6 more files, so the Issue's `rg` criterion cannot be met by the enumerated set alone | Resolved by the user's decision on 2026-12-02: the same-class rows are in scope, and the canonical-source note is a modification target | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify | Medium — 12 modules in `scripts/` import it (see Design, dependency graphing); the change is a comment inside `ToolConfig`, no field or behavior change; module 18072 B, below the 24576 B gate | 14 | High (93% single author) | not applicable (rsynced) |
| `config/documentation_canonical_sources.toml` | Modify | Medium — read by `tools/check_canonical_source_registry.py`, `tools/check_canonical_document_prose.py`, `tools/check_canonical_source_conflicts.py`, `tools/_adr_authority_core.py`, `tools/check_test_taxonomy.py`, `tools/_validation_gate_defs.py`; the note text is not matched against docs prose, so no runtime consumer is affected | 4 | High (100% single author) | not applicable — no cp line in `deploy/deploy.sh` (`fill_affected_areas.py` reports "Needs review: no cp line"; the file is read only by repository-side checkers, so nothing needs to be added) |
| `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | Modify | Medium — documentation reference surface, and the machine-readable counterpart `registry/manifests/tool_ownership.yaml` carries no approval or tier field, so the column is not derived | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md` | Modify | Medium — documentation reference surface | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Modify | Medium — documentation reference surface | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | Medium — documentation reference surface | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Medium — documentation reference surface | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_01_overview.md` | Modify | Medium — documentation reference surface | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Modify | Medium — documentation reference surface | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify | Medium — documentation reference surface | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Modify | Medium — documentation reference surface | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` | Modify | Medium — documentation reference surface | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md` | Modify | Medium — documentation reference surface | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Modify | Medium — documentation reference surface | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | Modify | Medium — documentation reference surface | 2 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification (15 target rows, more than 3 files; Path A's threshold is exceeded). No public or
runtime-facing interface changes and no schema change: the only `scripts/` edit is a comment.

Step 2/3 verification against current source (2026-12-02):

- Removed keys: `scripts/agent/production_config_validator.py:68-69` (`_REMOVED_PRODUCTION_KEYS`), `:82-83`
  (`_REMOVED_KEY_REPLACEMENTS`, the mapping the unknown-key error reads and that
  `tools/generate_reference_table.py` parses from source). `config/agent.toml` has no entry for either key.
- `ApprovalConfig` has no field for either map (`scripts/agent/config_dataclasses.py:296-303`), so the Issue's
  claim that no test asserts the keys as live inputs holds: `tests/` uses the names as fixture attributes
  (`tests/agent/commands/test_cmd_mcp.py:34-40`, `tests/agent/test_tool_loop_guard.py:47-48`) or as
  assertions of rejection (`tests/shared/test_shared_boundary_conditions.py:172-175`,
  `tests/agent/test_removed_config_keys_rejected.py`).
- Tier functions: `scripts/shared/tool_routing_validation.py:47-73` and `:74-118` read the reference seed and
  the live declared tiers, never a configuration map, and return `[]` when no runtime registry is available.
  Only `check_tool_safety_tiers()` has a production caller (`scripts/agent/services/routing_drift.py:26-30`).
- Risk source: `scripts/agent/tool_policy.py:453-476` — declared tier through `_TIER_TO_RISK`, then the special
  case and the escalation rules; absent tool resolves HIGH. Canonical policy:
  `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`.
- Plan-mode blocking: `scripts/agent/tool_policy.py:430-441` — the declared tier is the authority, and
  `plan_blocked_tools` is an explicit operational extension.
- Generated content: `docs/22_mcp/mcp_01_tool_ownership_matrix.md` guard block is `:84-99`
  (`port-tool-reference`, from `registry/manifests/mcp_endpoints.yaml`); the ownership table at `:23-60` is
  hand-authored, and `registry/manifests/tool_ownership.yaml` has no tier or approval column. The generated
  Removed Key Migration Reference in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` comes
  from `registry/manifests/agent_config_migration.yaml` (`:6,9`), which is the designated place for the removal record.
- Consumer scan (`tools/scan_change_consumers.py` guidance, no symbol change): the comment change affects no
  consumer; the registry note is read only by the checkers listed in Affected areas. Not affected: `tests/`
  fixtures build their own registry entries and assert error counts on fixtures, not on the live note text.
- Predictable fallout check: module size 18072 B for `scripts/agent/config_dataclasses.py` (gate 24576 B, no
  split row); no covered instruction file gains text; no test pins a count of the changed rows
  (`tests/tools/test_check_canonical_document_prose.py` counts fixtures; `tests/tools/test_check_canonical_source_registry.py`
  counts fixture entries); no `tools/` change, so `check_tool_descriptions_sync.py` is not applicable; the
  generated blocks are unchanged, so `generate_reference_table.py --check` must report no drift.
- Adversarial re-verification in this cycle (2026-12-02; `check_evidence_freshness.py` reports the Issue file as
  changed against the recorded revision `4cda37ed954e`, so every claim was re-checked against current source).
  Three corrections are recorded in this Plan: the plan-mode symbol is `is_plan_mode_blocked()` at
  `scripts/agent/tool_policy.py:428-450`, not `is_plan_blocked()` at `:430-441`; the same defect class continues in
  the hand-authored definitions at `docs/22_mcp/mcp_01_tool_ownership_matrix.md:62`, `:64`, `:68`, which the Issue
  did not enumerate and which AC-001 requires rewriting; and AC-001's allowed set needs the function-name and
  test-file-name categories, without which the literal `rg` criterion fails on
  `docs/10_adr/adr_01_index.md:193` and `adr_02_02_003...:255`. All other evidence lines re-checked match: the
  generated guard block is `:84-99`, `config/agent.toml` and `registry/manifests/tool_ownership.yaml` carry no entry
  for either key, `check_unknown_tool_safety_tiers()` has no production caller, and
  `tools/check_documentation_authority.py` does not exist (UNK-02).

Path B analyses (Step 3/5, 2026-12-02):

- Architecture: `rg "^from|^import" scripts/agent/config_dataclasses.py | sort -u` — `logging`-free dataclass
  module importing `agent.constants`, `agent.services.config_validators`, `db.config`, `db.maintenance`,
  `shared.mcp_config`. No contract change; `uv run lint-imports` — 9 contracts kept, 0 broken. `shared` stays
  a leaf module and `agent` does not import `mcp_servers`.
- Dependency graphing: 16 modules import `agent.config_dataclasses` (`scripts/agent/config_builders.py`,
  `scripts/agent/config_section_builders.py`, `scripts/agent/production_config_validator.py`,
  `scripts/agent/services/config_validators.py`, `scripts/agent/tool_policy.py`, `scripts/agent/session.py`,
  `scripts/agent/diagnostic_store.py`, `scripts/agent/repository_context/loader.py`, `scripts/agent/repository_gateway.py`,
  `scripts/agent/commands/memory_status.py`, `scripts/agent/services/config_outcome_classification.py`,
  `scripts/agent/services/config_reload.py`); none reads the comment, so no file needs a change beyond the target row.
- Historical: `Churn (30d)` and `Bus Factor` per row from `uv run python tools/fill_affected_areas.py`;
  `docs/` and `registry/` are in the tool's rsynced set, so `deploy.sh Impact` is computed for the documentation
  rows and for the `config/` row, which `deploy/deploy.sh` does not copy.
- Operational dependency inspection: `uv run pip-audit` — pre-existing findings for installed packages, none
  related to this change; no dependency is added, removed, or upgraded. Not applicable to sockets or database
  locks (no server, database file, or runtime path is touched).
- Validation quality baseline: `uv run radon cc scripts/agent/config_dataclasses.py -s` — all blocks A;
  `uv run vulture scripts/agent/config_dataclasses.py --min-confidence 80` — no finding;
  `uv run bandit -q scripts/agent/config_dataclasses.py` — no finding. `diff-cover` at implementation time
  covers no executable line for this row (comment-only), so the coverage gate applies to the repository as it
  stands, not to the changed lines.

## Implementation steps
1. **Phase 1: Source-of-truth correction (code comment and registry note)**
   - [ ] Rewrite the `ToolConfig.plan_blocked_tools` comment to name the declared `agent_safety_tier` as the
     plan-mode authority (REQ-005; `scripts/agent/config_dataclasses.py`).
   - [ ] Rewrite the `agent.approval-configuration-posture` note to describe the shipped approval keys that
     remain live and the declared-tier risk source, keeping the deferral statement (REQ-004;
     `config/documentation_canonical_sources.toml`).
2. **Phase 2: Approval-risk and safety-tier rows**
   - [ ] Rewrite the hand-authored ownership table rows so the approval column attributes effective risk to the
     declared tier mapping, and rewrite the hand-authored vocabulary definitions after the table (`:61`, `:62`,
     `:64`, `:68`) so the tier definition names the declared field, the risk source is the declared tier mapping,
     and no `cfg.approval` map is named (REQ-002, REQ-007; `docs/22_mcp/mcp_01_tool_ownership_matrix.md`).
   - [ ] Rewrite the fail-safe row to state the registration-time rejection and the absent-tool `high`
     classification, keeping the `Fail-safe:` marker (REQ-002;
     `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md`).
   - [ ] Rewrite the trust-boundary rows at `:153` and `:162` to the declared-tier contract (REQ-002;
     `docs/91_security/security_01_architecture-and-trust-boundaries.md`).
   - [ ] Rewrite the risk-classification priority row to the declared tier and the existing escalation order,
     deferring to the canonical policy document (REQ-002; `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`).
   - [ ] Rewrite the git-server rows to the declared tier and the declared-tier risk floor (REQ-002;
     `docs/22_mcp/mcp_04_05_git.md`).
   - [ ] Rewrite the validator row so it names required keys and `allowed_tools` and states that a removed key
     is rejected as unknown (REQ-002; `docs/40_shared/shared_01_overview.md`).
3. **Phase 3: Tier-drift function rows**
   - [ ] Rewrite the shared-layer row to remove the opt-in gate and state the seed-versus-live comparison and
     the no-registry behavior (REQ-001;
     `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`).
   - [ ] Rewrite the three registry rows: the comparison basis, the actual callers, and the empty-list condition,
     stating that findings are a drift report only (REQ-001, REQ-009; `docs/22_mcp/mcp_03_02_tool-registry.md`).
4. **Phase 4: Instruction and inventory rows**
   - [ ] Remove the inventory row for the removed key and state the tier as the per-tool field each tool's
     producer declares (the tool definitions under `scripts/mcp_servers/`), deferring to the designated migration
     mapping row; `config/tool_catalog.toml` has no tier field, so the earlier "point at `tool_catalog.toml`" wording
     is not executable (REQ-003; `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`). Report the code mapping
     string `scripts/agent/production_config_validator.py:82`, which names `config/tool_catalog.toml` for a field the
     file does not carry, without changing it.
   - [ ] Replace the procedure steps that require a `config/agent.toml` entry with the declared-tier requirement
     enforced at registration (REQ-003; `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md`).
   - [ ] Replace the registration-procedure step 6 with the declared-tier requirement (REQ-003;
     `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md`).
   - [ ] Replace the server-addition checklist item with the declared-tier requirement (REQ-003;
     `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`).
   - [ ] Replace the pre-production checklist items that test entries in the removed map with the declared-tier
     check (REQ-003; `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`).
5. **Phase 5: Validation and deploy hand-off**
   - [ ] Run the gates listed in the Validation plan for the changed files, including
     `uv run python tools/run_validation_gates.py` (REQ-008).
   - [ ] After the change is committed and pushed, hand off to `skills/deploy/SKILL.md`; deploying is the user's
     decision and has an approval gate. `scripts/`, `docs/`, and `registry/` are rsynced, and
     `config/documentation_canonical_sources.toml` is not copied by `deploy/deploy.sh`, so no `deploy.sh` change
     is required (REQ-008).

### Release units
N/A: no release unit — every phase passes validation alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Unit, unchanged | `uv run ruff format --check scripts/agent/config_dataclasses.py`, `uv run ruff check scripts/agent/config_dataclasses.py`, `uv run python tools/check_docstrings.py`, `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_tool_policy.py` | Pass; the recorded baseline entry `tools/check_docstrings_baseline.txt:24` stays as recorded |
| `config/documentation_canonical_sources.toml` | Gate | `uv run python tools/check_canonical_source_registry.py`, `uv run python tools/check_canonical_document_prose.py`, `uv run python tools/check_config_comment_length.py` | Pass; no new WARNING finding from the note wording |
| `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | Gate | `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py --strict` | Pass; the generated block reports no drift |
| `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md` | Gate | `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_consistency.py --domain agent` | Pass; the `Fail-safe:` marker keeps the row out of the default-value restatement rule |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Gate | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py --strict` | Pass (no `--domain security` value exists) |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Gate | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass |
| `docs/22_mcp/mcp_04_05_git.md` | Gate | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass |
| `docs/40_shared/shared_01_overview.md` | Gate | `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_content_policy.py --strict` | Pass |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Gate | `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_content_policy.py --strict` | Pass |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Gate | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Gate | `uv run python tools/check_docs_content_policy.py --strict` (table row stays a table row) | Pass |
| `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` | Gate | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass |
| `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md` | Gate | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass |
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Gate | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass |
| `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | Gate | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass |
| Changed files, path-keyed gates | Single entry point | `uv run python tools/run_validation_gates.py` | Pass for the changed files (REQ-008) |
| `tests/agent/test_tool_approval_risk.py` | Unit, unchanged | `uv run pytest tests/agent/test_tool_approval_risk.py::test_removed_maps_are_unknown_keys_for_the_validator` | Pass unchanged (REQ-008, AC-003) |

## Risks
- **Risk**: a rewritten row reads as implementation history and trips
  `tools/check_docs_content_policy.py --strict` → **Mitigation**: state the current contract as fact, and keep
  removal wording only in the designated migration rows; run the strict gate after each phase.
- **Risk**: a rewritten row restates risk evaluation detail that the canonical source owns, producing a
  canonical-prose finding → **Mitigation**: name the declared tier and defer to
  `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`, the registered canonical policy document.
- **Risk**: editing `docs/22_mcp/mcp_01_tool_ownership_matrix.md` inside the generated block would create
  manifest-vs-block drift → **Mitigation**: the confirmed edit range is the hand-authored table (`:23-60`); the
  generated block `:84-99` is left untouched and checked with `generate_reference_table.py --check`.
- **Risk**: the note wording change alters subject extraction in
  `tools/check_canonical_document_prose.py` and produces a duplicate-subject finding → **Mitigation**: run the
  tool on the changed registry and keep the note's subject within the registered decision target.
- **Risk**: the Issue's literal `rg` acceptance criterion cannot be satisfied while its must-not-change rows
  name the keys as removed → **Mitigation**: verify with AC-001's interpretation and report the wording conflict
  (UNK-01); no change to the must-not-change rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: code comment and registry note | Completed | — | 20261202-193459 |  |
| 2 | Phase 2: approval-risk and safety-tier rows | Completed | — | 20261202-193459 |  |
| 3 | Phase 3: tier-drift function rows | Completed | — | 20261202-193459 |  |
| 4 | Phase 4: instruction and inventory rows | Completed | — | 20261202-193459 |  |
| 5 | Phase 5: validation and deploy hand-off | Completed | — | 20261202-193459 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-160608_01_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261202-160608_02_config_documentation_canonical_sources.toml.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261202-160608_03_docs_22_mcp_mcp_01_tool_ownership_matrix.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-160608_04_docs_23_agent_agent_06_03_tool-execution-and-approval-concurrency-safety.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-160608_05_docs_91_security_security_01_architecture-and-trust-boundaries.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-160608_06_docs_22_mcp_mcp_03_01_dispatch-and-routing.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-160608_07_docs_22_mcp_mcp_04_05_git.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-160608_08_docs_40_shared_shared_01_overview.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-160608_09_docs_40_shared_shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-160608_10_docs_22_mcp_mcp_03_02_tool-registry.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-160608_11_docs_22_mcp_mcp_06_01_configuration-file-inventory.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261202-160608_12_docs_22_mcp_mcp_03_05_lifecycle-and-new-server.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261202-160608_13_docs_22_mcp_mcp_06_11_new-tool-registration-procedure.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261202-160608_14_docs_22_mcp_mcp_06_12_new-mcp-server-addition-checklist.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261202-160608_15_docs_22_mcp_mcp_06_13_pre-production-fail-open-checklist.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-150936
- **Evidence revision**: 4cda37ed954ed022ed66872671380ca36fa295f2
- **Related target files**: `scripts/agent/config_dataclasses.py`, `config/documentation_canonical_sources.toml`, `docs/22_mcp/mcp_01_tool_ownership_matrix.md`, `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/22_mcp/mcp_04_05_git.md`, `docs/40_shared/shared_01_overview.md`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`, `docs/22_mcp/mcp_03_02_tool-registry.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md`, `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md`, `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`, `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem (`shared_03_02...:48` opt-in gate claim) | `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | 3 (Phase 3) | AC-001 | `check_docs_consistency.py --domain shared`, `check_docs_content_policy.py --strict` | Explicit in issue |
| REQ-001 | Problem (`mcp_03_02...:59-61` functions reading the map) | `docs/22_mcp/mcp_03_02_tool-registry.md` | 3 (Phase 3) | AC-001 | `check_docs_consistency.py --domain mcp`, `tests/shared/test_tool_safety_tiers.py` | Explicit in issue |
| REQ-002 | Problem (approval column `:26,27,35,36`; additional same-class rows `:40-43`, `:61`, `:62`, `:64`, `:68` per UNK-03 and this cycle's re-verification) | `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | 2 (Phase 2) | AC-001, AC-004 | `check_docs_content_policy.py --strict`, `check_docs_structure.py` | Explicit in issue |
| REQ-002 | Problem (`agent_06_03...:67` startup-rejection row) | `docs/23_agent/agent_06_03_tool-execution-and-approval-concurrency-safety.md` | 2 (Phase 2) | AC-001 | `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain agent` | Explicit in issue |
| REQ-002 | Problem (`security_01...:153`, `:162`) | `docs/91_security/security_01_architecture-and-trust-boundaries.md` | 2 (Phase 2) | AC-001 | `check_docs_quality.py`, `check_docs_content_policy.py --strict` | Explicit in issue |
| REQ-002 | Step 2 scan (`mcp_03_01...:158` priority chain), same-class per UNK-03 | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | 2 (Phase 2) | AC-001 | `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain mcp` | Derived from confirmed evidence |
| REQ-002 | Step 2 scan (`mcp_04_05_git.md:23`, `:109`), same-class per UNK-03 | `docs/22_mcp/mcp_04_05_git.md` | 2 (Phase 2) | AC-001 | `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain mcp` | Derived from confirmed evidence |
| REQ-002 | Problem (`shared_01_overview.md:142` validator row) | `docs/40_shared/shared_01_overview.md` | 2 (Phase 2) | AC-001 | `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain shared` | Explicit in issue |
| REQ-003 | Step 2 scan (`mcp_06_01...:39` inventory row), same-class per UNK-03 | `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | 4 (Phase 4) | AC-001 | `check_docs_content_policy.py --strict` | Derived from confirmed evidence |
| REQ-003 | Problem (`mcp_03_05...:40,53,75` procedure steps) | `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` | 4 (Phase 4) | AC-001 | `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain mcp` | Explicit in issue |
| REQ-003 | Step 2 scan (`mcp_06_11...:36` step 6), same-class per UNK-03 | `docs/22_mcp/mcp_06_11_new-tool-registration-procedure.md` | 4 (Phase 4) | AC-001 | `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain mcp` | Derived from confirmed evidence |
| REQ-003 | Problem (`mcp_06_12...:24` checklist item) | `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | 4 (Phase 4) | AC-001 | `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain mcp` | Explicit in issue |
| REQ-003 | Step 2 scan (`mcp_06_13...:23-24`), same-class per UNK-03 | `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` | 4 (Phase 4) | AC-001 | `check_docs_content_policy.py --strict`, `check_docs_consistency.py --domain mcp` | Derived from confirmed evidence |
| REQ-004 | Problem (`documentation_canonical_sources.toml:113` note) | `config/documentation_canonical_sources.toml` | 1 (Phase 1) | AC-001, AC-002 | `check_canonical_source_registry.py`, `check_config_comment_length.py` | Explicit in issue |
| REQ-005 | Problem (`config_dataclasses.py:187` comment) | `scripts/agent/config_dataclasses.py` | 1 (Phase 1) | AC-005 | `ruff check`, `check_docstrings.py`, `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-006 | Rows that are already correct and must not be changed; `registry/manifests/agent_config_migration.yaml:6,9` | N/A: preservation requirement over Reference Files, no target row | 2, 3, 4 | AC-001 | `check_docs_content_policy.py --strict` (historical-marker rule) | Explicit in issue |
| REQ-007 | Unresolved Questions resolved by Step 2: hand-authored table `:23-60`, generated block `:84-99` | `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | 2 (Phase 2) | AC-004 | `generate_reference_table.py --check` | Confirmed by repository evidence |
| REQ-008 | Testing Expectations | N/A: cross-cutting gate requirement; the named test is a Reference File row | 5 (Phase 5) | AC-002, AC-003 | `run_validation_gates.py`, `pytest tests/agent/test_tool_approval_risk.py::test_removed_maps_are_unknown_keys_for_the_validator` | Explicit in issue |
| REQ-009 | Step 2 caller scan: no production caller of `check_unknown_tool_safety_tiers()` | `docs/22_mcp/mcp_03_02_tool-registry.md` | 3 (Phase 3) | AC-006 | `tests/shared/test_tool_safety_tiers.py`, `tests/agent/services/test_routing_drift.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-160608 -->
