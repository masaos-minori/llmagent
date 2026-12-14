# The deduplication threshold has three sources and the configured one is never the value the canonical path applies

## Priority
High

## Summary
`memory_dedup_threshold` is shipped in `config/agent.toml` and documented as the deduplication threshold, but the only value the near-duplicate path applies is `DEDUP_THRESHOLDS["CONVERSATION"] = 0.85`. The `DedupPolicy.threshold` fallback the configuration would reach is unreachable, the enum field that would carry the configured value has no reader at all, and three of the four threshold-table keys are never looked up. One source of truth must be chosen.

## Background
Evidence label for every bullet: `Explicit in code`, verified by repository scan on 2026-12-14.

Three sources of the same number:
1. `config/agent.toml:140` `memory_dedup_threshold = 0.3`, declared at `scripts/agent/config_dataclasses.py:239` with the comment at `:238` "L2 distance threshold for deduplication", parsed by `scripts/agent/config_section_builders.py:267-268,318`.
2. `scripts/agent/memory/enums.py:63-67` `DedupPolicy` dataclass: `action: DedupAction = DedupAction.SKIP_NEW` (`:66`) and `threshold: float = 0.3` (`:67`).
3. `scripts/agent/memory/enums.py:70-76` `DEDUP_THRESHOLDS: dict[str, float] = {"RULE": 0.98, "DECISION": 0.98, "FAILURE": 0.90, "CONVERSATION": 0.85}`.

What the code actually applies:
- `scripts/agent/memory/ingestion.py:74` stores the policy (`self._dedup_policy = dedup_policy or DedupPolicy()`).
- `scripts/agent/memory/ingestion.py:173-178` `_canonical_dedup_threshold()` returns `DEDUP_THRESHOLDS.get("CONVERSATION", self._dedup_policy.threshold)`. The literal table always contains `"CONVERSATION"`, so the fallback that would use the policy value can never be selected.
- `scripts/agent/memory/ingestion.py:180-199` `_canonical_neighbor_ids()` compares `-hit.score < threshold` per candidate (vec0 MATCH returns negative distances, so `-hit.score` is the distance) and returns the neighbors below `0.85`.
- Net effect: the near-duplicate threshold is the constant 0.85 in every construction, including constructions that pass a different policy value.

Dead parts of the same surface:
- `DedupPolicy.action` has no reader. `rg -n "\.action" scripts/agent/memory/ingestion.py` returns nothing; `DedupAction` appears only at `enums.py:56-60`, `enums.py:66`, and the re-export/manifest surface (`memory/__init__.py:19,47`; `registry/manifests/memory_api.yaml:42-45`).
- Three of the four `DEDUP_THRESHOLDS` entries are never read: `rg -n "DEDUP_THRESHOLDS" scripts tests` returns only `ingestion.py:23` (import), `enums.py:70` (definition), and `ingestion.py:178` (the single lookup, keyed by the literal `"CONVERSATION"`).
- The table keys are not `EventType` values. `EventType` (`enums.py:20-28`) is `failure`, `resolution`, `review_finding`, `investigation_result`, `work_result`, `decision_history` (lower case, no `rule`, no bare `decision`), so `"RULE"`, `"DECISION"`, `"FAILURE"` match no current enum member and no `ResolutionState` or `RelationType` member either. They do match the four retired dual-model memory types, which are also the four members of `SourceType` (`types.py:20-23`: `CONVERSATION`, `DECISION`, `RULE`, `FAILURE`); the retired model is tracked under ADR-008/SHARED-003 and its vocabulary is the subject of `memrev010`.

The suite already records the bypass:
- `tests/agent/memory/test_memory_layer.py:622-639` `test_canonical_threshold_reads_the_conversation_key` docstring: "The canonical path reads the threshold table's conversation key, not the policy value. The policy threshold here is below the neighbor distance, so a link proves the table key (0.85) is the one the canonical path uses." It builds the service with `dedup_threshold=0.05` (`:628`) and a neighbor at `score=-0.1` (`:632-634`), so the link happens because `0.1 < 0.85`.
- Other tests pass `dedup_threshold=0.9` (`:659`, `:666`) and pass for reasons unrelated to that value, so the parameter reads as coverage while it changes nothing.

Docs claims:
- `docs/23_agent/agent_08_03_configuration-tools-memory.md:75` "Injection counts, FTS candidate limit, RRF constant, recency window and the deduplication threshold are plain parameters defined by `MemoryConfig`."
- `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:57` and `agent_11_03_memory-module-reference.md:62` and `agent_11_01_memory-overview-and-modes.md:113` describe the near-duplicate `duplicate_of` relation without naming which value governs it.

## Problem
- A shipped configuration key has no effect: setting `memory_dedup_threshold = 0.1` or `0.9` changes nothing, while `config_dataclasses.py:238` states it is the L2 distance threshold and `agent_08_03:75` states it is a plain parameter.
- The applied value (0.85) is 2.8x the documented and configured value (0.3), so anyone reasoning about dedup strictness from the configuration reasons from the wrong number.
- The table's three unused entries carry a per-event-type design the code does not implement, keyed by vocabulary that no current enum defines, which reads as an extension point without a contract.
- The dead `DedupPolicy.action` field and `DedupAction` enum enlarge the public surface (`__all__`, manifest, generated reference) without behavior.

## Reason for Change
- Correctness: dedup behavior is a data-quality control on `episodic_events`; its threshold must have one auditable source.
- Truth: a shipped key and two documents describe a tunable that does not exist.
- Architecture: keeping three candidate sources invites the next contributor to wire the wrong one.

## Implementation Intent
Choose one source and delete the others. Both directions are defensible; the owner decides which.

Option A - configuration-driven:
- At the single construction site (`memrev001`), build `DedupPolicy(threshold=cfg.memory.memory_dedup_threshold, ...)`.
- Make `_canonical_dedup_threshold()` (`ingestion.py:173-178`) read the policy only, and drop the `DEDUP_THRESHOLDS` lookup, or keep the table only if per-type thresholds are actually implemented - then look it up by the event's own `EventType`, not by a hardcoded `"CONVERSATION"`.

Option B - constant-driven:
- Remove `memory_dedup_threshold` with the rest of the inert keys (`memrev002`) and remove the unreachable fallback so the threshold is plainly `DEDUP_THRESHOLDS["CONVERSATION"]` or one module constant, e.g. `_CANONICAL_DEDUP_THRESHOLD: Final[float]`.
- Delete the three entries no code reads, unless Option A's per-type lookup is adopted in the same decision.

Either way:
- Decide `DedupPolicy.action`/`DedupAction`: give it behavior or delete it together with its `__all__` and manifest entries (`memrev010` handles the shared vocabulary step).
- Document the sign convention at the comparison site, since `-hit.score < threshold` is the only place the distance-to-threshold relationship appears.

## Target Files or Areas
- `scripts/agent/memory/enums.py` (`:56-76`)
- `scripts/agent/memory/ingestion.py` (`:52-80` constructor, `:173-199` threshold and neighbor selection)
- `scripts/agent/memory/__init__.py` (`:19`, `:47-48`)
- `registry/manifests/memory_api.yaml` (`:42-50`)
- `scripts/agent/config_dataclasses.py` (`:238-239`), `scripts/agent/config_section_builders.py` (`:267-268,318`), `config/agent.toml` (`:140`)
- `tests/agent/memory/test_memory_layer.py` (`:93-102`, `:622-639`, `:659`, `:666`)

## Required Changes
- Collapse to one threshold source and remove the unreachable fallback expression at `ingestion.py:178`.
- Under Option A, add a test that a configured value changes the neighbor selection; under Option B, remove the key from the dataclass, validator, builder, TOML, and tests in the same commit as `memrev002` prescribes.
- Keep `tests/agent/memory/test_memory_layer.py:622-639` as the characterization lock and update it to assert the chosen source instead of the table key.
- Regenerate `docs/23_agent/agent_11_04_memory-module-reference-generated.md` if the manifest entries for `DedupAction`/`DedupPolicy` change (`uv run python tools/generate_reference_table.py --manifests`).

## Constraints
- Do not silently change the effective 0.85 value: the numeric behavior is what production currently does, and any change needs the owner's approval recorded in the procedure. (`不明` whether 0.85 was chosen deliberately.)
- Do not re-litigate the exact-hash dedup scope: `memc002` settled it (full-scope `iter_events` rather than a capped page, `ingestion.py:157-168`), and `agent_11_02:57` documents it.
- Do not change vec0 distance semantics or the `knn_search` bound (`retriever.py:188-237`); this issue is about the threshold source only.
- `enums.py` is also the target of `memrev009` (module consolidation) and `memrev010` (vocabulary): land this issue's edits in their own commit so a threshold decision stays separable from a module move.

## Acceptance Criteria
- Exactly one expression determines the near-duplicate threshold, and `rg -n "DEDUP_THRESHOLDS|memory_dedup_threshold|DedupPolicy" scripts` shows no second candidate source.
- Under Option A: changing `memory_dedup_threshold` in a test configuration changes `_canonical_neighbor_ids()` output. Under Option B: the key is absent from `MemoryConfig`, `config/agent.toml`, and the builder, and the threshold constant has a single named definition.
- No public name in `memory/__init__.py:__all__` or `memory_api.yaml` refers to a value no code reads.
- `uv run pytest tests/agent/memory -q`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green.

## Testing Expectations
- Mutation check: perturb the chosen threshold constant and confirm at least one test fails. Today only the distance arrangement in `test_memory_layer.py:632-634` would notice, and it would not notice a change below 0.1, so strengthen it before relying on it.
- Add a case where the configured (or policy) value and the old constant disagree, proving which one the code honors.
- Keep `test_memory_layer.py:622-639` passing with its docstring rewritten to the new source of truth.

## Documentation Impact
- `docs/23_agent/agent_08_03_configuration-tools-memory.md:75` must stop presenting the dedup threshold as a `MemoryConfig` parameter unless Option A makes it true.
- `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:57`, `agent_11_03_memory-module-reference.md:62`, and `agent_11_01_memory-overview-and-modes.md:113` gain the governing value and its home.
- `agent_11_04_memory-module-reference-generated.md` regenerates if manifest entries change.

## Out of Scope
- The fate of the other eleven inert keys (`memrev002`), which shares the removal mechanics.
- The wiring decision (`memrev001`).
- `SourceType` and the retired dual-model vocabulary beyond `DEDUP_THRESHOLDS` keys (`memrev010`).
- Exact-hash dedup scope and embedding validation hardening, completed under `memc001`/`memc002`.
- The sub-2KB module merge (`memrev009`).

## Dependencies
- Follows `memrev001`: Option A of this issue is only available once a construction site exists that could read the config.
- Shares `config_dataclasses.py`/`config_section_builders.py`/`config/agent.toml` edits with `memrev002`; run them as separate commits, and if both are accepted, do the threshold decision first because it determines whether the key survives.
- `memrev010` decides `DedupAction`'s removal and the manifest rewrite; if `memrev010` lands first, this issue must not re-add `DedupAction` to `__all__`.

## Unresolved Questions
- Whether per-event-type thresholds were intended (which would make the `RULE`/`DECISION`/`FAILURE` entries a real design) or whether only one threshold was ever intended: `不明`.
- Whether 0.85 is the approved value or a placeholder inherited from an earlier model: `不明`. No docs line or done issue records the number's rationale.
- Whether `DedupAction.SKIP_NEW` is reserved for a future "replace the older event" policy: `不明`.
- Whether the L2-distance framing in `config_dataclasses.py:238` is even the right unit for vec0 distances at 1024 dimensions: `不明`; the numeric plausibility of 0.3 versus 0.85 was not evaluated here.

## AI Implementation Instruction
Do not start by editing `ingestion.py`. First run `rg -n "DEDUP_THRESHOLDS|memory_dedup_threshold|DedupPolicy|DedupAction" scripts config tests docs registry` and record every hit, then confirm that `ingestion.py:178`'s fallback is unreachable by checking the table's keys. Apply the chosen option in one commit that also updates the manifest and regenerates `agent_11_04` if a manifest entry changed. Write the sign convention as a comment at the comparison site. If the owner has not chosen an option, stop and ask; do not pick 0.85 versus 0.3 on your own.

## Traceability
- Finding: duplicated, partly unreachable source of a behavior-governing threshold.
- Evidence: `scripts/agent/memory/ingestion.py:74,173-199`; `scripts/agent/memory/enums.py:56-76`; `scripts/agent/config_dataclasses.py:238-239`; `scripts/agent/config_section_builders.py:267-268,318`; `config/agent.toml:140`; `scripts/agent/memory/__init__.py:19,47-48`; `registry/manifests/memory_api.yaml:42-50`; `tests/agent/memory/test_memory_layer.py:93-102,622-639,659,666`.
- Docs claims involved: `docs/23_agent/agent_08_03_configuration-tools-memory.md:75`; `agent_11_02_memory-gate-data-model-search.md:57`; `agent_11_03_memory-module-reference.md:62`; `agent_11_01_memory-overview-and-modes.md:113`.
- Related open issues: `memrev001`, `memrev002`, `memrev010`.
- Related done work: `memc002` (exact dedup scope, embedding contract), `amem003` (canonical episodic core).
