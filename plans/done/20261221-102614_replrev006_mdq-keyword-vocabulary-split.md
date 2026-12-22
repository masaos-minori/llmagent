## Goal
- Make one MDQ keyword vocabulary decide MDQ and validate MDQ, execute the approved ADR-019 merge of `mdq_rag_classifier.py` into `mode_classification.py`, and make the documented `mdq_rag_mode` config override readable from configuration and honored when it is set.

## Priority
Medium

## Scope
- **In-Scope**: the single vocabulary definition in `scripts/agent/mode_classification.py`; the ADR-019 merge and the module deletion; the import-graph re-scan and `lint-imports` run the ADR requires; the config field, the shipped key, the builder read, and the load-time value check; the validation pass no longer second-guesses an explicit override; the docs citations ADR-019 names; the docstring baseline row; the affected tests.
- **Out-of-Scope**: the MDQ/RAG boundary semantics themselves; RAG hint injection downstream of mode choice; other ADR-019 candidates; the `/mdq` slash command (stays removed).
- **Dependencies**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` — the approved candidate and its merge conditions; `issues/done/20261014-095505_mdq001_remove-the-mdq-slash-command.md` (landed) — the verified reason the classifier module survived as a separate module until now. No open Plan or Issue dependency; overlaps with other Frozen Plans are judged after freezing.

## Background
Verified at current source:
- `scripts/agent/mdq_rag_classifier.py` holds the 11-term `_MDQ_KEYWORDS` (`:20-32`) and `classify_query` (`:35-42`), `resolve_mode` (`:45-52`), `MdqRagMode` (`:12-16`), fan-in 1 (only `mode_classification.py:8` imports it), 1317 B.
- The module is listed as an approved ADR-019 merge candidate at `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:235` (the ADR table row; it does not cite the keyword sets).
- `scripts/agent/mode_classification.py` holds the 5-term `_MDQ_KEYWORDS` (`:12-14`) and `_validate_classification` (`:20-34`), which returns False and logs "MDQ classification may be incorrect: no structural keywords found" for a classifier-derived MDQ result whose query matches only classifier-only terms (`"table of contents"`, `"toc"`, `"heading"`, `".md"`, `"formatting"`, `"hierarchy"`, `"section"`). `classify_and_inject_mode` then overrides to the RAG hint (`:65-69`). The two sets overlap only on `"structure"` and `"outline"`.
- The same function reads the override via `getattr(ctx.cfg, "mdq_rag_mode", None)` (`:49`); `AgentConfig` (`scripts/agent/config_dataclasses.py:441-492`) declares no such field and `config/agent.toml` has no such key, so in production the read is always `None` and the documented prioritized path is inert. Tests pass because the fixture assigns the attribute on a `MagicMock` (`tests/agent/test_mode_classification.py:21-24`), which masks the missing field.
- `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:108` documents the override as prioritized; `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md:94` `:106` `:108` cite the classifier module and the validation fallback; `docs/01_overview/overview_01_02-arch-pipelines.md:61` cites the module path; `registry/manifests/agent_api.yaml:516-530` and `docs/23_agent/agent_13_reference-api-generated.md:117` carry its API entries; `tools/check_docstrings_baseline.txt:36` carries its baseline row.
- The two vocabularies overlap only on `"structure"` and `"outline"`. `agent_08_01` already documents the top-level key row shape (`pending_timeout_minutes`, `:154`, `[RESTART]`), and top-level dataclass fields are rendered back into the reload payload by `config_builders.agent_config_payload` (`:298-304`).

Step 3a findings that change the Plan (each verified against source; enumeration run on the three candidate vocabularies):
- The first draft's union vocabulary is not behavior-preserving. Routing today is the classifier's 11-term hit AND the validator's 5-term hit, so a query reaches the MDQ hint only when it matches both. A pure 11-term set differs from today only for queries that match a classifier-only term (`"table of contents"`, `"toc"`, `"heading"`, `".md"`, `"formatting"`, `"hierarchy"`, `"section"`), which is the intended fix. The union additionally turns queries that mention only `"reference"`, `"definition"`, or `"schema"` into MDQ ones (for example "explain the reference implementation"), which today get the RAG hint. The 5-term validator-only terms never matter for a classifier-derived MDQ result, because that result already contains an 11-term hit. The 11-term set is therefore the single vocabulary that keeps every currently agreed decision and fixes only the documented downgrade; the Issue itself names it as the behavior the classifier ships.
- Making the override real exposes a second defect: with `mdq_rag_mode = "mdq"`, `resolve_mode` returns MDQ, then `_validate_classification` rejects any query without a vocabulary term and `classify_and_inject_mode` replaces the hint with the RAG one (`mode_classification.py:65-69`). The documented "prioritized" and deterministic-routing claims (`agent_03_01:108`, `mcp_05_04:96` `:106`) would still be false for `"mdq"`. Existing tests pin only the `"rag"` override (`test_mode_classification.py:83`), so they cannot see it. The RAG branch of the validation pass is a no-op in effect (a RAG result falls back to RAG), so only the MDQ branch matters.
- The first draft's registry rows are wrong. `CONFIG_FIELD_REGISTRY` entries are section-scoped: `classify_startup_only_fields` reads `getattr(getattr(candidate, entry.section_path), entry.name)` (`config_outcome_classification.py:111-112`) and the section paths are `llm`, `tool`, `approval`, `memory`, `repository_context`, `capacity`. A top-level field has no section and an entry for it would raise at `/reload`. The precedent `pending_timeout_minutes` has no registry entry, and `agent_08_01:104-112` defines exactly this case as `[RESTART]` (not a registry entry; `/reload` reports nothing and the running object keeps the build-time value). The two registry/parity rows are removed.
- The production validator derives its known top-level keys from the `AgentConfig` fields (`production_config_validator.py:153`, `:409-413`), so adding the field also makes the key accepted in production; it validates no value, and `resolve_mode` silently ignores an unknown string. A typo such as `mdq_rag_mode = "mdc"` would be inert without any report. The sibling rule `_pending_timeout_error` (`:228-240`, called at `:318`) is the pattern for a load-time value check.

## Problem
A structurally worded query the classifier correctly identifies is silently downgraded to the RAG hint by a narrower vocabulary owned by a different module, and the operator-facing config escape hatch documented for mode control cannot be exercised at all because the field does not exist. Two vocabularies in one turn path will keep drifting, and the docs overstate a live config feature.

## Reason for Change
The merge that fixes the vocabulary split is already an approved, recorded candidate; this finding supplies the behavioral evidence the merge was decided without. The dead config read is a doc/code mismatch `check_docs_consistency.py` does not cover.

## Implementation Intent
Recorded decisions (proceeding on recommendations; owner may override — see Unknowns):
- Vocabulary: one frozen set in `mode_classification.py`, the 11-term classifier set, used by both classification and validation. A union with the three validator-only terms would add MDQ routing for `reference`/`definition`/`schema` queries, which no side has today (Background, Step 3a); the 11-term set keeps every currently agreed decision and changes only the downgrade the Issue describes.
- Config override: make it real — add `mdq_rag_mode: str = "auto"` to `AgentConfig`, read it from `agent.toml` through `_get_str_or_default` in `_assemble_agent_config` (same top-level pattern as `pending_timeout_minutes`), add the key with the default `"auto"` to `config/agent.toml`, classify it `[RESTART]` in the config docs, and add a load-time value rule to `production_config_validator.py` (accepted: `"auto"`, `"mdq"`, `"rag"`; anything else is reported naming the key). No `CONFIG_FIELD_REGISTRY` entry is added: the registry is section-scoped and a top-level key is `[RESTART]` by the docs' own definition. `getattr` is replaced by direct field access, per `rules/coding.md` type-coercion policy.
- Override and validation: the validation pass applies only to a classifier-derived result. When the configured mode is `"mdq"` or `"rag"`, `classify_and_inject_mode` keeps the configured mode (the existing "MDQ tools unavailable" fallback to RAG still applies, because that is an availability fact, not a heuristic). With one vocabulary the validation pass can no longer disagree with a classifier-derived MDQ result, so its surviving role is the RAG-side warning log; the rationale (including this reasoning) is recorded in the merged module docstring. Whether the validation pass is redundant altogether is a separate decision outside this Plan.

## Requirements
- `REQ-001`: One `_MDQ_KEYWORDS` definition (the 11-term classifier set) exists under `scripts/agent` and both classification and validation read it; `mdq_rag_classifier.py` is merged into `mode_classification.py` and deleted, with the merged module recording the classifier's docstring rationale.
- `REQ-002`: Routing is unchanged for every query that today reaches the MDQ hint (both vocabularies matched), and for every query that matches no 11-term word; the only routing change is that a query matching a classifier-only term keeps the MDQ hint instead of being downgraded. `"reference"`, `"definition"`, and `"schema"` alone do not select MDQ.
- `REQ-003`: `mdq_rag_mode` is a real typed config field read from `config/agent.toml`; the code no longer reads it through `getattr`, and the documented prioritized path matches the shipped behavior.
- `REQ-004`: Every citation ADR-019 requires is updated in the same change (docs, manifest, generated API inventory, docstring baseline), and the import-graph re-scan plus `lint-imports` pass before code changes per the ADR's conditions.
- `REQ-005`: A test asserts a `"table of contents"`-style query keeps the MDQ mode end-to-end through `classify_and_inject_mode`, a test asserts the config override path through the builder, and a test pins that `"reference"`, `"definition"`, and `"schema"` alone still get the RAG hint.
- `REQ-006`: The `/mdq` slash command stays removed; targeted tests pass and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.
- `REQ-007`: An explicit `mdq_rag_mode` of `"mdq"` or `"rag"` is honored end-to-end: the validation pass does not replace the configured hint, for a query with and without vocabulary terms, and an unavailable MDQ tool set still falls back to the RAG hint.
- `REQ-008`: `production_config_validator.py` rejects a `mdq_rag_mode` value outside `"auto"`, `"mdq"`, `"rag"` at config load, naming the key, and accepts the three values and an absent key.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify: add `mdq_rag_mode: str = "auto"` as a top-level `AgentConfig` field after `pending_timeout_minutes` | REQ-003; no such field exists | REQ-003 | `scripts/agent/config_dataclasses.py:483` (`pending_timeout_minutes`, the neighboring top-level field) (checked in Step 3a) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_builders.py` | Modify: read `mdq_rag_mode` through `_get_str_or_default(cfg, "mdq_rag_mode", AgentConfig.mdq_rag_mode)` in `_assemble_agent_config`; confirm the top-level field stays rendered by `agent_config_payload` | REQ-003; the builder is the only path that maps the config mapping to `AgentConfig` | REQ-003 | `scripts/agent/config_builders.py:221-226` (`pending_timeout_minutes` pattern), `:298-304` (payload rendering of top-level fields), `scripts/agent/config_section_builders.py:99` (`_get_str_or_default`) (checked in Step 3a) | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/test_config_builders.py` | Modify: add the key tests (default `"auto"` when absent; a non-`"auto"` value applied; the payload round-trip keeps the field) | REQ-003; REQ-005 | REQ-003; REQ-005 | `tests/agent/test_config_builders.py:538-545` (the `pending_timeout_minutes` default and read tests to mirror) (checked in Step 3a) | itself | Verified |
| `scripts/agent/production_config_validator.py` | Modify: add a load-time `mdq_rag_mode` rule beside the `pending_timeout_minutes` rule: accepted `"auto"`, `"mdq"`, `"rag"`, anything else reported naming the key | REQ-008; the validator derives its known keys from the dataclass but checks no value, and `resolve_mode` silently ignores an unknown string | REQ-008 | `scripts/agent/production_config_validator.py:153` (valid keys from fields), `:228-240` (the pending-timeout rule function), `:318-321` (its call site) (checked in Step 3a) | `tests/agent/test_production_config_validator.py` | Verified |
| `tests/agent/test_production_config_validator.py` | Modify: add `TestProductionConfigValidatorMdqRagMode` (rejected values name the key; the three accepted values and the absent key report nothing) | REQ-008 | REQ-008 | `tests/agent/test_production_config_validator.py:654-689` (`TestProductionConfigValidatorPendingTimeout`, the shape to mirror) (checked in Step 3a) | itself | Verified |
| `config/agent.toml` | Modify: add `mdq_rag_mode = "auto"` after `pending_timeout_minutes` with a comment naming the accepted values and that it is read at startup | REQ-003; the documented override has no shipped key | REQ-003 | `config/agent.toml:66-68` (`pending_timeout_minutes` and its comment) (checked in Step 3a) | N/A: the shipped key is read through the builder test row and checked by the validator test row | Verified |
| `scripts/agent/mode_classification.py` | Modify: absorb `MdqRagMode` and `classify_query`/`resolve_mode` with the single 11-term vocabulary; record the classifier rationale and the vocabulary decision in the module docstring; replace the `getattr` read with `ctx.cfg.mdq_rag_mode`; apply `_validate_classification` only to a classifier-derived result (not to an explicit `"mdq"`/`"rag"` override) | REQ-001; REQ-002; REQ-003; REQ-007; the merge target and the only consumer of the vocabulary today | REQ-001; REQ-002; REQ-003; REQ-007 | `scripts/agent/mode_classification.py:8` `:12-14` `:20-34` `:49` `:65-69` (checked in Step 3a) | `tests/agent/test_mode_classification.py` | Verified |
| `tests/agent/test_mode_classification.py` | Modify: move the import to `agent.mode_classification`; add the end-to-end `"table of contents"` case, the `"reference"`/`"definition"`/`"schema"` RAG pins, and the override cases (`"mdq"` with a vocabulary-free query keeps the MDQ hint; `"mdq"` with the MDQ tools unavailable falls back to RAG); keep the existing pins green | REQ-001; REQ-002; REQ-005; REQ-007; the fixture assigns `mdq_rag_mode` on a `MagicMock` (`:21-24`), which masks the missing field and the validation downgrade | REQ-001; REQ-002; REQ-005; REQ-007 | `tests/agent/test_mode_classification.py:12` `:21-24` `:53-125` (checked in Step 3a) | itself | Verified |
| `scripts/agent/mdq_rag_classifier.py` | Delete: merged away; the rationale was recorded in the merged module before deletion | REQ-001; approved ADR-019 candidate, fan-in 1 | REQ-001; REQ-004 | ADR-019 row `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:235`; importer `scripts/agent/mode_classification.py:8` (checked in Step 3a) | N/A: the merged module's test row moves the import first, per the ADR's deletion condition | Verified |
| `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md` | Modify: update the classifier path citations (`:94` `:106`) to the merged module and align the validation-fallback sentence (`:108`) with the single set and the override rule (validation applies to classifier-derived results only) | REQ-004; REQ-007; ADR-019 names this page | REQ-004; REQ-007 | `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md:94` `:106` `:108` (checked in Step 3a) | `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` (boundary semantics, unchanged) | Verified |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Modify: the `mdq_rag_mode` sentence (`:108`) states the shipped decision (the field exists, default `"auto"`, startup-only, an explicit value is not second-guessed by the validation pass) | REQ-003; REQ-007; the page currently documents an inert feature | REQ-003; REQ-007 | `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:108` (checked in Step 3a) | `check_docs_consistency.py --domain agent` | Verified |
| `docs/01_overview/overview_01_02-arch-pipelines.md` | Modify: update the module path citation (`:61`) to `agent/mode_classification.py` | REQ-004; ADR-019 names this page | REQ-004 | `docs/01_overview/overview_01_02-arch-pipelines.md:61` (checked in Step 3a) | `check_docs_consistency.py --domain overview` | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify: add the `mdq_rag_mode` key row in the agent-config table with reload class `[RESTART]`, the accepted values, and the validator rule | REQ-003; REQ-008; the key inventory is the doc contract for a new config key | REQ-003; REQ-008 | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:154` (row shape), `:104-112` (reload class definitions) (checked in Step 3a) | `check_docs_consistency.py --domain agent` | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate with `uv run python tools/generate_reference_table.py --manifests`; the deleted module's entries (`:516-530`) move to `scripts/agent/mode_classification.py` | REQ-004; the manifest is the source of the generated inventory | REQ-004 | `registry/manifests/agent_api.yaml:516-530`, existing `mode_classification.py` entry `:557` (checked in Step 3a) | N/A: generated file, verified by `tools/generate_reference_table.py --check` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify: regenerate with `uv run python tools/generate_reference_table.py --type agent` | REQ-004; ADR-019 names this page | REQ-004 | `docs/23_agent/agent_13_reference-api-generated.md:117` `:125` (checked in Step 3a) | `check_docs_consistency.py --domain agent` | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the deleted module's baseline row (`:36`, `missing separator`) | REQ-004; the baseline is stale for a deleted module | REQ-004 | `tools/check_docstrings_baseline.txt:36` (checked in Step 3a) | `tools/check_docstrings.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | The approved candidate and its conditions (docs-cited candidate, import-graph re-scan, `lint-imports` before code changes, test-cited module updated first) | REQ-001; REQ-004 |
| `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` | Pins the MDQ/RAG boundary the classifier routes within; must stay green after the merge | REQ-006 |
| `scripts/agent/services/config_outcome_classification.py` | Behavior reference: registry entries are section-scoped (`:111-112`), which is why a top-level key is `[RESTART]` and gets no entry | REQ-003 |
| `scripts/agent/config_section_builders.py` | Behavior reference: `_get_str_or_default` (`:99`) is the string getter the builder uses | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): `rg "_MDQ_KEYWORDS" scripts/agent` shows one definition; `scripts/agent/mdq_rag_classifier.py` no longer exists.
- AC-2 (REQ-002, REQ-005): A `"table of contents"` query keeps the MDQ hint end-to-end; queries containing only `"reference"`, `"definition"`, or `"schema"` still get the RAG hint; queries matching both old vocabularies route as before.
- AC-3 (REQ-003): `config/agent.toml` carries `mdq_rag_mode` and the override path is tested through the builder; no `getattr`-based config read remains in `mode_classification.py`.
- AC-4 (REQ-004): `uv run python tools/check_docs_consistency.py --domain agent` and the `agent_13` regeneration report no drift; `uv run lint-imports` and the import-graph scan pass.
- AC-5 (REQ-006): Targeted tests pass; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.
- AC-6 (REQ-007): With `mdq_rag_mode = "mdq"`, a vocabulary-free query still gets the MDQ hint when the MDQ tools are available and the RAG hint when they are not; with `"rag"` the RAG hint is kept for a vocabulary query.
- AC-7 (REQ-008): The validator rejects `mdq_rag_mode = "mdc"` (and a non-string) naming the key and accepts `"auto"`, `"mdq"`, `"rag"`, and an absent key.

## Tests
- REQ-005, REQ-007: targeted pytest on `tests/agent/test_mode_classification.py` (import move, the new end-to-end case, the three RAG pins, the override cases) and `tests/agent/test_config_builders.py` (the new key cases plus the payload round trip). No full-suite run.
- REQ-008: `tests/agent/test_production_config_validator.py` targeted run for the new value rule.
- REQ-004: `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` targeted run for the unchanged boundary.
- Pins checked in Step 3a: `test_config_override_takes_precedence_over_query_content` `:83` stays green once the field is real; `test_command_registry_consistency.py` `/mdq` removal pins stay green; the testmon candidates for the deleted module (`tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py`, `tests/agent/workflow/test_no_workflow_bypass.py`, `test_adapter_store_ownership.py`, `test_session_diagnostics_wiring.py`) execute the merged module through `classify_and_inject_mode` and are re-run as part of the targeted set. The registry parity suite is not touched: no registry entry is added.
- REQ-006: diff-scoped coverage applies to `scripts/` lines: no changed `scripts/` lines exist at HEAD, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7.

## Documentation Impact
Required (the Issue's Documentation Impact section): the three doc citations ADR-019 names (`docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`, `docs/01_overview/overview_01_02-arch-pipelines.md`, `docs/23_agent/agent_13_reference-api-generated.md`), the turn-flow overview's `mdq_rag_mode` sentence, and the agent-config key inventory row in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, all in the same change. Target docs named via `docs/00_index.md`'s "Document References by Task" mapping (Agent, MCP, Overview, config-loading rows). `agent_13` is regenerated by `tools/generate_reference_table.py` from `registry/manifests/agent_api.yaml`, not hand-edited. Pages state the contract (accepted values, reload class, that an explicit override is honored), not per-method plumbing (`skills/DESIGN.md` Docs content policy).

## Assumptions
- The single vocabulary is the 11-term classifier set: it keeps every decision both sides agree on and changes only the downgrade of classifier-only terms (Background, Step 3a); recorded as UNK-01 because the Issue names the owner as the decider.
- `mdq_rag_mode` is startup-only and is a `[RESTART]` key, matching `pending_timeout_minutes`: top-level keys are not registry entries, `/reload` reports nothing for them, and the running object keeps the build-time value (`agent_08_01:104-112`). If the owner wants a hot-reloadable key, the registry's section model and the reload payload must change first, which is a separate Plan.
- An explicit `"mdq"` or `"rag"` is not second-guessed by the vocabulary check (recorded as UNK-04), because the documents promise deterministic routing for it.
- The module-size gate applies to `scripts/` only (`rules/tool-gates.md`), so the merged module (2776 B + roughly 1.2 kB) is far below the gate; `scripts/agent/production_config_validator.py` is 18774 B (headroom 13994 B); `tests/agent/test_config_builders.py` is over 32768 B but is not a `scripts/` module.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which keyword vocabulary is canonical (11-term classifier set, 5-term validator set, or their union) — `Needs confirmation`, owner decision | No recorded decision | Owner decision. Recommended: the 11-term classifier set, because it is the behavior the classifier ships and the only option that fixes the downgrade without adding MDQ routing for `reference`/`definition`/`schema` queries; the union adds that routing, and the 5-term set removes classifier routing for seven terms | False |
| UNK-02 | Whether the `mdq_rag_mode` override should be made real or removed from code and docs together | No recorded decision | Owner decision. Recommended: make it real, because the feature is already documented as an operator escape hatch for deterministic routing (`mcp_05_04 :96`); removal requires deleting the documented claim plus the test fixture shape that currently simulates it | False |
| UNK-03 | Whether the reload class of `mdq_rag_mode` is `[RESTART]` or hot-reloadable | No recorded decision for this key | Owner decision. Recommended: `[RESTART]` (Assumptions); no registry entry, same as `pending_timeout_minutes` | False |
| UNK-04 | Whether an explicit `"mdq"`/`"rag"` override is exempt from the validation pass | No recorded decision | Owner decision. Recommended: exempt, because the documents call the override deterministic routing and the validation pass would otherwise replace a configured `"mdq"` for most queries; keeping the validation would require rewording the three documented claims instead | False |
| UNK-05 | Whether an out-of-range `mdq_rag_mode` string is rejected at load | No recorded decision | Owner decision. Recommended: reject at load through the validator (`_pending_timeout_error` pattern), because `resolve_mode` otherwise ignores a typo silently; skipping it only removes row 4 and row 5 | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify | Low: one new top-level field; field-iterating payload and config tests cover it generically | 17 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/config_builders.py` | Modify | Low: one added key read following the existing top-level pattern | 10 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | Low: citation, sentence, row or test cases only | 17 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/production_config_validator.py` | Modify | Low: one added value rule beside the `pending_timeout_minutes` rule; the unknown-key pass is unchanged | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_production_config_validator.py` | Modify | Low: citation, sentence, row or test cases only | 8 | High (100% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Medium: config sync to /opt/llm/config; new startup-only key requires an agent restart to take effect | 17 | High (98% single author) | existing cp line at deploy/deploy.sh:155; no change needed |
| `scripts/agent/mode_classification.py` | Modify | Medium: single vocabulary owner; routing changes for queries matching only classifier-only terms; override no longer validated; module absorbs the classifier functions | 0 | High (90% single author) | not applicable (rsynced) |
| `tests/agent/test_mode_classification.py` | Modify | Low: citation, sentence, row or test cases only | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/mdq_rag_classifier.py` | Delete | Medium: module deleted; symbols move to the single consumer, docs/manifest/baseline citations must be updated in the same change | 0 | High (75% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md` | Modify | Low: citation, sentence, row or test cases only | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Modify | Low: citation, sentence, row or test cases only | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/01_overview/overview_01_02-arch-pipelines.md` | Modify | Low: citation, sentence, row or test cases only | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low: citation, sentence, row or test cases only | 15 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Medium: source of the generated API inventory; contract tests read the module entries | 63 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low: citation, sentence, row or test cases only | 36 | High (100% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low: citation, sentence, row or test cases only | 21 | High (100% single author) | not applicable (not rsynced) |

## Design
- Architecture (Step 3 Path B, 16 targets: 15 modify, 1 delete): the classifier's behavior moves into the module that already owns validation, so the turn path has one vocabulary owner and no cross-module vocabulary drift. Import graph: one edge removed (`agent.mode_classification` → `agent.mdq_rag_classifier`), no new runtime edge; `mode_classification.py` reads `ctx.cfg.mdq_rag_mode` through the already typed `AgentContext.cfg` (`mode_classification.py:7` imports `agent.context`), so no `AgentConfig` import is added; the module stays in the `agent` layer. ADR-019 requires the import-graph scan re-run (`tools/scan_import_graph.py`) and a passing `uv run lint-imports` before code changes.
- Decision flow after the change (Step 3a): `config_mode = ctx.cfg.mdq_rag_mode`; `mode = resolve_mode(query, config_mode)`; `overridden = config_mode in (MdqRagMode.MDQ, MdqRagMode.RAG)`; the MDQ availability fallback applies to both; `_validate_classification` runs only when `not overridden`.
- Consumer scan (`_MDQ_KEYWORDS` via `tools/scan_change_consumers.py`): 4 `scripts/` candidates — the two modules become target rows; 2 patch-or-import candidates — `test_mode_classification.py` becomes a row; 12 testmon candidates across 6 suites — recorded in Tests, executed in the targeted set, no code change needed (they reach the vocabulary only through `classify_and_inject_mode`). `resolve_mode` / `MdqRagMode` scan: only `mode_classification.py` and `test_mode_classification.py` consume them, so the merge has no other consumer.
- Predictable fallout: merged module roughly 4 kB against the 32768 B gate; `config_dataclasses.py` 20225 B, headroom 12543 B; `production_config_validator.py` 18774 B, headroom 13994 B. The docs baseline row removal is required by the stale-entry failure mode of `check_docstrings.py`. No registry or parity row is needed (Background).
- Historical analysis (30-day churn, from `tools/fill_affected_areas.py`): `registry/manifests/agent_api.yaml` 62, `agent_13` 38, `check_docstrings_baseline.txt` 21, `config_dataclasses.py` / `config/agent.toml` / `test_config_builders.py` 19, `agent_08_01` 15, `config_field_registry.py` 13, `config_builders.py` 11, `test_config_reload_parity.py` 9, `mcp_05_04` 4, `agent_03_01` 1, `mode_classification.py` / `mdq_rag_classifier.py` / `test_mode_classification.py` / `overview_01_02` 0.
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. Persisted-schema check: not applicable. `config/agent.toml` is synced to `/opt/llm/config` by `deploy/deploy.sh`; the new key is read at startup, so an agent restart is required for it to take effect in production (recorded in the deploy hand-off step).

## Implementation steps
1. **Phase 1: ADR-019 pre-conditions**
   - [ ] Re-run the import-graph scan (`uv run python tools/scan_import_graph.py`) and `uv run lint-imports` for the planned merge; record the results before touching code (REQ-004).
2. **Phase 2: Config override**
   - [ ] Add the `AgentConfig` field (REQ-003; `scripts/agent/config_dataclasses.py`).
   - [ ] Add the builder read and its tests (REQ-003; REQ-005; `scripts/agent/config_builders.py`, `tests/agent/test_config_builders.py`).
   - [ ] Add the load-time value rule and its tests (REQ-008; `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`).
   - [ ] Add the shipped key (REQ-003; `config/agent.toml`).
3. **Phase 3: Vocabulary merge and override handling**
   - [ ] Fold `classify_query`, `resolve_mode`, and `MdqRagMode` into `mode_classification.py` with the single 11-term vocabulary, read the field directly, exempt an explicit override from validation, and record the rationale in the module docstring (REQ-001; REQ-002; REQ-003; REQ-007; `scripts/agent/mode_classification.py`).
   - [ ] Move the test import and add the end-to-end, RAG-pin, and override cases (REQ-001; REQ-002; REQ-005; REQ-007; `tests/agent/test_mode_classification.py`).
   - [ ] Delete `scripts/agent/mdq_rag_classifier.py` after the import is moved (REQ-001; `scripts/agent/mdq_rag_classifier.py`).
4. **Phase 4: Documentation and manifest**
   - [ ] Update the ADR-019-cited doc references, the `mdq_rag_mode` sentence, and the agent-config key row (REQ-004; REQ-007; `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/01_overview/overview_01_02-arch-pipelines.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`).
   - [ ] Update the manifest and the generated page by regenerating them, and remove the stale docstring baseline row (REQ-004; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, `tools/check_docstrings_baseline.txt`).
5. **Phase 5: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); the agent config file is synced to `/opt/llm/config` and the new startup-only key needs an agent restart to take effect (REQ-003), then run the targeted pytest set and the fast validation gates for the changed files, including `check_docs_consistency.py --domain agent` and the mypy form named by AC-5 (REQ-004; REQ-006; all target files).

### Release units
**Unit**: mdq-vocabulary-and-override | **Phases**: 2, 3, 4 | **Reason**: the key is read live as soon as the field exists, so Phase 2 must not ship before Phase 3 stops the validation pass from downgrading a configured `"mdq"`; Phase 3 deletes a module the manifest, the generated page, and the baseline still list, so Phase 4 must land with it.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Import graph before code change | Static/architecture gate | `uv run python tools/scan_import_graph.py` and `uv run lint-imports` | Pass with the merge; one edge removed, no new edge |
| `scripts/agent/mode_classification.py` + deleted module | Unit | `uv run pytest tests/agent/test_mode_classification.py` | Import move green; the `"table of contents"` case asserts the MDQ hint end-to-end; the three RAG pins and the override cases pass |
| Config field, builder, validator | Unit | `uv run pytest tests/agent/test_config_builders.py tests/agent/test_production_config_validator.py` | Default `"auto"`; a non-`"auto"` value applied; invalid strings rejected naming the key |
| Boundary semantics | Integration | `uv run pytest tests/mcp_servers/mdq/test_mdq_rag_boundary.py` | Unchanged boundary pins green |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean; mypy reports no new finding; docs consistency clean for `agent` and `overview`; `agent_13` regeneration reports no drift; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: the single 11-term set routes more queries to MDQ than today (every query with a classifier-only term such as `"section"`, `".md"`, or `"formatting"`), including everyday phrasing like "summarize the section on auth" → **Mitigation**: that is the documented classifier behavior the validation pass was silently undoing; recorded as UNK-01 with the recommendation, and the end-to-end test pins it. The MDQ hint is a one-line preference, not a hard route.
- **Risk**: tests set `mdq_rag_mode` on a `MagicMock`, so a real field is not covered until the builder test is added → **Mitigation**: REQ-005's builder key case is the coverage for the real field; the fixture keeps the mock shape only for the classification tests.
- **Risk**: the config key is startup-only, so an operator who sets it and runs `/reload` sees no effect and no report (the `[RESTART]` class reports nothing) → **Mitigation**: the docs row and the `config/agent.toml` comment state that an agent restart is required.
- **Risk**: exempting an explicit override from validation means a configured `"mdq"` yields the MDQ hint even for a query with no structural words → **Mitigation**: that is the documented purpose of the override (deterministic routing); the availability fallback still protects against a missing tool set.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | ADR-019 pre-conditions: import-graph scan and lint-imports | Completed | — | 20261222-174106 | ADR-019 pre-conditions verified before code changes: tools/scan_import_graph.py reports agent.mode_classification fan-in 1 fan-out 2 (agent.context, agent.mdq_rag_classifier), agent.mdq_rag_classifier fan-in 1 fan-out 0, no cycles; uv run lint-imports reports Contracts: 10 kept, 0 broken |
| 2 | Config field, builder read, validator rule, shipped key | Completed | — | 20261222-181915 |  |
| 3 | Vocabulary merge, override handling, module deletion | Completed | — | 20261222-181915 |  |
| 4 | Docs, manifest, generated inventory, baseline row | Completed | — | 20261222-181915 |  |
| 5 | Deploy hand-off and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-105643_01_scripts_agent_config_dataclasses.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-105643_02_scripts_agent_config_builders.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-105643_04_scripts_agent_production_config_validator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-105643_06_config_agent.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-105643_07_scripts_agent_mode_classification.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-105643_09_scripts_agent_mdq_rag_classifier.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-105643_10_docs_22_mcp_mcp_05_04_mdq-rag-boundary.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-105643_11_docs_23_agent_agent_03_01_turn-processing-flow-overview.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-105643_12_docs_01_overview_overview_01_02-arch-pipelines.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-105643_13_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-105643_14_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-105643_15_docs_23_agent_agent_13_reference-api-generated.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-105643_16_tools_check_docstrings_baseline.txt.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-010543_replrev006_mdq-keyword-vocabulary-split.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-102614
- **Evidence revision**: 0c3ef37841fe6c9db300cf99a96f1fe53e866f25
- **Related target files**: `scripts/agent/config_dataclasses.py`, `scripts/agent/config_builders.py`, `tests/agent/test_config_builders.py`, `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`, `config/agent.toml`, `scripts/agent/mode_classification.py`, `tests/agent/test_mode_classification.py`, `scripts/agent/mdq_rag_classifier.py`, `docs/22_mcp/mcp_05_04_mdq-rag-boundary.md`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/01_overview/overview_01_02-arch-pipelines.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`, `tools/check_docstrings_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; two definitions verified at `scripts/agent/mdq_rag_classifier.py:20` and `scripts/agent/mode_classification.py:12`; ADR row `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:235` | `scripts/agent/mode_classification.py`, `scripts/agent/mdq_rag_classifier.py`, `tests/agent/test_mode_classification.py` | Phase 3 | AC-1 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-002 | Constraints; routing enumeration over the three candidate vocabularies in Step 3a; validator-only terms verified at `mode_classification.py:13` | `scripts/agent/mode_classification.py`, `tests/agent/test_mode_classification.py` | Phase 3 | AC-2 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-003 | Required Changes; `getattr` read verified at `mode_classification.py:49`, field absence verified in `config_dataclasses.py`, key absence verified in `config/agent.toml`, `[RESTART]` class defined at `agent_08_01:104-112` | `scripts/agent/config_dataclasses.py`, `scripts/agent/config_builders.py`, `config/agent.toml`, `scripts/agent/mode_classification.py` | Phase 2, Phase 3 | AC-3 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-004 | Constraints + Acceptance Criteria; citations verified at `mcp_05_04 :94 :106`, `overview_01_02 :61`, `agent_api.yaml:516-530`, `agent_13 :117`, baseline `:36` | docs/manifest/baseline rows | Phase 1, Phase 4 | AC-4 | Validation plan rows 1, 5 | Confirmed by repository evidence |
| REQ-005 | Acceptance Criteria + Testing Expectations; `MagicMock` masking verified at `tests/agent/test_mode_classification.py:21-24` | `tests/agent/test_mode_classification.py`, `tests/agent/test_config_builders.py` | Phase 2, Phase 3 | AC-2, AC-3 | Validation plan rows 2, 3 | Confirmed by repository evidence |
| REQ-006 | Constraints; `/mdq` removal pins in `tests/agent/commands/test_command_registry_consistency.py`; `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` exists | `tests/mcp_servers/mdq/test_mdq_rag_boundary.py` | Phase 5 | AC-5 | Validation plan row 4 | Explicit in issue |
| REQ-007 | Step 3a: validation downgrade of a configured `"mdq"` verified at `scripts/agent/mode_classification.py:65-69`; documented claims at `agent_03_01:108`, `mcp_05_04:96` `:106` | `scripts/agent/mode_classification.py`, `tests/agent/test_mode_classification.py` | Phase 3 | AC-6 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-008 | Step 3a: no value check for the key; sibling rule at `scripts/agent/production_config_validator.py:228-240` `:318-321` | `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py` | Phase 2 | AC-7 | Validation plan row 3 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-105643 -->
