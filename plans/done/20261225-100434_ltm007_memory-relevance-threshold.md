## Goal
- A query unrelated to the stored memories can inject nothing, while related memories are still returned, and the merged ranking keeps the event factors.

## Priority
Medium

## Scope
- **In-Scope**: a configurable vector distance floor; a minimum lexical match rule; re-scoring after the rank-fusion merge; tests; documentation; generated manifests.
- **Out-of-Scope**: the embedding model and query instruction prefixes; the number of injection slots; the ingestion duplicate threshold.
- **Dependencies**: The r2mem001 refactor named by the Issue is in HEAD. The lexical rule extends the query-term function that ltm002 creates, and the vector floor applies to the statement that ltm001 rewrites. Recommended order also places ltm004 and ltm008 before this Plan, because they edit the same functions (compatible).
  - **Depends on**: plans/20261225-095534_ltm002_japanese-memory-text-search.md | phase 1 | the query-term function is created there.
  - **Depends on**: plans/20261225-094749_ltm001_vector-knn-bound-limit.md | phase all | the vector statement is rewritten there.

## Background
Filed from a review at `fb87250b3`. Re-verified at HEAD:

- The vector path returns the nearest rows with no distance bound.
- The text query joins every word with OR, so common words match unrelated rows.
- The Issue's open question is confirmed: `rrf_merge` replaces each score with a rank-only value. The factors still affect the order inside the text list, but a vector-only hit carries none.

Measurement (2026-12-25) against the configured embedding server on the local network (Qwen3-Embedding-0.6B Q8, unit-length vectors, L2 distance). Only synthetic Japanese and English sentences were sent. 20 memories, 38 related queries (paraphrases, short terms, cross-language) and 26 unrelated queries (20 off-topic, 6 software topics absent from the memories):

- Paraphrase queries to their memory: 0.61 to 1.00 (median 0.82). Unrelated query to its nearest memory: 1.02 to 1.29. The margin is narrow.
- Short and cross-language related queries reach 1.23, so the vector floor alone cannot separate every case.
- Text match on any word: 30 of 38 related found, 13 of 26 unrelated matched. After stop-word removal: 29 found, 2 matched. Requiring two words: only 19 found.
- Both sources combined (one content word, or distance within the floor): floor 1.00 gives 36 of 38 found and 2 of 26 matched; 1.02 gives 36 and 3; 1.05 gives 36 and 5; 1.10 gives 37 and 9. Without any rule: 38 and 26.

## Problem
The injection slots are filled on every turn regardless of relevance.

## Reason for Change
Unrelated past observations add noise and can mislead the model.

## Implementation Intent
Bound each source before the merge, then apply the event factors to the merged rank.

## Requirements
- `REQ-001`: `HybridRetriever.search` MUST drop vector hits whose distance exceeds `memory_vector_max_distance`; the value `0` disables the floor. The code default is `0`; `config/agent.toml` sets the measured `1.0` with a comment naming the model. `knn_search` MUST NOT apply it.
- `REQ-002`: a text query MUST contain only content words: English and Japanese stop words are removed; a query left without words returns no text hit.
- `REQ-003`: the merged score MUST be the rank-fusion score multiplied by one plus the event factors (resolution, recurrence, recency, repository and branch). The text-only score MUST stay unchanged.
- `REQ-004`: a floor that removes every vector hit MUST NOT be counted or logged as a text-only fallback.
- `REQ-005`: the documentation MUST describe the key, how the value was measured, the stop-word rule and the merged score.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/memory_defaults.py` | Modify: add the floor default `0.0`. | Defaults are defined here once. | `REQ-001` / `AC-1` | `scripts/shared/memory_defaults.py` `MEMORY_RRF_K` (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify `MemoryConfig`: add `memory_vector_max_distance` and call its validator. | The setting needs a field. | `REQ-001` / `AC-1` | `scripts/agent/config_dataclasses.py:286` `memory_rrf_k` (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify the memory key table: add the float key. | Unlisted keys are not read. | `REQ-001` / `AC-1` | `scripts/agent/config_section_builders.py:111` `memory_recency_days` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify: add a validator for a finite, non-negative number. | Every field has a validator. | `REQ-001` / `AC-1` | `scripts/agent/services/config_validators.py:334` `validate_memory_recency_days` (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify the registry: add the startup-only entry. | The registry lists every field. | `REQ-001` / `AC-1` | `scripts/agent/services/config_field_registry.py` `CONFIG_FIELD_REGISTRY` memory entries (checked in Step 3) | `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py` | Verified |
| `config/agent.toml` | Modify the memory keys: add `memory_vector_max_distance = 1.0` with the model named. | The measured value belongs to the deployed model. | `REQ-001` / `AC-1` | `config/agent.toml` `memory_embed_url`, `memory_dedup_threshold` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/factory.py` | Modify `_build_memory_services`: pass the floor to the retriever. | The retriever takes its parameters here. | `REQ-001` / `AC-1` | `scripts/agent/factory.py` `HybridRetriever(` (checked in Step 3) | `tests/agent/test_agent_factory.py` | Verified |
| `scripts/agent/memory/fts_text.py` | Modify the query-term function of this new module (created by the ltm002 Plan): remove English and Japanese stop words. | Common words match unrelated rows. | `REQ-002` / `AC-2` | created by the ltm002 Plan; measurement above (checked in Step 3) | `tests/agent/memory/test_fts_text.py` | Verified |
| `scripts/agent/memory/scoring.py` | Modify: expose the factor sum used by `score`. | The merge needs the factors without the BM25 term. | `REQ-003` / `AC-3` | `scripts/agent/memory/scoring.py` `score` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify `HybridRetriever.search`: apply the floor after the empty-result check and re-score the merged list before the cap. | No bound exists and the merge drops the factors. | `REQ-001`, `REQ-003`, `REQ-004` / `AC-1`, `AC-3`, `AC-4` | `scripts/agent/memory/retriever.py` `rrf_merge`, `vec_returned_empty` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify: add fixed-vector floor cases, the merged-score cases and the fallback-count case. | New behaviour. | `REQ-001`, `REQ-003`, `REQ-004` / `AC-1`, `AC-3`, `AC-4` | `tests/agent/memory/test_memory_retriever.py` `rrf_merge` cases (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_fts_text.py` | Modify this new test module (created by the ltm002 Plan): add stop-word cases. | New rule. | `REQ-002` / `AC-2` | created by the ltm002 Plan (checked in Step 3) | itself | Verified |
| `tests/agent/test_config_dataclasses.py` | Modify: add validator cases. | New validator. | `REQ-001` / `AC-1` | `tests/agent/test_config_dataclasses.py` memory validator table (checked in Step 3) | itself | Verified |
| `tests/agent/test_agent_factory.py` | Modify the configured-values case. | It pins what reaches the retriever. | `REQ-001` / `AC-1` | `tests/agent/test_agent_factory.py` `test_configured_values_reach_the_memory_components` (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_config_reload.py` | Modify the memory field and startup-only sets. | They enumerate the fields. | `REQ-001` / `AC-1` | `tests/agent/services/test_config_reload.py` `test_memory_section_fields_are_classified_correctly` (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_config_reload_parity.py` | Modify the field table. | It must cover every entry. | `REQ-001` / `AC-1` | `tests/agent/services/test_config_reload_parity.py` `test_every_registry_entry_is_covered_by_the_table` (checked in Step 3) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Modify by regenerating. | A validator and functions are added. | `REQ-005` / `AC-5` | `tools/generate_reference_table.py` manifests (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `registry/manifests/config_ownership.yaml` | Modify by regenerating. | A field is added. | `REQ-005` / `AC-5` | `registry/manifests/config_ownership.yaml` memory entries (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify by regenerating. | It lists validators. | `REQ-005` / `AC-5` | `docs/23_agent/agent_14_reference-api-subpackages-generated.md:117` `validate_memory_recency_days` (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify the memory key list and table. | They enumerate the keys. | `REQ-005` / `AC-5` | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:233` `memory_rrf_k` row (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify the memory notes: the floor and its measurement. | Key behaviour is described there. | `REQ-005` / `AC-5` | `docs/23_agent/agent_08_03_configuration-tools-memory.md:72` `memory_rrf_k` note (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify the search sections: floor, stop words, merged score. | They describe the unbounded search. | `REQ-005` / `AC-5` | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:84` `rrf_score` (checked in Step 2) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/ingestion.py` | Uses `knn_search` with its own threshold; unchanged. | `REQ-001` |
| `scripts/agent/memory/embedding_client.py` | Sends the text without an instruction prefix; the measurement did the same. | `REQ-001` |
| `scripts/agent/commands/cmd_config_stats.py` | Reports the text-only fallback count. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): with fixed unit vectors, a hit beyond the floor is absent from `search` and present with the floor `0`; `knn_search` is unaffected.
- `AC-2` (`REQ-002`): a query of stop words only, and an unrelated query sharing only stop words with a memory, return no text hit; a query with one content word of a memory returns it.
- `AC-3` (`REQ-003`): of two hits with equal ranks the resolved or recent one comes first; the text-only order is unchanged.
- `AC-4` (`REQ-004`): an all-filtered vector result leaves the mode `hybrid` and the fallback count unchanged; an empty index still counts as before.
- `AC-5` (`REQ-005`): pages and manifests agree with the code and the gates pass.

## Tests
- `tests/agent/memory/test_memory_retriever.py` (`REQ-001`, `REQ-003`, `REQ-004`), `tests/agent/memory/test_fts_text.py` (`REQ-002`), config and factory tests (`REQ-001`).
- After deploy, one unrelated and one related query with the real embedding server (hand-off).

## Documentation Impact
Configuration and memory search pages (`REQ-005`).

## Assumptions
- Decision D-1 (value): floor `1.0`. It gives the fewest unrelated matches at the same recall as 1.02 and 1.05. Raising it trades noise for recall.
- Decision D-2 (default): the code default disables the floor, because another embedding model has another distance scale. Only the configuration file carries the measured value.
- Decision D-3 (lexical rule): one content word after stop-word removal. Two words lose too many short queries.
- Decision D-4 (merged score): multiply, so the factors (at most 0.7 in total) reorder near ranks without replacing the retrieval rank; adding them would dominate a rank-fusion value of about 0.02.
- The measured set is small and synthetic; it sets a starting value, not a calibrated one.
- Overlap judgments (compatible): ltm001, ltm002, ltm004, ltm008 and agentcfg001 edit other statements, keys or sections of the shared files. ctxasm001 and cmdrm001 have only completed rows; taudit002 changes other test cases.- Adversarial verification (2026-12-25): no counter-evidence.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Distance distribution of real stored memories. | Production databases were not read. | The operator tunes the key after use; `0` turns the floor off. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/memory_defaults.py` | Modify | Medium: memory retrieval | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/config_dataclasses.py` | Modify | Medium: memory retrieval | 23 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | Medium: memory retrieval | 14 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_validators.py` | Modify | Medium: memory retrieval | 14 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | Medium: memory retrieval | 10 | High (100% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Medium: memory retrieval | 18 | High (98% single author) | existing cp line at deploy/deploy.sh:156; no change needed |
| `scripts/agent/factory.py` | Modify | Medium: memory retrieval | 19 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/memory/fts_text.py` | Modify | Medium: memory retrieval | N/A: no history | N/A: no history | not applicable (rsynced) |
| `scripts/agent/memory/scoring.py` | Modify | Medium: memory retrieval | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/retriever.py` | Modify | Medium: memory retrieval | 11 | High (96% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low: test only | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_fts_text.py` | Modify | Low: test only | N/A: no history | N/A: no history | not applicable (rsynced) |
| `tests/agent/test_config_dataclasses.py` | Modify | Low: test only | 14 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low: test only | 13 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload.py` | Modify | Low: test only | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Low: test only | 10 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low: documentation or generated | 90 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/config_ownership.yaml` | Modify | Low: documentation or generated | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low: documentation or generated | 51 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low: documentation or generated | 20 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Low: documentation or generated | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low: documentation or generated | 6 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: a new setting and a ranking change.

- Order inside `HybridRetriever.search`: vector scan, existing empty-result fallback, floor, merge, multiply, de-duplication and cap. `rrf_merge` keeps its contract.
- A vector hit's score is the negated distance, so the floor is `-score <= max`.
- `scoring.py` gets `rescore_factors(hit, repo, recency_days, branch, query)`; `score` becomes `-bm25_rank` plus that sum.
- Stop words are two constant sets in the query-term module; the index text is unchanged, so no rebuild is needed.

Consumer scan: `score` is used by the retriever and tests; `HybridRetriever` is built by the factory; `knn_search` by ingestion.

Persisted-schema checklist: not applicable.

Predictable fallout: `config_validators.py` is 28430 B of 32768 B; this and the sibling plans add under 1500 B.

## Implementation steps
1. **Phase 1: Setting**
   - [ ] Add the default and the field to `scripts/shared/memory_defaults.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `config/agent.toml` and `scripts/agent/factory.py` (`REQ-001`).
2. **Phase 2: Retrieval**
   - [ ] Update `scripts/agent/memory/fts_text.py` (`REQ-002`), `scripts/agent/memory/scoring.py` (`REQ-003`) and `scripts/agent/memory/retriever.py` (`REQ-001`, `REQ-003`, `REQ-004`).
3. **Phase 3: Tests**
   - [ ] Update `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_fts_text.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_agent_factory.py`, `tests/agent/services/test_config_reload.py` and `tests/agent/services/test_config_reload_parity.py` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`); confirm the floor case fails before Phase 2.
4. **Phase 4: Manifests and documentation**
   - [ ] Run `tools/generate_reference_table.py` to update `registry/manifests/agent_api.yaml`, `registry/manifests/config_ownership.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (`REQ-005`).
   - [ ] Update `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md` and `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` (`REQ-005`).
5. **Phase 5: Verification and hand-off**
   - [ ] Run the validation plan.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision. After deploy, check one related and one unrelated query.

### Release units
**Unit**: relevance | **Phases**: 1, 2, 3, 4 | **Reason**: the setting, its pinned enumerations and the manifests fail validation when changed separately.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/` | Unit and integration | `uv run pytest tests/agent/memory` | pass | 360 passed before the change |
| config and factory | Unit | `uv run pytest tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py tests/agent/services tests/agent/test_agent_factory.py tests/tools/test_generate_reference_table.py` | pass | Not run for this change at plan time |
| `scripts/` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | clean | Not run: no source change at plan time |
| docs and manifests | Gates | `uv run python tools/generate_reference_table.py --check && uv run python tools/run_validation_gates.py` | pass | Not run: no change at plan time |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | changed lines at least 90% | No `scripts/` diff at plan time |

## Risks
- **Risk**: the floor hides a related memory (cross-language or one-word query). → **Mitigation**: the text path still finds word matches; the value is configurable and `0` disables it.
- **Risk**: the margin between related and unrelated is narrow, so some unrelated memories pass. → **Mitigation**: documented; tune with real data.
- **Risk**: a changed embedding model invalidates the value. → **Mitigation**: the comment names the model; the code default is off.
- **Risk**: a stop word is a real search term. → **Mitigation**: only function words are listed; a test pins technical terms.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Setting | In Progress | — | — |  |
| 2 | Retrieval | In Progress | — | — |  |
| 3 | Tests | In Progress | — | — |  |
| 4 | Manifests and documentation | In Progress | — | — |  |
| 5 | Verification and hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-123804_01_scripts_shared_memory_defaults.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123804_02_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123804_03_scripts_agent_config_section_builders.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123804_04_scripts_agent_services_config_validators.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123804_05_scripts_agent_services_config_field_registry.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123804_06_config_agent.toml.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123804_07_scripts_agent_factory.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123804_08_scripts_agent_memory_fts_text.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123804_09_scripts_agent_memory_scoring.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123804_10_scripts_agent_memory_retriever.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123804_11_tests_agent_memory_test_memory_retriever.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-123804_13_tests_agent_test_config_dataclasses.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-123804_17_registry_manifests_agent_api.yaml.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123804_18_registry_manifests_config_ownership.yaml.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123804_19_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123804_20_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123804_21_docs_23_agent_agent_08_03_configuration-tools-memory.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123804_22_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 4 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211819_ltm007_memory-relevance-threshold.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-100434
- **Evidence revision**: 07bd115eaf274b9ea8d5cadd10b4c1d9a4eb333a
- **Related target files**: `scripts/shared/memory_defaults.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `config/agent.toml`, `scripts/agent/factory.py`, `scripts/agent/memory/fts_text.py`, `scripts/agent/memory/scoring.py`, `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_fts_text.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_agent_factory.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`, `registry/manifests/agent_api.yaml`, `registry/manifests/config_ownership.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/memory_defaults.py` | 1 | AC-1 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/config_dataclasses.py` | 1 | AC-1 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/config_section_builders.py` | 1 | AC-1 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/services/config_validators.py` | 1 | AC-1 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/services/config_field_registry.py` | 1 | AC-1 | `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py` | Explicit in issue |
| REQ-001 | Required Changes | `config/agent.toml` | 1 | AC-1 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/factory.py` | 1 | AC-1 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/memory/fts_text.py` | 2 | AC-2 | `tests/agent/memory/test_fts_text.py` | Explicit in issue |
| REQ-003 | Implementation Intent | `scripts/agent/memory/scoring.py` | 2 | AC-3 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/retriever.py` | 2 | AC-1, AC-3, AC-4 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-003 | Implementation Intent | `scripts/agent/memory/retriever.py` | 2 | AC-1, AC-3, AC-4 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-004 | Step 3 consumer check | `scripts/agent/memory/retriever.py` | 2 | AC-1, AC-3, AC-4 | `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_retriever.py` | 3 | AC-1, AC-3, AC-4 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-003 | Implementation Intent | `tests/agent/memory/test_memory_retriever.py` | 3 | AC-1, AC-3, AC-4 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-004 | Step 3 consumer check | `tests/agent/memory/test_memory_retriever.py` | 3 | AC-1, AC-3, AC-4 | `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes | `tests/agent/memory/test_fts_text.py` | 3 | AC-2 | `tests/agent/memory/test_fts_text.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/test_config_dataclasses.py` | 3 | AC-1 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/test_agent_factory.py` | 3 | AC-1 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/services/test_config_reload.py` | 3 | AC-1 | `tests/agent/services/test_config_reload.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/services/test_config_reload_parity.py` | 3 | AC-1 | `tests/agent/services/test_config_reload_parity.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `registry/manifests/agent_api.yaml` | 4 | AC-5 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `registry/manifests/config_ownership.yaml` | 4 | AC-5 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 4 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 4 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 4 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 4 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-123804 -->
