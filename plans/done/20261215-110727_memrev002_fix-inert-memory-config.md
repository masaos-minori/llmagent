## Goal
- Make every shipped `MemoryConfig` key either change what the wired memory layer does or disappear: plumb the policy and retriever keys at the factory's memory construction site, give each duplicated default one definition in a shared leaf module, add the three unshipped keys to `config/agent.toml`, and delete the two keys that have no canonical reader.

## Priority
High

## Scope
- **In-Scope**: create `scripts/shared/memory_defaults.py` and use it from `MemoryConfig`, the section builder, and the memory package; delete `memory_min_importance` with `InjectionPolicy.min_importance`, and `agent_memory_max_startup_snippets`; add `validate_memory_max_content_chars`; add `memory_fts_limit`, `memory_rrf_k`, `memory_recency_days` to the shipped TOML; plumb the policy, retriever, and ingestion parameters in `factory.py`; update tests and the three configuration documents.
- **Out-of-Scope**: the wiring and the embedding client's own configuration (done at the construction site by the wiring Plan), the dedup threshold decision (`memrev003`), the `/stats` counters, the injection block, module merges, vocabulary deletions, the retention keys (live), and `memory_embed_url` / `memory_embed_dim` (live).
- **Dependencies**: Ordering: this Plan edits the construction site that the wiring Plan adds and the `DedupPolicy` class that the dedup threshold Plan edits, so it lands after both; it also lands before the module-merge Plan (`memrev009`), which moves `rrf.py` and carries whatever constants this Plan leaves there. The config edits stay in their own commit, separate from unrelated startup-path config changes.
  - **Depends on**: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md | phase 1 | the policy and retriever parameters are plumbed in the memory construction function that Plan adds to `scripts/agent/factory.py`
  - **Depends on**: plans/20261215-105311_memrev003_resolve-dedup-threshold-source.md | phase 2 | both Plans edit `DedupPolicy` in `scripts/agent/memory/enums.py`; the single threshold source must be decided first

## Background
Twelve `MemoryConfig` keys are declared, validated, parsed, and displayed, but none reaches memory behavior because nothing constructs the layer; the owner decided on 2026-12-15 to run it in production, and the cutover commit `34e285b12` removed the old construction that plumbed them. Each value also exists a second time as a package literal (500, 50, 60, 7.0, 20, 5.0, 3, 0.3).

## Problem
Verification against the tree confirmed the Issue's table and found issues that change the plan. (1) `InjectionPolicy.min_importance` has no reader in the canonical injection path (`rg min_importance scripts/agent/memory` finds only the declaration); the legacy reader was the retired semantic-memory session-start retrieval (`git show 34e285b12^:scripts/agent/memory/injection.py`), and `agent_08_03:70` already calls the key unsupported, so plumbing it would still be inert and enforcing it would silently filter events at the shipped 0.5 (extraction importance starts at `IMPORTANCE_BASE = 0.4`): the key and the field are deleted instead. (2) `memory_max_content_chars` cannot exceed 500: `EpisodicEvent` truncates content at `CONTENT_MAX_CHARS = 500` (`models.py:18,78`), so a larger configured value is silently ineffective; a validator bound is added. (3) `memory_max_events_per_session` is capped by `ExtractionPolicy.max_entries = 20` (`extract.py:331` takes the minimum), so a configured 25 has no effect; the construction sets `max_entries` from the same key. (4) The KNN candidate bound uses the constant `_FTS_CANDIDATE_LIMIT` (`retriever.py:202,225`), not `memory_fts_limit`, which governs FTS only. (5) `/opt/llm/config/agent.toml` on this host lacks `agent_memory_max_startup_snippets`, `memory_fts_limit`, `memory_rrf_k`, and `memory_recency_days`, but still carries the retired `memory_max_inject_semantic` and `memory_min_importance = 0.5`, so the deployed file is stale and `deploy/deploy.sh:155` overwrites it from the repository on every deploy. (6) `memory_embed_timeout_sec`, `memory_local_only`, and `memory_embed_enabled` are consumed by the embedding client the wiring Plan builds; this Plan verifies them, it does not wire them. (7) Reload tests (`tests/agent/services/test_config_reload_parity.py`, `test_config_reload.py`, `test_config_reload_classification.py`) name `memory_max_events_per_session` and the memory fields, so a changed field set must keep the restart classification.

## Reason for Change
A tuning surface that cannot change behavior misleads operators, and the shipped values must take effect once the layer runs in production.

## Implementation Intent
One definition per default in `scripts/shared/memory_defaults.py` (a leaf module both the config dataclass and the memory package import, so the config layer does not import the memory package); the construction site passes the configured values; `agent_memory_max_startup_snippets` and `memory_min_importance` are deleted with all their plumbing in one commit. Per key decision: `memory_max_inject_episodic` plumb; `memory_min_importance` delete; `memory_embed_enabled`, `memory_embed_timeout_sec`, `memory_local_only` verify (wiring Plan); `memory_dedup_threshold` plumb (value decided by the threshold Plan); `memory_max_content_chars` plumb with a bound; `memory_fts_limit`, `memory_rrf_k`, `memory_recency_days` plumb and ship; `memory_max_events_per_session` plumb; `agent_memory_max_startup_snippets` delete.

## Requirements
- `REQ-001`: Create `scripts/shared/memory_defaults.py` holding one named constant per duplicated default (inject count 3, content chars 500, embed timeout 5.0, FTS limit 50, RRF constant 60, recency days 7.0, events per session 20, dedup threshold 0.3) and import nothing from `agent`, `mcp_servers`, `rag`, or `db`.
- `REQ-002`: `MemoryConfig` defaults, the section builder's default arguments, and the memory package's default parameters and module constants read the shared constants, so no value is written in both a config file and a memory module.
- `REQ-003`: Delete `memory_min_importance` from `MemoryConfig`, the builder, the display row, `config/agent.toml`, and tests, and delete `InjectionPolicy.min_importance`; delete `agent_memory_max_startup_snippets` and its validator and builder line; update the tests that name them.
- `REQ-004`: Add `validate_memory_max_content_chars` (value at least 1 and at most the schema limit `CONTENT_MAX_CHARS`) and register it, so a configured value above what `EpisodicEvent` stores is rejected instead of ignored.
- `REQ-005`: Add `memory_fts_limit`, `memory_rrf_k`, and `memory_recency_days` to `config/agent.toml` with their defaults and comments, and remove the `memory_min_importance` line.
- `REQ-006`: The factory's memory construction passes `max_inject_episodic` and the snippet length to `InjectionPolicy`, `max_events_per_session` to both `max_events_per_session` and `max_entries` of `ExtractionPolicy`, the dedup threshold to `DedupPolicy`, `max_content_chars` to the ingestion service, and `fts_limit`, `rrf_k`, `recency_days` to `HybridRetriever`.
- `REQ-007`: For each retained key a test proves the configured value reaches the layer (not only that it parses); characterization tests pin the currently applied defaults first.
- `REQ-008`: `agent_08_01`, `agent_08_03`, and `agent_11_03` name the code that applies each key, drop the two deleted keys, and state the content-chars and events-per-session bounds.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/memory_defaults.py` | Create | New leaf module with the shared default constants | REQ-001, REQ-002; AC-1 | New file; `scripts/shared/` exists and is a leaf layer per `.importlinter`; both `agent.config_dataclasses` and `agent.memory` may import `shared` (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify | Use the shared constants as `MemoryConfig` defaults; delete the two keys and the startup-snippets validator | REQ-002, REQ-003; AC-1, AC-2 | `scripts/agent/config_dataclasses.py:225-253,469,487-490` (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify | Use the shared constants as builder defaults; delete the `memory_min_importance` parse | REQ-002, REQ-003; AC-1, AC-2 | `scripts/agent/config_section_builders.py:259-263,267-268,313-318` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/config_builders.py` | Modify | Delete the `agent_memory_max_startup_snippets` builder line | REQ-003; AC-2 | `scripts/agent/config_builders.py:221-223` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify | Add `validate_memory_max_content_chars` | REQ-004; AC-3 | `scripts/agent/services/config_validators.py:286-396` hold the memory validators; none covers content chars (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify | Register the new validator beside the other memory fields | REQ-004; AC-3 | `scripts/agent/services/config_field_registry.py:56-57,285-290` register memory validators (checked in Step 3) | `tests/agent/services/test_config_reload_classification.py` | Verified |
| `scripts/agent/commands/cmd_config_display.py` | Modify | Delete the `min_importance` display row | REQ-003; AC-2 | `scripts/agent/commands/cmd_config_display.py:146-149` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `config/agent.toml` | Modify | Remove `memory_min_importance`; add the three unshipped keys with defaults | REQ-003, REQ-005; AC-4 | `config/agent.toml:133-144`; `deploy/deploy.sh:155` copies it on each deploy (checked in Step 3) | `tests/integration/test_standard_config_integration.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify | Read the shared constants and delete `min_importance` | REQ-002, REQ-003; AC-1, AC-2 | `scripts/agent/memory/injection.py:98-103`; no reader of `min_importance` (checked in Step 3) | `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_injection.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify | Read the shared constant for events per session | REQ-002; AC-1 | `scripts/agent/memory/extract.py:44-47,120-125,289,331` (checked in Step 3) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify | Read the shared constants for FTS limit, RRF constant, and recency days | REQ-002; AC-1 | `scripts/agent/memory/retriever.py:33,97-98,261-263` (checked in Step 3) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/rrf.py` | Modify | Read the shared constant for `RRF_K` | REQ-002; AC-1 | `scripts/agent/memory/rrf.py:9,14` (checked in Step 3) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify | Read the shared constant for the default `max_content_chars` | REQ-002; AC-1 | `scripts/agent/memory/ingestion.py:64` (checked in Step 3) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/models.py` | Modify | Define `CONTENT_MAX_CHARS` from the shared constant so the schema limit and the config bound share one value | REQ-002, REQ-004; AC-1, AC-3 | `scripts/agent/memory/models.py:17-18,78` (checked in Step 3) | `tests/agent/memory/test_memory_docs_examples.py` | Verified |
| `scripts/agent/memory/embedding_client.py` | Modify | Read the shared constant for the default timeout | REQ-002; AC-1 | `scripts/agent/memory/embedding_client.py:37` (checked in Step 3) | `tests/agent/memory/test_embedding_client.py` | Verified |
| `tests/agent/test_config_dataclasses.py` | Modify | Remove the startup-snippets tests; add content-chars bound tests | REQ-003, REQ-004; AC-2, AC-3 | `tests/agent/test_config_dataclasses.py:327-352,485-515` (checked in Step 2) | itself | Verified |
| `tests/agent/test_config_builders.py` | Modify | Drop the `memory_min_importance` rows; keep the other key rows | REQ-003; AC-2 | `tests/agent/test_config_builders.py:237,306` (checked in Step 2) | itself | Verified |
| `tests/agent/test_production_config_validator.py` | Modify | Update the unknown-key expectation that names `agent_memory_max_startup_snippets` | REQ-003; AC-2 | `tests/agent/test_production_config_validator.py:390` (checked in Step 2) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Drop the `memory_min_importance` fixture value | REQ-003; AC-2 | `tests/agent/commands/test_agent_cmd_config.py:242` (checked in Step 2) | itself | Verified |
| `tests/integration/test_standard_config_integration.py` | Modify | Drop the `memory_min_importance` comparison | REQ-003, REQ-005; AC-4 | `tests/integration/test_standard_config_integration.py:193-196` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Drop the `min_importance` assertion | REQ-003; AC-2 | `tests/agent/memory/test_memory_injection_security.py:221` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify | Drop the `min_importance` fixture parameter | REQ-003; AC-2 | `tests/agent/memory/test_memory_layer.py:75-83` (checked in Step 2) | itself | Verified |
| `scripts/agent/factory.py` | Modify | Plumb the policy, retriever, and ingestion parameters in the memory construction function | REQ-006; AC-5 | `scripts/agent/factory.py` gains `_build_memory_services` from the wiring Plan; the legacy builder passed these values (`34e285b12^`) (checked in Step 3) | `tests/agent/test_agent_factory.py` | Verified |
| `tests/agent/test_agent_factory.py` | Modify | Characterize applied defaults, then add one test per retained key proving the configured value reaches the policy or retriever | REQ-006, REQ-007; AC-5 | `tests/agent/test_agent_factory.py:74-80` set memory config on a mock; no test connects a configured value to behavior (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Drop the two deleted keys and update each retained key's reader | REQ-008; AC-6 | `agent_08_01_configuration-loading-agent-config.md:60,202-203` (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Update the key table and the not-supported paragraph | REQ-008; AC-6 | `agent_08_03_configuration-tools-memory.md:56-75` (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Correct the defaults and chunk-limit claims | REQ-008; AC-6 | `agent_11_03_memory-module-reference.md:56,74` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/production_config_validator.py` | Rejects unknown keys in a deployed file; the deletion's deployment consequence | REQ-003 |
| `deploy/deploy.sh` | Copies `config/agent.toml` on each deploy (`:155`), so removals ship with the code | REQ-003 |
| `scripts/db/episodic_retention.py` | Retention keys are live and untouched | REQ-003 |
| `tests/agent/services/test_config_reload_parity.py` | Names memory keys in reload parity; classification must stay restart-only | REQ-004 |
| `tests/tools/test_removed_memory_surface_scan.py` | Guards retired names; the deletions must not trip it | REQ-003 |

## Acceptance Criteria
- AC-1: `rg -n "\b(500|50|60|7\.0|20|5\.0)\b" scripts/agent/memory scripts/agent/config_dataclasses.py scripts/agent/config_section_builders.py` shows each memory default only through `scripts/shared/memory_defaults.py` names; `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept, 0 broken (REQ-001, REQ-002).
- AC-2: `rg -n "memory_min_importance|min_importance|agent_memory_max_startup_snippets" scripts config tests docs` returns no match, and `MemoryConfig` has no such field (REQ-003).
- AC-3: `memory_max_content_chars` above the schema limit or below 1 raises `ValueError` at load, and the validator is registered with the restart classification the reload tests expect (REQ-004).
- AC-4: `config/agent.toml` carries `memory_fts_limit`, `memory_rrf_k`, `memory_recency_days` with their defaults and no `memory_min_importance`; the standard-config integration test passes (REQ-005).
- AC-5: for each of `memory_max_inject_episodic`, `memory_max_content_chars`, `memory_max_events_per_session`, `memory_fts_limit`, `memory_rrf_k`, `memory_recency_days`, `memory_dedup_threshold`, a test changes the configured value and observes the policy or retriever attribute that the layer uses, and `memory_embed_enabled`, `memory_embed_timeout_sec`, `memory_local_only` are asserted at the embedding client (REQ-006, REQ-007).
- AC-6: the three documents name the code that applies each key and no longer list the deleted keys; the doc gates pass; `uv run pytest tests/agent tests/integration/test_standard_config_integration.py`, `uv run ruff check .`, `uv run mypy scripts`, and `uv run python tools/check_config_fields.py` (if the repository gate reports this field set) pass (REQ-008).

## Tests
- Characterization first: pin the applied values (inject 3, content 500, events 20, FTS 50, RRF 60, recency 7.0, timeout 5.0) through the package entry points before editing (REQ-007).
- Plumbing: build the layer through the factory with a non-default `MemoryConfig` and assert `InjectionPolicy`, `ExtractionPolicy` (both limits), `DedupPolicy`, ingestion `max_content_chars`, and retriever attributes carry the configured values (REQ-006, REQ-007).
- Bounds: `memory_max_content_chars = 501` is rejected; `memory_max_events_per_session = 25` yields a policy that can extract 25 (REQ-004, REQ-006).
- Deleted keys: tests of the two keys are removed together with the keys; the unknown-key expectation of the production validator is updated (REQ-003).

## Documentation Impact
Required (REQ-008): `agent_08_01`, `agent_08_03`, and `agent_11_03`, located through `docs/00_index.md` task-scope mapping; edits follow `skills/python-documentation/SKILL.md` and the doc gates of `rules/tool-gates.md`; docs stay in English. The config reference tables name the applying code per key.

## Assumptions
- Owner decision of 2026-12-15 (plumb) as recorded in the Issue, with the per-key exceptions above derived from evidence: `memory_min_importance` and `agent_memory_max_startup_snippets` have no canonical reader.
- `scripts/shared/memory_defaults.py` is a leaf module (imports stdlib only), so `agent.config_dataclasses` does not import the memory package and the `shared` contract holds.
- Shipping the config values takes effect only when the layer is constructed; today nothing is affected, and after the wiring Plan the shipped `memory_min_importance = 0.5` would not have been applied by any code, so deleting it changes no behavior.
- `deploy/deploy.sh` overwrites `/opt/llm/config/agent.toml` from the repository, so the removals ship with the deployment; the stale deployed file (retired `memory_max_inject_semantic` still present) is replaced then.
- Overlap with other Frozen Plans on these files is sequencing: the dedup threshold Plan edits `enums.py`; the unused-vocabulary and project-parameter Plans edit `__init__`, `injection.py`, `retriever.py`, and `extract.py` in different hunks; land those first and re-read each file.
- Overlaps found by the Step 8b report were each judged compatible: the mixin pass-through Plan deletes an `__init__` and an import in `cmd_config_display.py` while this Plan deletes a display row; the dedup threshold Plan edits `config_dataclasses.py` comment and `DedupPolicy` while this Plan changes defaults and deletes fields in other hunks; the wiring Plan creates the memory construction function in `factory.py` and its tests that this Plan extends (structured dependency); the project-parameter, vocabulary, and merge Plans edit signatures, exports, and import lines in `extract.py`, `injection.py`, `ingestion.py`, `retriever.py`, and `rrf.py` in different hunks. Order of landing: wiring, dedup threshold, project parameter and vocabulary, this Plan, then the module merge.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether other hosts carry `agent_memory_max_startup_snippets` or `memory_min_importance` in a deployed file | Only `/opt/llm` on this host was inspected (it carries `memory_min_importance`, not the startup key) | The deployment overwrites the file from the repository; confirm at deploy time that no host keeps an unmanaged copy | False |
| UNK-02 | Whether the owner wants `memory_min_importance` implemented as an importance filter instead of deleted | No canonical reader existed since the cutover and a 0.5 filter would drop most base-score events (`IMPORTANCE_BASE = 0.4`) | Plan deletes; the owner may file an Issue to add a filter with a measured threshold | False |
| UNK-03 | Whether `memory_fts_limit` should also bound the KNN candidate scan | `retriever.py` uses the constant for the KNN bound | Left unchanged; documented in `agent_08_03` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/memory_defaults.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/config_dataclasses.py` | Modify | High | 19 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | High | 15 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/config_builders.py` | Modify | Medium | 9 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_validators.py` | Modify | Medium | 13 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | Medium | 15 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_display.py` | Modify | Low | 7 | High (94% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | High | 23 | High (98% single author) | existing cp line at deploy/deploy.sh:155; no change needed |
| `scripts/agent/memory/injection.py` | Modify | Medium | 3 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/memory/extract.py` | Modify | Low | 2 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/memory/retriever.py` | Modify | Medium | 4 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/memory/rrf.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | Medium | 5 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/memory/models.py` | Modify | Medium | 4 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/memory/embedding_client.py` | Modify | Low | 1 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_config_dataclasses.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | Low | 18 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_production_config_validator.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_standard_config_integration.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | High | 10 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: twenty-seven modification targets (one new shared module, nine memory and config source files, the factory, eight test files, three documents, one config file), a config schema change, and a production config change.

Architecture: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD `886ebaef7`; the new `shared` module imports nothing, `agent.config_dataclasses` and `agent.memory` each import it (`agent -> shared`, allowed). Dependency graph: `rg` over `scripts config tests docs` for each key (Step 2) lists every reader and writer; the table in the Issue was re-derived and matches, with the corrections above.

Consumer scan (removal of two config fields and one policy field): every candidate is a row or a reference row; the field registry has no entry for `memory_min_importance`.

Predictable fallout check: pinned counts - none found for the MemoryConfig field count (`tests/agent/test_config_dataclasses.py` asserts per-field values); generated blocks - `agent_14` and `agent_13` reference tables list config fields from the dataclass, so regenerate with `uv run python tools/generate_reference_table.py --manifests` and `--check`; module size - all files far under 32768 B; skill size and tool inventory: not affected. Deploy: `config/agent.toml` and scripts change, so the deploy hand-off applies.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port or lock; the one operational read was `/opt/llm/config/agent.toml` (stale). Persisted schema check: no DDL change.

Validation quality baseline (HEAD `886ebaef7`, 2026-12-15): the touched functions are small (`build_memory_config` section builder, validators A-level); `vulture --min-confidence 80` over `scripts/agent` and `scripts/shared` exit 0 for the touched files. diff-cover: changed lines are constant references, deletions, one validator, and the factory plumbing, covered by the config tests and the new factory tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Create the shared defaults**
   - [ ] Create `scripts/shared/memory_defaults.py` with the eight constants (REQ-001; `scripts/shared/memory_defaults.py`)
2. **Phase 2: Config and package edits in one commit**
   - [ ] Pin the currently applied defaults first, then delete the two keys and `InjectionPolicy.min_importance`, switch every duplicated literal to the shared constants, add the content-chars validator and its registration, add the three TOML keys, and update the config tests together (REQ-002, REQ-003, REQ-004, REQ-005, REQ-007; `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/config_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/commands/cmd_config_display.py`, `config/agent.toml`, `scripts/agent/memory/injection.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/rrf.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/models.py`, `scripts/agent/memory/embedding_client.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/test_production_config_validator.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/integration/test_standard_config_integration.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_memory_layer.py`)
3. **Phase 3: Plumb at the construction site**
   - [ ] Write one test per retained key first, then pass the configured values in the memory construction function (REQ-006, REQ-007; `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`)
4. **Phase 4: Update the documents**
   - [ ] Rewrite the three configuration documents and regenerate the reference tables (REQ-008; `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`)
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the validation plan; the scripts and `config/agent.toml` change, so deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-006; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/config*.py`, `config/agent.toml` | Unit | `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/test_production_config_validator.py tests/agent/commands tests/integration/test_standard_config_integration.py` | Pass |
| `scripts/agent/memory/`, factory | Unit | `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py` | Pass; one test per retained key |
| reload classification | Unit | `uv run pytest tests/agent/services/test_config_reload_classification.py tests/agent/services/test_config_reload_parity.py tests/agent/services/test_config_reload.py` | Pass; restart classification unchanged |
| `scripts/` | Static and contract | `uv run ruff check .`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_config_fields.py`; `uv run python tools/check_module_size.py` | Clean; 10 kept, 0 broken |
| docs and generated references | Doc gates | `uv run python tools/run_validation_gates.py`; `uv run python tools/generate_reference_table.py --manifests`; `--check` | Pass; no drift after regeneration |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: deleting a key while a deployed file still carries it makes `ProductionConfigValidator` reject startup → **Mitigation**: `deploy.sh` overwrites `/opt/llm/config/agent.toml` from the repository in the same deploy; UNK-01 covers unmanaged copies.
- **Risk**: shipped values start to apply once the layer runs (for example the inject count and content bound) → **Mitigation**: the shipped values equal the defaults except the deleted key; characterization tests pin the equivalence.
- **Risk**: the content-chars validator rejects a value an operator currently sets above 500 → **Mitigation**: no shipped value exceeds 500, and a larger value was silently truncated before.
- **Risk**: the plan depends on construction code that does not exist yet → **Mitigation**: structured `Depends on` for the wiring Plan, so implementation procedures wait for it.
- **Risk**: the shared module and the config dataclass drift if someone edits one → **Mitigation**: both import the constants; there is no second literal.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: create the shared defaults (row 1) | Completed | — | 20261215-150147 |  |
| 2 | Phase 2: config and package edits (rows 2-22) | Completed | — | 20261215-150147 | one commit, separate from unrelated config changes |
| 3 | Phase 3: plumb at the construction site (rows 23-24) | Completed | — | 20261215-150147 | after the wiring Plan |
| 4 | Phase 4: update the documents (rows 25-27) | Completed | — | 20261215-150147 |  |
| 5 | Phase 5: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-112703_01_scripts_shared_memory_defaults.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-112703_02_scripts_agent_config_dataclasses.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_03_scripts_agent_config_section_builders.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_04_scripts_agent_config_builders.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_05_scripts_agent_services_config_validators.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_06_scripts_agent_services_config_field_registry.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_07_scripts_agent_commands_cmd_config_display.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_08_config_agent.toml.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261215-112703_09_scripts_agent_memory_injection.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_10_scripts_agent_memory_extract.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_11_scripts_agent_memory_retriever.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_12_scripts_agent_memory_rrf.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_13_scripts_agent_memory_ingestion.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_14_scripts_agent_memory_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_15_scripts_agent_memory_embedding_client.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_16_tests_agent_test_config_dataclasses.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_17_tests_agent_test_config_builders.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_18_tests_agent_test_production_config_validator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112703_23_scripts_agent_factory.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-112703_25_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-112703_26_docs_23_agent_agent_08_03_configuration-tools-memory.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-112703_27_docs_23_agent_agent_11_03_memory-module-reference.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-192202_memrev002_fix-inert-memory-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-110727
- **Evidence revision**: 886ebaef748e455dd5af6d27328b4803999ddf23
- **Related target files**: `scripts/shared/memory_defaults.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/config_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/commands/cmd_config_display.py`, `config/agent.toml`, `scripts/agent/memory/injection.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/rrf.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/models.py`, `scripts/agent/memory/embedding_client.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/test_production_config_validator.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/integration/test_standard_config_integration.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_memory_layer.py`, `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent (one source of truth); Step 2 layering analysis | `scripts/shared/memory_defaults.py` | 1 | AC-1 | `tests/agent/test_config_dataclasses.py` | Derived from confirmed evidence |
| REQ-002 | Issue Acceptance Criteria; `config_dataclasses.py:225-253`, `config_section_builders.py:240-330` | `scripts/shared/memory_defaults.py` | 1 | AC-1 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria; `config_dataclasses.py:225-253`, `config_section_builders.py:240-330` | `scripts/agent/config_dataclasses.py` | 2 | AC-1, AC-2 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `scripts/agent/config_dataclasses.py` | 2 | AC-1, AC-2 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria; `config_dataclasses.py:225-253`, `config_section_builders.py:240-330` | `scripts/agent/config_section_builders.py` | 2 | AC-1, AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `scripts/agent/config_section_builders.py` | 2 | AC-1, AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `scripts/agent/config_builders.py` | 2 | AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-004 | Step 2: `models.py:78` truncates at 500 | `scripts/agent/services/config_validators.py` | 2 | AC-3 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-004 | Step 2: `models.py:78` truncates at 500 | `scripts/agent/services/config_field_registry.py` | 2 | AC-3 | `tests/agent/services/test_config_reload_classification.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `scripts/agent/commands/cmd_config_display.py` | 2 | AC-2 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `config/agent.toml` | 2, 5 | AC-4 | `tests/integration/test_standard_config_integration.py` | Confirmed by repository evidence |
| REQ-005 | Issue Implementation Intent; `config/agent.toml:133-144` | `config/agent.toml` | 2, 5 | AC-4 | `tests/integration/test_standard_config_integration.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria; `config_dataclasses.py:225-253`, `config_section_builders.py:240-330` | `scripts/agent/memory/injection.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `scripts/agent/memory/injection.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria; `config_dataclasses.py:225-253`, `config_section_builders.py:240-330` | `scripts/agent/memory/extract.py` | 2 | AC-1 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria; `config_dataclasses.py:225-253`, `config_section_builders.py:240-330` | `scripts/agent/memory/retriever.py` | 2 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria; `config_dataclasses.py:225-253`, `config_section_builders.py:240-330` | `scripts/agent/memory/rrf.py` | 2 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria; `config_dataclasses.py:225-253`, `config_section_builders.py:240-330` | `scripts/agent/memory/ingestion.py` | 2 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria; `config_dataclasses.py:225-253`, `config_section_builders.py:240-330` | `scripts/agent/memory/models.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_memory_docs_examples.py` | Confirmed by repository evidence |
| REQ-004 | Step 2: `models.py:78` truncates at 500 | `scripts/agent/memory/models.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_memory_docs_examples.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria; `config_dataclasses.py:225-253`, `config_section_builders.py:240-330` | `scripts/agent/memory/embedding_client.py` | 2 | AC-1 | `tests/agent/memory/test_embedding_client.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `tests/agent/test_config_dataclasses.py` | 2 | AC-2, AC-3 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-004 | Step 2: `models.py:78` truncates at 500 | `tests/agent/test_config_dataclasses.py` | 2 | AC-2, AC-3 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `tests/agent/test_config_builders.py` | 2 | AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `tests/agent/test_production_config_validator.py` | 2 | AC-2 | `tests/agent/test_production_config_validator.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `tests/agent/commands/test_agent_cmd_config.py` | 2 | AC-2 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `tests/integration/test_standard_config_integration.py` | 2 | AC-4 | `tests/integration/test_standard_config_integration.py` | Confirmed by repository evidence |
| REQ-005 | Issue Implementation Intent; `config/agent.toml:133-144` | `tests/integration/test_standard_config_integration.py` | 2 | AC-4 | `tests/integration/test_standard_config_integration.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `tests/agent/memory/test_memory_injection_security.py` | 2 | AC-2 | `tests/agent/memory/test_memory_injection_security.py` | Confirmed by repository evidence |
| REQ-003 | Step 2: no canonical reader; Issue lists the startup key as the default delete candidate | `tests/agent/memory/test_memory_layer.py` | 2 | AC-2 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-006 | Issue Required Changes; legacy builder at `34e285b12^` | `scripts/agent/factory.py` | 3 | AC-5 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-006 | Issue Required Changes; legacy builder at `34e285b12^` | `tests/agent/test_agent_factory.py` | 3 | AC-5 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-007 | Issue Testing Expectations | `tests/agent/test_agent_factory.py` | 3 | AC-5 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-008 | Issue Documentation Impact | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-008 | Issue Documentation Impact | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-008 | Issue Documentation Impact | `docs/23_agent/agent_11_03_memory-module-reference.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-112703 -->
