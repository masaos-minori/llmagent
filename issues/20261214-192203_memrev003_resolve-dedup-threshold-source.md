# The deduplication threshold has three sources and the configured one is never the value the canonical path applies

## Priority
High

## Decision
- Decided 2026-12-15 by the owner, on the reviewer's recommendation: **Option A (configuration-driven), shipped value 0.3, calibrated on real data before production enablement.** Option B is rejected.
- Rationale: (1) the canonical path only records `DUPLICATE_OF` relations and never skips a write, so it corresponds to the legacy `_link_duplicates`, which read the configured policy value (0.3), not to the legacy `_has_near_duplicate` skip gate that read the per-type table; (2) a relation protects an event from retention deletion (`scripts/db/episodic_retention.py:31-35`), so a loose threshold makes events permanently undeletable and grows `session.sqlite`; (3) the per-type table is retired vocabulary (`memrev010`) and three of its four entries are never read.
- Still open: embedding model and server normalization (`--embd-normalize`) are not recorded in the repository; real distance distributions have not been measured (this host cannot reach the LLM).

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

Origin and consequence (verified 2026-12-15 from `git show 7ff51239c` and `scripts/db/episodic_retention.py`):
- The legacy ingestion used two thresholds on the same L2 distance: `_has_near_duplicate` (skip gate) read the per-type `DEDUP_THRESHOLDS` table, and `_link_duplicates` (record links) read `self._dedup_policy.threshold`, i.e. the configured 0.3. The canonical path (`amem003`) only records links, yet reads the skip gate's table key `CONVERSATION` (0.85); the likely cause is a wrong legacy source carried over, but no record states the intent (`不明`).
- If the embeddings are L2-normalized unit vectors (unverified), distance d relates to cosine similarity by d^2 = 2(1 - cos): 0.3 is about cos 0.955 (a plausible near-duplicate), 0.85 is about cos 0.64 (loose enough to link different content), 0.2 is cos 0.98.
- `episodic_relations` is read only by the retention protection clause (`episodic_retention.py:31-35`, any relation protects the event) and by `session_consistency.py`; retrieval, scoring, and injection never read it. A loose threshold therefore writes up to 5 relations per event (`limit=5`) and makes those events non-deletable, defeating retention.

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
- Production use (2026-12-15): the wired layer will deduplicate real events with whichever value ships, so the choice moves from a documentation question to a data-quality decision.

## Implementation Intent
Choose one source and delete the others.

Decided 2026-12-15: Option A (see Decision). `memrev001` was decided as Option A (wire the layer), so this threshold is a live data-quality and capacity control in production. Option B is rejected and kept below only for the record.

Option A - configuration-driven (CHOSEN 2026-12-15):
- At the single construction site (`memrev001`), build `DedupPolicy(threshold=cfg.memory.memory_dedup_threshold, ...)`.
- Make `_canonical_dedup_threshold()` (`ingestion.py:173-178`) read the policy only, and delete `DEDUP_THRESHOLDS` (`enums.py:70-76`): its three unread entries and the `CONVERSATION` lookup are retired vocabulary and the wrong legacy source for a link-only path. Per-type thresholds are not adopted.
- Ship `memory_dedup_threshold = 0.3` (already the `config/agent.toml:140` value and the dataclass default). Treat it as provisional: reword the comment at `config_dataclasses.py:238` to state it is an L2 distance whose cosine reading assumes normalized vectors, and make a calibration on real event pairs a completion condition for production enablement.
- Calibration: on a host that reaches the embedding server, compute the distance distribution of known near-duplicate and non-duplicate event pairs and confirm 0.3 separates them; script it under `tools/` if it is run more than once (`AGENTS.md` Global Rule 7). Do not change the shipped value without the owner's approval of the measured result.

Option B - constant-driven (REJECTED 2026-12-15; kept for the record):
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
- Add a test that a configured value changes the neighbor selection (Option A). The Option B path (removing the key) is rejected.
- Keep `tests/agent/memory/test_memory_layer.py:622-639` as the characterization lock and update it to assert the chosen source instead of the table key.
- Regenerate `docs/23_agent/agent_11_04_memory-module-reference-generated.md` if the manifest entries for `DedupAction`/`DedupPolicy` change (`uv run python tools/generate_reference_table.py --manifests`).

## Constraints
- The effective value moves from 0.85 to 0.3 by owner approval (2026-12-15). 0.85 is what the code applies today in every construction, tests included, but production does not run this path yet (`memrev001`), so no stored production data is affected. Do not ship any value other than the approved 0.3 without a new owner decision based on the calibration; record the approval and the calibration result in the implementation procedure.
- Do not re-litigate the exact-hash dedup scope: `memc002` settled it (full-scope `iter_events` rather than a capped page, `ingestion.py:157-168`), and `agent_11_02:57` documents it.
- Do not change vec0 distance semantics or the `knn_search` bound (`retriever.py:188-237`); this issue is about the threshold source only.
- `enums.py` is also the target of `memrev009` (module consolidation) and `memrev010` (vocabulary): land this issue's edits in their own commit so a threshold decision stays separable from a module move.

## Acceptance Criteria
- Exactly one expression determines the near-duplicate threshold, and `rg -n "DEDUP_THRESHOLDS|memory_dedup_threshold|DedupPolicy" scripts` shows no second candidate source.
- Changing `memory_dedup_threshold` in a test configuration changes `_canonical_neighbor_ids()` output, and a test where the configured value and the old 0.85 disagree proves the configured one wins. `DEDUP_THRESHOLDS` no longer exists.
- The calibration result (distance distribution and the chosen separation point) is recorded in the implementation procedure before production enablement.
- No public name in `memory/__init__.py:__all__` or `memory_api.yaml` refers to a value no code reads.
- `uv run pytest tests/agent/memory -q`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green.

## Testing Expectations
- Mutation check: perturb the chosen threshold constant and confirm at least one test fails. Today only the distance arrangement in `test_memory_layer.py:632-634` would notice, and it would not notice a change below 0.1, so strengthen it before relying on it.
- Add a case where the configured (or policy) value and the old constant disagree, proving which one the code honors.
- Keep `test_memory_layer.py:622-639` passing with its docstring rewritten to the new source of truth.

## Documentation Impact
- `docs/23_agent/agent_08_03_configuration-tools-memory.md:75` stays true once Option A lands; state the L2-distance meaning and the 0.3 value there.
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:203` carries `unverified: compared as L2 distance, while the per-type values are on a 0-1 scale`; update it when the table is deleted and the calibration is recorded.
- `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:57`, `agent_11_03_memory-module-reference.md:62`, and `agent_11_01_memory-overview-and-modes.md:113` gain the governing value and its home.
- `agent_11_04_memory-module-reference-generated.md` regenerates if manifest entries change.

## Out of Scope
- The fate of the other eleven inert keys (`memrev002`), which shares the removal mechanics.
- The wiring decision (`memrev001`).
- `SourceType` and the retired dual-model vocabulary beyond `DEDUP_THRESHOLDS` keys (`memrev010`).
- Exact-hash dedup scope and embedding validation hardening, completed under `memc001`/`memc002`.
- The sub-2KB module merge (`memrev009`).

## Dependencies
- Follows `memrev001` (decided 2026-12-15, Option A: wire the layer): the construction site that issue adds is where Option A of this issue reads the config. The threshold decision must be recorded before that construction site ships.
- Shares `config_dataclasses.py`/`config_section_builders.py`/`config/agent.toml` edits with `memrev002`; run them as separate commits, and if both are accepted, do the threshold decision first because it determines whether the key survives.
- `memrev010` decides `DedupAction`'s removal and the manifest rewrite; if `memrev010` lands first, this issue must not re-add `DedupAction` to `__all__`.

## Unresolved Questions
- Resolved 2026-12-15: per-event-type thresholds are not adopted; one configured threshold governs the link-only path. 0.85 was the legacy skip-gate value for the retired `CONVERSATION` type and is not carried forward.
- Which embedding model serves `embed-llm`, and whether the server L2-normalizes vectors (`--embd-normalize`): `不明`. Neither is recorded in the repository (`docs/90_deployment/deployment_01_deployment.md:73` leaves the model to the operator). It decides whether 0.3 reads as cosine 0.955.
- Whether 0.3 separates near-duplicates from distinct events on real data: `不明`, because it has not been measured; the calibration step above resolves it.
- Whether `DUPLICATE_OF` relations should block retention deletion at all: `不明`. Only the retention protection clause reads the relation, so every linked event becomes permanently undeletable. This is outside this issue; propose a separate issue rather than changing retention here.
- Whether `DedupAction.SKIP_NEW` is reserved for a future "replace the older event" policy: `不明`.
- Whether the L2-distance framing in `config_dataclasses.py:238` is even the right unit for vec0 distances at 1024 dimensions: `不明`; the numeric plausibility of 0.3 versus 0.85 was not evaluated here.

## AI Implementation Instruction
Option A is decided (2026-12-15). Do not start by editing `ingestion.py`. First run `rg -n "DEDUP_THRESHOLDS|memory_dedup_threshold|DedupPolicy|DedupAction" scripts config tests docs registry` and record every hit, then confirm that `ingestion.py:178`'s fallback is unreachable by checking the table's keys. Apply the chosen option in one commit that also updates the manifest and regenerates `agent_11_04` if a manifest entry changed. Write the sign convention as a comment at the comparison site. The shipped value is 0.3; do not change it to 0.85 or any other number on your own, and do not enable the wired layer in production before the calibration result is recorded.

## Traceability
- Finding: duplicated, partly unreachable source of a behavior-governing threshold.
- Evidence: `scripts/agent/memory/ingestion.py:74,173-199`; `scripts/agent/memory/enums.py:56-76`; `scripts/agent/config_dataclasses.py:238-239`; `scripts/agent/config_section_builders.py:267-268,318`; `config/agent.toml:140`; `scripts/agent/memory/__init__.py:19,47-48`; `registry/manifests/memory_api.yaml:42-50`; `tests/agent/memory/test_memory_layer.py:93-102,622-639,659,666`.
- Docs claims involved: `docs/23_agent/agent_08_03_configuration-tools-memory.md:75`; `agent_11_02_memory-gate-data-model-search.md:57`; `agent_11_03_memory-module-reference.md:62`; `agent_11_01_memory-overview-and-modes.md:113`.
- Related open issues: `memrev001`, `memrev002`, `memrev010`.
- Related done work: `memc002` (exact dedup scope, embedding contract), `amem003` (canonical episodic core).
