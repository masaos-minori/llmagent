## Goal
- Make one MDQ keyword vocabulary decide MDQ and validate MDQ, execute the approved ADR-019 merge of `mdq_rag_classifier.py` into `mode_classification.py`, and make the documented `mdq_rag_mode` config override actually readable from configuration.

## Priority
Medium

## Scope
- **In-Scope**: the single vocabulary definition in `scripts/agent/mode_classification.py`; the ADR-019 merge and the module deletion; the import-graph re-scan and `lint-imports` run the ADR requires; the config field, the shipped key, the field-registry entry, and the builder read; the docs citations ADR-019 names; the docstring baseline row; the affected tests.
- **Out-of-Scope**: the MDQ/RAG boundary semantics themselves; RAG hint injection downstream of mode choice; other ADR-019 candidates; the `/mdq` slash command (stays removed).
- **Dependencies**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` — the approved candidate and its merge conditions; `issues/done/20261014-095505_mdq001_remove-the-mdq-slash-command.md` (landed) — the verified reason the classifier module survived as a separate module until now. No open Plan or Issue dependency.

## Background
Verified at current source:
- `scripts/agent/mdq_rag_classifier.py` holds the 11-term `_MDQ_KEYWORDS` (`:20-32`) and `classify_query` (`:35-42`), `resolve_mode` (`:45-52`), `MdqRagMode` (`:12-16`), fan-in 1 (only `mode_classification.py:8` imports it), 1317 B, listed as an approved ADR-019 merge candidate at `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:235`.
- `scripts/agent/mode_classification.py` holds the 5-term `_MDQ_KEYWORDS` (`:12-14`) and `_validate_classification` (`:20-34`), which returns False and logs "MDQ classification may be incorrect: no structural keywords found" for a classifier-derived MDQ result whose query matches only classifier-only terms (`"table of contents"`, `"toc"`, `"heading"`, `".md"`, `"formatting"`, `"hierarchy"`, `"section"`). `classify_and_inject_mode` then overrides to the RAG hint (`:65-69`). The two sets overlap only on `"structure"` and `"outline"`.
- The same function reads the override via `getattr(ctx.cfg, "mdq_rag_mode", None)` (`:49`); `AgentConfig` (`scripts/agent/config_dataclasses.py:441-492`) declares no such field and `config/agent.toml` has no such key, so in production the read is always `None` and the documented prioritized path is inert. Tests pass because the fixture assigns the attribute on a `MagicMock` (`tests/agent/test_mode_classification.py:21-24`), which masks the missing field.
- `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:108` documents the override as prioritized; `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md:94` `:106` `:108` cite the classifier module and the validation fallback; `docs/01_overview/overview_01_02-arch-pipelines.md:61` cites the module path; `registry/manifests/agent_api.yaml:505-515` and `docs/23_agent/agent_13_reference-api-generated.md:117` carry its API entries; `tools/check_docstrings_baseline.txt:36` carries its baseline row.
- Step 2 finding the Issue does not state: the two vocabularies overlap only on `"structure"` and `"outline"`, so a vocabulary decision must preserve both sides' behavior, not just the classifier's. `agent_08_01` already documents the top-level key row shape (`pending_timeout_minutes`, `:154`, `[RESTART]`), and top-level dataclass fields are rendered back into the reload payload by `config_builders.agent_config_payload` (`:298-304`).

## Problem
A structurally worded query the classifier correctly identifies is silently downgraded to the RAG hint by a narrower vocabulary owned by a different module, and the operator-facing config escape hatch documented for mode control cannot be exercised at all because the field does not exist. Two vocabularies in one turn path will keep drifting, and the docs overstate a live config feature.

## Reason for Change
The merge that fixes the vocabulary split is already an approved, recorded candidate; this finding supplies the behavioral evidence the merge was decided without. The dead config read is a doc/code mismatch `check_docs_consistency.py` does not cover.

## Implementation Intent
Recorded decisions (proceeding on recommendations; owner may override — see Unknowns):
- Vocabulary: one frozen set in `mode_classification.py` used by both classification and validation, taking the union of the two sets so both sides' current behavior is preserved — the 11-term shipped classifier set plus the three validator-only terms (`"schema"`, `"definition"`, `"reference"`). This is the only decision consistent with the Issue's constraint that queries both vocabularies agree on must not change, because a pure 11-term set would change validation behavior for validator-only queries.
- Config override: make it real — add `mdq_rag_mode` to `AgentConfig`, read it from `agent.toml` through the same `_get_or_default` top-level pattern `config_builders.py` uses for `pending_timeout_minutes`, add the key to `config/agent.toml` with the default `"auto"`, and classify it `[RESTART]` (startup-only) in the config docs; add a `CONFIG_FIELD_REGISTRY` entry with `hot_reloadable=False` so the reload path treats the name as known rather than unknown. `getattr` is replaced by direct field access, per `rules/coding.md` type-coercion policy.
- With one vocabulary, the MDQ branch of `_validate_classification` can no longer disagree with a classifier-derived MDQ result; the validation pass keeps its RAG branch and its config-override behavior, and the surviving role is recorded in the module docstring (the classifier's rationale is recorded there before deletion, per the Issue's constraint). If the owner decides the validation pass itself is redundant, that is a separate decision outside this Plan.

## Requirements
- `REQ-001`: One `_MDQ_KEYWORDS` definition exists under `scripts/agent` and both classification and validation read it; `mdq_rag_classifier.py` is merged into `mode_classification.py` and deleted, with the merged module recording the classifier's docstring rationale.
- `REQ-002`: Behavior for queries both vocabularies agree on (`"structure"`, `"outline"`) is unchanged, and the union keeps the classifier side's current MDQ decisions and the validator side's current keyword acceptance for `schema`/`definition`/`reference`.
- `REQ-003`: `mdq_rag_mode` is a real typed config field read from `config/agent.toml`; the code no longer reads it through `getattr`, and the documented prioritized path matches the shipped behavior.
- `REQ-004`: Every citation ADR-019 requires is updated in the same change (docs, manifest, generated API inventory, docstring baseline), and the import-graph re-scan plus `lint-imports` pass before code changes per the ADR's conditions.
- `REQ-005`: A test asserts a `"table of contents"`-style query keeps the MDQ mode end-to-end through `classify_and_inject_mode`, and a test asserts the config override path through the builder.
- `REQ-006`: The `/mdq` slash command stays removed; targeted tests pass and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Implementation Target Files
**Freeze status**: Draft

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/mode_classification.py` | Modify: absorb `classify_query`, `resolve_mode`, `MdqRagMode`, one vocabulary, record the classifier rationale in the module docstring; replace the `getattr` read with direct field access | REQ-001; REQ-003; the merge target and the only consumer of the vocabulary today | REQ-001; REQ-003; REQ-004 | `scripts/agent/mode_classification.py:8` `:12-14` `:20-34` `:49` (checked in Step 2) | `tests/agent/test_mode_classification.py` | Verified |
| `scripts/agent/mdq_rag_classifier.py` | Delete: merged away; the rationale recorded in the merged module before deletion | REQ-001; approved ADR-019 candidate, fan-in 1 | REQ-001; REQ-004 | ADR-019 row `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:235`; importer `scripts/agent/mode_classification.py:8` (checked in Step 2) | `tests/agent/test_mode_classification.py` (import updated first, per the ADR's deletion condition) | Verified |
| `scripts/agent/config_dataclasses.py` | Modify: add `mdq_rag_mode: str = "auto"` as a top-level `AgentConfig` field | REQ-003; no such field exists (`:441-492`) | REQ-003 | `scripts/agent/config_dataclasses.py:441-492` (checked in Step 2) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_builders.py` | Modify: read `mdq_rag_mode` through `_get_or_default` in `_assemble_agent_config`; confirm the top-level field stays rendered by `agent_config_payload` | REQ-003; the builder is the only path that maps the config mapping to `AgentConfig` | REQ-003 | `scripts/agent/config_builders.py:215-235` (`pending_timeout_minutes` pattern), `:298-304` (payload rendering) (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify: add the `mdq_rag_mode` entry with `hot_reloadable=False` so the reload path knows the name | REQ-003; a field with no registry entry is unknown to the reload path | REQ-003 | `scripts/agent/services/config_field_registry.py:99` (`hot_reloadable` field), entry shape `:394-400` (checked in Step 2) | `tests/agent/services/test_config_reload_parity.py` (`test_every_registry_entry_is_covered_by_the_table`, `:560`) | Verified |
| `config/agent.toml` | Modify: add `mdq_rag_mode = "auto"` in the agent-config section | REQ-003; the documented override has no shipped key | REQ-003 | `config/agent.toml` top-level key block `:9-20` (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/test_mode_classification.py` | Modify: move the import to `agent.mode_classification`; add the end-to-end `"table of contents"` assertion (classification and validation agree through the shared set); keep the existing pins green | REQ-001; REQ-005; the fixture assigns `mdq_rag_mode` on a `MagicMock` (`:21-24`), which masks the missing field | REQ-001; REQ-005 | `tests/agent/test_mode_classification.py:12` `:21-24` `:53-125` (checked in Step 2) | itself | Verified |
| `tests/agent/test_config_builders.py` | Modify: add the key test (default `"auto"` from the mapping; a non-`"auto"` value applied); keep the payload round-trip green | REQ-003; REQ-005 | REQ-003; REQ-005 | `tests/agent/test_config_builders.py` builder tests (consumer scan, Step 3) | itself | Verified |
| `tests/agent/services/test_config_reload_parity.py` | Modify: add the `mdq_rag_mode` row to the startup-only row group so `test_every_registry_entry_is_covered_by_the_table` stays green | REQ-003; a new registry entry must join the right row group | REQ-003 | `tests/agent/services/test_config_reload_parity.py:560` (`test_every_registry_entry_is_covered_by_the_table`, checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md` | Modify: update the classifier path citations (`:94` `:106`) to the merged module and align the validation-fallback sentence (`:108`) with the single set | REQ-004; ADR-019 names this page; the sentence describes a heuristic that can no longer disagree on the MDQ branch | REQ-004 | `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md:94` `:106` `:108` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` (boundary semantics, unchanged) | Verified |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Modify: the `mdq_rag_mode` sentence (`:108`) states the shipped decision (the field exists, default `"auto"`, startup-only) | REQ-003; the page currently documents an inert feature | REQ-003; REQ-004 | `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:108` (checked in Step 2) | `check_docs_consistency.py --domain agent` | Verified |
| `docs/01_overview/overview_01_02-arch-pipelines.md` | Modify: update the module path citation (`:61`) to `agent/mode_classification.py` | REQ-004; ADR-019 names this page | REQ-004 | `docs/01_overview/overview_01_02-arch-pipelines.md:61` (checked in Step 2) | `check_docs_consistency.py --domain overview` | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify: add the `mdq_rag_mode` key row in the agent-config table with reload class `[RESTART]` | REQ-003; the key inventory is the doc contract for a new config key | REQ-003 | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:154` (row shape, checked in Step 2) | `check_docs_consistency.py --domain agent` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify (regenerated): the generated rows for the deleted module (`:117`) are removed and the merged module's rows added through `tools/generate_reference_table.py` from the manifest | REQ-004; ADR-019 names this page | REQ-004 | `docs/23_agent/agent_13_reference-api-generated.md:117`; `registry/manifests/agent_api.yaml:505-515` (checked in Step 2) | `check_docs_consistency.py --domain agent` | Verified |
| `registry/manifests/agent_api.yaml` | Modify: replace the deleted module's entries (`:505-515`) with the merged module's entries | REQ-004; the manifest is the source of the generated inventory | REQ-004 | `registry/manifests/agent_api.yaml:505-515` (checked in Step 2) | `tools/_contract_manifests.py` contract tests | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the deleted module's baseline row (`:36`, `missing separator`) | REQ-004; the baseline is stale for a deleted module | REQ-004 | `tools/check_docstrings_baseline.txt:36` (checked in Step 2) | `tools/check_docstrings.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | The approved candidate and its conditions (docs-cited candidate, import-graph re-scan, `lint-imports` before code changes, test-cited module updated first) | REQ-001; REQ-004 |
| `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` | Pins the MDQ/RAG boundary the classifier routes within; must stay green after the merge | REQ-006 |
| `scripts/shared/config_validator.py` | Behavior reference for how a config key is validated and how an unknown key is reported (`:237`) | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg "_MDQ_KEYWORDS" scripts/agent` shows one definition; `scripts/agent/mdq_rag_classifier.py` no longer exists.
- AC-2 (REQ-002): Query behavior for the shared terms is unchanged; a `"table of contents"` query keeps the MDQ hint end-to-end.
- AC-3 (REQ-003): `config/agent.toml` carries `mdq_rag_mode` and the override path is tested through the builder; no `getattr`-based config read remains in `mode_classification.py`.
- AC-4 (REQ-004): `uv run python tools/check_docs_consistency.py --domain agent` and the `agent_13` regeneration report no drift; `uv run lint-imports` and the import-graph scan pass.
- AC-5 (REQ-006): Targeted tests pass; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Tests
- REQ-005: targeted pytest on `tests/agent/test_mode_classification.py` (import move plus the new end-to-end case) and `tests/agent/test_config_builders.py` (the new key case plus the payload round trip). No full-suite run.
- REQ-004: `tests/agent/services/test_config_reload_parity.py` targeted run for the registry row; `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` targeted run for the unchanged boundary.
- Pins checked in Step 3: `test_config_override_takes_precedence_over_query_content` `:83` stays green once the field is real; `test_command_registry_consistency.py` `/mdq` removal pins stay green; the testmon candidates for the deleted module (`tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py`, `tests/agent/workflow/test_no_workflow_bypass.py`, `test_adapter_store_ownership.py`, `test_session_diagnostics_wiring.py`) execute the merged module through `classify_and_inject_mode` and must be re-run as part of the targeted set.
- REQ-006: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.

## Documentation Impact
Required (the Issue's Documentation Impact section): the three doc citations ADR-019 names (`docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`, `docs/01_overview/overview_01_02-arch-pipelines.md`, `docs/23_agent/agent_13_reference-api-generated.md`), the turn-flow overview's `mdq_rag_mode` sentence, and the agent-config key inventory row in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, all in the same change. Target docs named via `docs/00_index.md`'s "Document References by Task" mapping (Agent, MCP, Overview, config-loading rows). `agent_13` is regenerated by `tools/generate_reference_table.py` from `registry/manifests/agent_api.yaml`, not hand-edited.

## Assumptions
- The union vocabulary is the decision that satisfies the Issue's non-change constraint for the overlapping terms while preserving the validator's current keyword acceptance; recorded as UNK-01 because the Issue names the owner as the decider.
- `mdq_rag_mode` is startup-only (`[RESTART]`), matching the docs' treatment of top-level agent keys such as `pending_timeout_minutes`; the registry entry is added with `hot_reloadable=False` so the reload path reports the name as known. If the owner wants it hot-reloadable, the registry entry's flag and the docs row change together.
- The module-size gate applies to `scripts/` only (`rules/tool-gates.md`), so the merged module (2776 B + roughly 1.2 kB) is far below the gate; `tests/agent/test_config_builders.py` is over 32768 B but is not a `scripts/` module.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which keyword vocabulary is canonical (11-term classifier set, 5-term validator set, or their union) — `Needs confirmation`, owner decision | No recorded decision | Owner decision. Recommended: the union, because it is the only option that keeps both sides' current behavior for the terms each side owns; a pure 11-term set changes validation behavior for `schema`/`definition`/`reference`, a pure 5-term set changes classification behavior for the classifier-only terms | False |
| UNK-02 | Whether the `mdq_rag_mode` override should be made real or removed from code and docs together | No recorded decision | Owner decision. Recommended: make it real, because the feature is already documented as an operator escape hatch for deterministic routing (`mcp_05_04 :96`); removal requires deleting the documented claim plus the test fixture shape that currently simulates it | False |
| UNK-03 | Whether the reload class of `mdq_rag_mode` is `[RESTART]` or hot-reloadable | No recorded decision for this key | Owner decision. Recommended: `[RESTART]` (see Assumptions); the registry entry records the choice | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/mode_classification.py` | Modify | Medium: single vocabulary owner; behavior changes for queries matching only one side terms; module absorbs the classifier functions | 0 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/mdq_rag_classifier.py` | Delete | Medium: module deleted; symbols move to the single consumer, docs/manifest/baseline citations must be updated in the same change | 0 | High (75% single author) | not applicable (rsynced) |
| `scripts/agent/config_dataclasses.py` | Modify | Low: one new top-level field; field-iterating payload and config tests cover it generically | 19 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/config_builders.py` | Modify | Low: one added key read following the existing top-level pattern | 11 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | Low: one added entry; the parity table test must gain the row | 13 | High (100% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Medium: config sync to /opt/llm/config; new startup-only key requires an agent restart to take effect | 19 | High (98% single author) | existing cp line at deploy/deploy.sh:155; no change needed |
| `tests/agent/test_mode_classification.py` | Modify | Low: import move plus one new end-to-end case | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | Low: one new key case | 19 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Low: one new row group entry | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md` | Modify | Low: citation lines and one validation-fallback sentence | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Modify | Low: one sentence describing the shipped config decision | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/01_overview/overview_01_02-arch-pipelines.md` | Modify | Low: citation line only | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low: one key-inventory row | 15 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low: regenerated rows from the manifest | 38 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Medium: source of the generated API inventory; contract tests read the module entries | 62 | High (100% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low: one stale baseline row removal | 21 | High (100% single author) | not applicable (not rsynced) |

## Design
- Architecture (Step 3 Path B, 16 targets: 15 modify, 1 delete): the classifier's behavior moves into the module that already owns validation, so the turn path has one vocabulary owner and no cross-module vocabulary drift. Import graph: one edge removed (`agent.mode_classification` → `agent.mdq_rag_classifier`), no new runtime edge; `mode_classification.py` gains a typed reference to `AgentConfig` for the field read, which follows the existing `agent.context` → `agent.config_builders` producer edge already present (`mode_classification.py:7` imports `agent.context` at runtime); the module stays in the `agent` layer, so no cross-layer direction change. ADR-019 requires the import-graph scan re-run (`tools/scan_import_graph.py`) and a passing `uv run lint-imports` before code changes; both pass at HEAD (checked in Step 3, contracts 10 kept, 0 broken).
- Consumer scan (`_MDQ_KEYWORDS` via `tools/scan_change_consumers.py`): 4 `scripts/` candidates — both become target rows; 2 patch-or-import candidates — `test_mode_classification.py` becomes a row; 12 testmon candidates across 6 suites — recorded in Tests, executed in the targeted set, no code change needed (they reach the vocabulary only through `classify_and_inject_mode`). `resolve_mode` / `MdqRagMode` scan: only `mode_classification.py` and `test_mode_classification.py` consume them, so the merge has no other consumer.
- Predictable fallout: merged module roughly 4 kB against the 32768 B gate; `config_dataclasses.py` 20225 B, headroom 12543 B; `config_field_registry.py` 15853 B. The docs baseline row removal is required by the stale-entry failure mode of `check_docstrings.py`. Pinned counts covered in Tests.
- Historical analysis (30-day churn, from `tools/fill_affected_areas.py`): `registry/manifests/agent_api.yaml` 62, `agent_13` 38, `check_docstrings_baseline.txt` 21, `config_dataclasses.py` / `config/agent.toml` / `test_config_builders.py` 19, `agent_08_01` 15, `config_field_registry.py` 13, `config_builders.py` 11, `test_config_reload_parity.py` 9, `mcp_05_04` 4, `agent_03_01` 1, `mode_classification.py` / `mdq_rag_classifier.py` / `test_mode_classification.py` / `overview_01_02` 0.
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. Persisted-schema check: not applicable. `config/agent.toml` is synced to `/opt/llm/config` by `deploy/deploy.sh`; the new key is read at startup, so an agent restart is required for it to take effect in production (recorded in the deploy hand-off step).

## Implementation steps
1. **Phase 1: ADR-019 pre-conditions**
   - [ ] Re-run the import-graph scan (`uv run python tools/scan_import_graph.py`) and `uv run lint-imports` for the planned merge; record the results before touching code (REQ-004).
2. **Phase 2: Vocabulary merge**
   - [ ] Fold `classify_query`, `resolve_mode`, and `MdqRagMode` into `mode_classification.py` with the single frozen vocabulary, record the classifier rationale in the module docstring, and move the test import; delete `scripts/agent/mdq_rag_classifier.py` (REQ-001; REQ-002; `scripts/agent/mode_classification.py`, `scripts/agent/mdq_rag_classifier.py`, `tests/agent/test_mode_classification.py`).
3. **Phase 3: Config override**
   - [ ] Add the `AgentConfig` field, the builder read, the registry entry, and the shipped key (REQ-003; `scripts/agent/config_dataclasses.py`, `scripts/agent/config_builders.py`, `scripts/agent/services/config_field_registry.py`, `config/agent.toml`); replace the `getattr` read with direct field access (REQ-003; `scripts/agent/mode_classification.py`).
4. **Phase 4: Documentation and manifest**
   - [ ] Update the ADR-019-cited doc references, the `mdq_rag_mode` sentence, and the agent-config key row; update the manifest and regenerate the API inventory; remove the stale docstring baseline row (REQ-004; `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/01_overview/overview_01_02-arch-pipelines.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_13_reference-api-generated.md`, `registry/manifests/agent_api.yaml`, `tools/check_docstrings_baseline.txt`).
5. **Phase 5: Tests**
   - [ ] Add the end-to-end `"table of contents"` case and the builder key case; re-run the pinned suites (REQ-005; `tests/agent/test_mode_classification.py`, `tests/agent/test_config_builders.py`, `tests/agent/services/test_config_reload_parity.py`, `tests/mcp_servers/mdq/test_mdq_rag_boundary.py`).
6. **Phase 6: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); `config/agent.toml` is synced to `/opt/llm/config` and the new startup-only key needs an agent restart to take effect (REQ-003; `config/agent.toml`), then run the targeted pytest set and the fast validation gates for the changed files, including `check_docs_consistency.py --domain agent` and the mypy form named by AC-5 (REQ-004; REQ-006; all target files).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Import graph before code change | Static/architecture gate | `uv run python tools/scan_import_graph.py` and `uv run lint-imports` | Pass with the merge; one edge removed, no new edge |
| `scripts/agent/mode_classification.py` + deleted module | Unit | `uv run pytest tests/agent/test_mode_classification.py` | Import move green; the new `"table of contents"` case asserts the MDQ hint end-to-end |
| Config field, builder, registry | Unit | `uv run pytest tests/agent/test_config_builders.py tests/agent/services/test_config_reload_parity.py` | Default `"auto"`; a non-`"auto"` value applied; registry row covered by the table |
| Boundary semantics | Integration | `uv run pytest tests/mcp_servers/mdq/test_mdq_rag_boundary.py` | Unchanged boundary pins green |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean; mypy reports no new finding; docs consistency clean for `agent` and `overview`; `agent_13` regeneration reports no drift; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: the union vocabulary changes behavior for queries that only the validator side matched, so the Issue's "no change for agreed queries" constraint is satisfied but the non-agreed queries shift in the validator's favor → **Mitigation**: recorded as UNK-01 with the recommendation; the new end-to-end test pins the classifier side, and the existing pins at `test_mode_classification.py:53` `:63` `:74` `:83` pin the other shapes.
- **Risk**: tests set `mdq_rag_mode` on a `MagicMock`, so a real field is not covered until the builder test is added → **Mitigation**: REQ-005's builder key case is the coverage for the real field; the fixture keeps the mock shape only for the classification tests.
- **Risk**: the config key is startup-only, so an operator setting it expects hot reload to apply will not see it take effect → **Mitigation**: the docs row states `[RESTART]`, and the registry entry declares `hot_reloadable=False`, so the reload path reports the name as startup-only rather than unknown.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | ADR-019 pre-conditions: import-graph scan and lint-imports | Pending | — | — | |
| 2 | Vocabulary merge and module deletion | Pending | — | — | |
| 3 | Config field, builder read, registry entry, shipped key | Pending | — | — | |
| 4 | Docs, manifest, generated inventory, baseline row | Pending | — | — | |
| 5 | Tests | Pending | — | — | |
| 6 | Deploy hand-off and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-102614
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/mode_classification.py`, `scripts/agent/mdq_rag_classifier.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_builders.py`, `scripts/agent/services/config_field_registry.py`, `config/agent.toml`, `tests/agent/test_mode_classification.py`, `tests/agent/test_config_builders.py`, `tests/agent/services/test_config_reload_parity.py`, `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/01_overview/overview_01_02-arch-pipelines.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_13_reference-api-generated.md`, `registry/manifests/agent_api.yaml`, `tools/check_docstrings_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; two definitions verified at `scripts/agent/mdq_rag_classifier.py:20` and `scripts/agent/mode_classification.py:12`; ADR row `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:235` | `scripts/agent/mode_classification.py`, `scripts/agent/mdq_rag_classifier.py` | Phase 2 | AC-1 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-002 | Constraints; overlap verified as `structure`/`outline` only, validator-only terms verified at `mode_classification.py:13` | `scripts/agent/mode_classification.py` | Phase 2 | AC-2 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-003 | Required Changes; `getattr` read verified at `mode_classification.py:49`, field absence verified at `config_dataclasses.py:441-492`, key absence verified in `config/agent.toml` | `scripts/agent/config_dataclasses.py`, `scripts/agent/config_builders.py`, `scripts/agent/services/config_field_registry.py`, `config/agent.toml` | Phase 3 | AC-3 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-004 | Constraints + Acceptance Criteria; citations verified at `mcp_05_04 :94 :106`, `overview_01_02 :61`, `agent_api.yaml:505-515`, `agent_13 :117`, baseline `:36` | docs/manifest/baseline rows | Phase 4 | AC-4 | Validation plan row 5 | Confirmed by repository evidence |
| REQ-005 | Acceptance Criteria + Testing Expectations; `MagicMock` masking verified at `tests/agent/test_mode_classification.py:21-24` | `tests/agent/test_mode_classification.py`, `tests/agent/test_config_builders.py` | Phase 5 | AC-2, AC-3 | Validation plan rows 2, 3 | Confirmed by repository evidence |
| REQ-006 | Constraints; `/mdq` removal pins in `tests/agent/commands/test_command_registry_consistency.py`; `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` exists | `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` | Phase 5 | AC-5 | Validation plan row 4 | Explicit in issue |
