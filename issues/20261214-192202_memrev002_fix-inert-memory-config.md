# Memory configuration keys are validated and displayed while none of them reaches memory behavior, and their values are duplicated as package literals

## Priority
High

## Summary
Twelve `MemoryConfig` keys are declared, validated, parsed from `config/agent.toml`, and printed by `/config`, yet none of them changes what the memory layer does: eight have no reader outside the configuration plumbing, two are read only to print a value, and two are read only inside the facade no production code constructs (`memrev001`). Each value also exists a second time as a module-level literal or a dataclass default inside `scripts/agent/memory/`. Either plumb the keys into the layer or delete them; the current state documents a tuning surface that has no effect.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Declaration site: `scripts/agent/config_dataclasses.py` `MemoryConfig` (`:225-253`) plus one top-level field.

| Key | Declaration | Plumbing that exists | Duplicated value inside `agent/memory/` | Behavior reader |
|---|---|---|---|---|
| `memory_max_inject_episodic` | `:229` default 3 | validator `config_validators.py:317-321`, display `cmd_config_display.py:148`, TOML `config/agent.toml:134` | `InjectionPolicy.max_episodic` `injection.py:100` = 3 | none |
| `memory_min_importance` | `:230` default 0.3 | display `cmd_config_display.py:149`, builder `config_section_builders.py:259-260,313`, TOML `:135` | `InjectionPolicy.min_importance` `injection.py:101` = 0.3 | none (display only) |
| `memory_embed_enabled` | `:232` default True | cross-field check `config_dataclasses.py:286-288`, display `cmd_config_display.py:147`, TOML `:137` | `EmbeddingClient.__init__(enabled=...)` parameter `embedding_client.py:129`, stored `:140`, gate `:188`; `EmbeddingClientStatus.enabled` `:48` | none: only the facade no production code builds could pass it (`memory/services.py:56`) |
| `memory_dedup_threshold` | `:239` default 0.3, comment "L2 distance threshold for deduplication" (`:238`) | builder `config_section_builders.py:267-268,318`, TOML `:140` | `DedupPolicy.threshold` `enums.py:66` = 0.3; effective table `DEDUP_THRESHOLDS` `enums.py:71-76` (0.98/0.98/0.90/0.85) | none (see `memrev003`) |
| `memory_max_content_chars` | `:241` default 500 | builder `:262-263,314`, TOML `:143` | `CONTENT_MAX_CHARS` `models.py:18` = 500, `extract.py:289` default, `ingestion.py:64` default 500, `InjectionPolicy.max_snippet_length` `injection.py:103` = 500 | none |
| `memory_embed_timeout_sec` | `:243` default 5.0 | validator `config_validators.py:325-329`, builder, TOML `:142` | `EmbeddingClientConfig.timeout` `embedding_client.py:37` = 5.0 | none |
| `memory_fts_limit` | `:245` default 50 | validator `:286-290` | `_FTS_CANDIDATE_LIMIT` `retriever.py:33` = 50, defaults `:97`, `:261` | none, and the key is absent from `config/agent.toml` |
| `memory_rrf_k` | `:247` default 60 | validator `:295-297`, builder `:275` | `RRF_K` `rrf.py:9` = 60, `retriever.py:262` default | none, and the key is absent from `config/agent.toml` |
| `memory_recency_days` | `:249` default 7.0 | validator `:309-313` | `retriever.py:98` and `:263` defaults = 7.0 | none, and the key is absent from `config/agent.toml` |
| `memory_local_only` | `:251` default False | validator `:573-575`, TOML `:141` | `EmbeddingClientConfig.local_only` `embedding_client.py:41` = False, gate `:132-136` | none: no code passes the configured value to `EmbeddingClientConfig` |
| `memory_max_events_per_session` | `:253` default 20 | validator `:391-396`, TOML `:144` | `MAX_EVENTS_PER_SESSION` `extract.py:47` = 20, `ExtractionPolicy.max_events_per_session` `extract.py:124` | none |
| `agent_memory_max_startup_snippets` | `config_dataclasses.py:469` default 10 | own validator `config_dataclasses.py:487-490`, builder `config_builders.py:221-223` | no counterpart | none, and the key is absent from `config/agent.toml` |

Contrast - keys that do drive behavior: `memory_embed_url` (`services/mcp_health.py:441` health probe), `memory_embed_dim` (`startup_validation.py:169-181` startup FATAL), and the five `memory_episodic_retention_*` keys (`commands/db_session_ops.py:95-99` -> `db/episodic_retention.py`).

- `use_memory_layer` (`config_dataclasses.py:228`) is the documented enable switch (`docs/23_agent/agent_11_01_memory-overview-and-modes.md:79,88`; `agent_11_03_memory-module-reference.md:46` "Gate behavior (`use_memory_layer = false` bypass)"). Its only behavior reader is `MemoryServices.get_activation_mode()` (`memory/services.py:48-50`), a method with no production caller, so the switch currently changes only the startup banner line (`startup_banner.py:68-74`).
- `docs/23_agent/agent_11_03_memory-module-reference.md:74` states "Chunk splitting occurs for content exceeding `memory_max_content_chars`", and `agent_08_03_configuration-tools-memory.md:71` states "`memory_max_content_chars` is a per-entry storage limit". The value the code applies is `models.py:18`, not the config key.
- `agent_08_03_configuration-tools-memory.md:56-63` presents a mode table driven by `use_memory_layer`, `memory_embed_enabled`, and the embedding circuit; the mode it describes is `MemoryServices.get_activation_mode()` output, which production never computes (`memrev001`, `memrev005`).
- `ProductionConfigValidator` (`agent/production_config_validator.py`) rejects unknown keys in a deployed file: `agent_08_03_configuration-tools-memory.md:70` records that the removed `memory_max_inject_semantic` key "is rejected as an unknown key" when a deployed file still carries it. Key removal therefore has a deployment consequence.
- `agent_08_03_configuration-tools-memory.md:70` already applies this reasoning to one key: "`memory_min_importance` is still defined and displayed but read by no retrieval or injection code, so it is not supported configuration". The same condition holds for the other eleven.
- The gap is invisible to the suite: configuration tests assert parsing (`tests/agent/test_config_builders.py:239,309`, `tests/agent/commands/test_agent_cmd_config.py`), and the memory tests construct the policies directly (`tests/agent/memory/test_memory_layer.py:102` `dedup_policy=DedupPolicy(threshold=dedup_threshold)`), so no test connects a configured value to memory behavior.

## Problem
- The configuration surface lies: eleven keys and one TOML block advertise tunables, and editing any of them changes only printed text.
- Four values (500, 50, 60, 7.0, 20, 5.0, 0.3) exist twice - once in `MemoryConfig` and once inside `scripts/agent/memory/` - so a future edit to a key silently disagrees with the literal the code uses.
- Three keys (`memory_fts_limit`, `memory_rrf_k`, `memory_recency_days`) are validated and have dataclass defaults but appear in no `agent.toml`, so they are neither documented in the shipped configuration nor reachable.
- `agent_memory_max_startup_snippets` names a startup injection surface the retired memory model owned (SHARED-003), so its presence in `AgentConfig` invites a reader to look for a startup snippet path that does not exist.

## Reason for Change
- Configuration truth: a key that cannot change behavior is documentation debt with a validator attached.
- Consistency: duplicated constants drift; the repository already treats a single source of truth as a contract (see `skills/DESIGN.md` Shared Vocabulary).
- Operational clarity: operators editing `config/agent.toml` today get no signal that their edit had no effect.
- Production use (2026-12-15): once the layer runs in `/opt/llm`, every inert key becomes a live misconfiguration risk, because operators would believe they tuned a running subsystem.

## Implementation Intent
`memrev001` was decided on 2026-12-15 as Option A (wire the layer for production use). Option A (plumb) below is therefore the chosen direction, and Option B (delete) is rejected as the general direction; deletion stays available only per key for a key the wired layer has no use for (see Unresolved Questions).

Option A - plumb (CHOSEN 2026-12-15; `memrev001` wires the layer):
- Build the policy objects from `ctx.cfg.memory` at the single construction site: `InjectionPolicy(max_episodic=..., min_importance=..., max_snippet_length=...)`, `ExtractionPolicy(max_events_per_session=...)`, `DedupPolicy(threshold=...)`, `EmbeddingClientConfig(timeout=..., local_only=..., enabled=...)`, and the retriever's `fts_limit`/`rrf_k`/`recency_days` arguments.
- Keep one source of truth for each default: the dataclass default or the package constant, not both. Delete the duplicate literal or make it read the config at the construction boundary.
- Add the three missing keys to `config/agent.toml` with their current defaults, or drop them from `MemoryConfig` if the layer never needs them.

Option B - delete (REJECTED as the general direction on 2026-12-15; applies only to a key the wired layer does not need):
- Remove the keys with no reader (`memory_max_content_chars`, `memory_embed_timeout_sec`, `memory_fts_limit`, `memory_rrf_k`, `memory_recency_days`, `memory_local_only`, `memory_max_events_per_session`, `agent_memory_max_startup_snippets`) from `MemoryConfig`/`AgentConfig`, their validators from `config_validators.py` and `config_field_registry.py`, their builder lines in `config_section_builders.py`/`config_builders.py`, their display rows, and their `config/agent.toml` lines in the same commit.
- Keep the package constants as the single source, and state in `docs/23_agent/agent_08_03_configuration-tools-memory.md` which memory knobs exist.

## Target Files or Areas
- `scripts/agent/config_dataclasses.py` (`:225-253`, `:469`, `:487-490`)
- `scripts/agent/services/config_validators.py` (memory validators `:286-396`, `:573-575`), `scripts/agent/services/config_field_registry.py` (`:56-57` registration)
- `scripts/agent/config_section_builders.py` (`:240-330`), `scripts/agent/config_builders.py` (`:221-223`)
- `scripts/agent/commands/cmd_config_display.py` (`:146-149`)
- `config/agent.toml` (`:133-144`)
- `scripts/agent/memory/injection.py` (`:100-103`), `scripts/agent/memory/extract.py` (`:44-47`, `:120-124`, `:289`), `scripts/agent/memory/retriever.py` (`:33`, `:97-98`, `:261-263`), `scripts/agent/memory/rrf.py` (`:9`), `scripts/agent/memory/embedding_client.py` (`:37`, `:41`), `scripts/agent/memory/enums.py` (`:66`), `scripts/agent/memory/models.py` (`:17-18`)
- `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `agent_11_03_memory-module-reference.md`

## Required Changes
- Decide per key: plumb, delete, or keep with a stated reason, and record the decision in the implementation procedure before editing.
- If a key is removed, remove it from the dataclass, the validator, the field registry, the builder, the display rows, `config/agent.toml`, and the tests in the same commit, and note the deployment consequence: a deployed `agent.toml` still carrying the key is rejected at startup by `ProductionConfigValidator`.
- If a key is plumbed, make the construction site the only place that reads it, and delete the duplicate default inside the package.
- Update `docs/23_agent/agent_08_03_configuration-tools-memory.md` and `agent_11_03_memory-module-reference.md:56,74` so each documented knob names the code that applies it.

## Constraints
- Do not change behavior in the same commit as a key removal; the removal must be a no-op for behavior, provable because the key had no reader.
- Keep `memory_embed_url`, `memory_embed_dim`, and the five `memory_episodic_retention_*` keys untouched: they are live.
- Do not reintroduce the retired dual-model keys (`memory_retention_days`, `memory_max_pinned`, `memory_max_inject_semantic`): ADR-008 and `agent_08_03_configuration-tools-memory.md:70` retire them, and `tests/tools/test_removed_memory_surface_scan.py` guards retired names.
- The values themselves are already settled by done work and must not be re-argued here (for example the dedup threshold semantics belong to `memrev003`, the RRF constant discussion is out of scope).
- `docs/` stays English; `config/agent.toml` comments stay consistent with the "Owned keys" block at `:130-131`.

## Acceptance Criteria
- For each retained key, a test proves the configured value changes the layer's behavior (for example a configured `memory_fts_limit` changing `retriever.candidate_limit()`), not merely that the key parses.
- For each removed key: `rg -n "<key>" scripts config tests docs` returns no match, and `uv run python -c "from agent.config_dataclasses import MemoryConfig"` shows no field.
- No value appears in both `MemoryConfig` and a `scripts/agent/memory/` literal.
- `uv run pytest tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py tests/agent/commands -q`, `uv run ruff check .`, `uv run mypy scripts`, and `uv run python tools/check_config_fields.py` (if the repository gate reports this field set) stay green.

## Testing Expectations
- Before the change, add a characterization test that pins the currently applied values (500, 50, 60, 7.0, 20, 5.0) through the package entry points, so the change is provably behavior-neutral or behavior-changing.
- After a plumb, extend `tests/agent/memory/test_memory_layer.py` fixtures to build the policies from a `MemoryConfig` instead of literals, and assert at least one configured value reaches `InjectionPolicy`, `ExtractionPolicy`, `DedupPolicy`, and `EmbeddingClientConfig`.
- After a delete, remove the corresponding builder and validator tests rather than leaving them asserting a removed key (`tests/agent/test_config_builders.py:239,309`).

## Documentation Impact
- `docs/23_agent/agent_08_03_configuration-tools-memory.md`: the key table (`:56-71`) and the "not supported configuration" paragraph (`:70`).
- `docs/23_agent/agent_11_03_memory-module-reference.md`: the defaults section (`:56`) and the chunk-limit claim (`:74`).
- `config/agent.toml` Memory block comments.
- Applies under the `docs/00_index.md` task-scope mapping for configuration and memory module-reference pages.

## Out of Scope
- Which dedup threshold the canonical path should use (`memrev003`).
- The wiring decision itself (`memrev001`); this issue only inherits it.
- The `/stats` memory counters (`memrev005`) and the unreachable `EPISODIC_MEMORY` budget stage (`memrev008`).
- RAG-side RRF constant consolidation (`scripts/rag/`), which is a separate area with its own review.
- Retention configuration, which is live.

## Dependencies
- Must follow `memrev001`, decided 2026-12-15 as Option A: the keys are to be plumbed at the construction site that issue adds, not deleted. Ship the plumbing in the same release as, or immediately after, that construction site, so no production process runs the layer on the package literals while the config keys stay inert.
- `mcprev010` and the startup-path issues (`startuprev*`) touch `config_dataclasses.py` and `config_section_builders.py`; land this issue's config edits in their own commit so a memory-key removal is separable from an unrelated config change.
- Independent of `memrev003` (dedup semantics), but the two must not both edit `enums.py:66-76` in the same commit.

## Unresolved Questions
- Resolved 2026-12-15 (`memrev001` Option A): the twelve keys are the tuning surface of a layer now intended for production; plumb them.
- Whether the three keys absent from `config/agent.toml` (`memory_fts_limit`, `memory_rrf_k`, `memory_recency_days`) were intentionally left unshipped or simply never added: `不明`.
- Whether the deployment hosts carry any of these keys in a live `/opt/llm` configuration file that would break on removal: `不明`. Now needed only for a key still chosen for deletion (`agent_memory_max_startup_snippets`, or an unshipped key the owner drops); a deployment inspection is required before deleting any.
- Whether `agent_memory_max_startup_snippets` was meant to cap Repository Context startup injection instead: `不明`. It has no memory-side counterpart, so it remains the default delete candidate even under the plumb direction.

## AI Implementation Instruction
First re-derive the table in Background with `rg` against the current tree; do not trust this issue's line numbers blindly. Then, for each key, run `rg -n "<key>" scripts config tests docs` and record every hit before editing. Option A is chosen (2026-12-15): add the construction-site read first, prove the value reaches the policy object with a test, and only then delete the duplicate literal in the package. Delete a key (the former Option B path: everywhere in one commit, configuration test modules first, then the full suite) only for a key the owner explicitly drops. Never leave a key that is validated but unread.

## Traceability
- Finding: configuration surface without behavior readers plus duplicated constants.
- Evidence: `scripts/agent/config_dataclasses.py:228-253,469`; `scripts/agent/services/config_validators.py:286-396,573-575`; `scripts/agent/config_section_builders.py:240-330`; `scripts/agent/config_builders.py:221-223`; `scripts/agent/commands/cmd_config_display.py:146-149`; `scripts/agent/memory/injection.py:100-103`; `extract.py:44-47,120-124,289`; `retriever.py:33,97-98,261-263`; `rrf.py:9`; `embedding_client.py:37,41`; `enums.py:66-76`; `models.py:17-18`; `config/agent.toml:133-144`.
- Docs claims involved: `docs/23_agent/agent_08_03_configuration-tools-memory.md:56-63,70-71`; `agent_11_01_memory-overview-and-modes.md:79,88`; `agent_11_03_memory-module-reference.md:46,56,74`.
- Related open issues: `memrev001`, `memrev003`, `memrev005`.
- Related done work: `memcfg001`, `amem003`, `memc002`, `agent_08_03` key-history paragraph.
