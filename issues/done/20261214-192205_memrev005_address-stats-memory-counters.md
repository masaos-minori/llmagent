# The /stats memory counters are read by the command while nothing writes them, and the diagnostics page describes statistics the facade no longer carries

## Priority
Medium

## Summary
`RuntimeStats` declares three memory counters, the `/stats` command reads all three, and `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` presents them plus two more as the live memory diagnostics surface. No production code ever writes any of them: the memory layer's own counters exist but have no path to `ctx.stats`, and `MemoryServices` states in its own docstring that "the retired statistics are gone". Either connect the layer's counters to `RuntimeStats` (or to `/stats` directly) or delete the fields and the diagnostics section.

## Background
Evidence label for every bullet: `Explicit in code` or `Explicit in docs`, verified by repository scan on 2026-12-14.

Declaration and read side:
- `scripts/agent/context.py:286-288` `RuntimeStats`: `stat_memory_consistency_failures: int = 0`, `stat_memory_circuit_open: bool = False`, `stat_memory_fts_fallback_count: int = 0`.
- `scripts/agent/commands/cmd_config_stats.py:70-74` reads all three through the `_safe()` accessor (`memory_consistency_failures`, `memory_circuit_open`, `memory_fts_fallback_count`), so `/stats` always prints the default values.
- `/stats` is registered: `scripts/agent/commands/command_defs_list.py:47`.
- Write side is absent: `rg -n "stat_memory_consistency_failures|stat_memory_circuit_open|stat_memory_fts_fallback_count" scripts tests` returns only the three declarations, the three reads in `cmd_config_stats.py`, and two test fixtures that set the field to `0` (`tests/agent/commands/test_agent_cmd_config.py:51`, `tests/agent/commands/test_cmd_config_char.py:59`).

The counters that do exist inside the layer, with no route out:
- `scripts/agent/memory/retriever.py:277` `HybridRetriever.fts_fallback_count`, incremented at `:299`, `:305`, `:321`, `:327` for each search that fell back to FTS-only.
- `scripts/agent/memory/ingestion.py:80` `MemoryIngestionService.stat_embed_skip`, incremented at `:230` and surfaced only inside the package at `:112`.
- `scripts/agent/memory/embedding_client.py:172-179` `EmbeddingClient.get_status()` returns `EmbeddingClientStatus(circuit_open=..., fail_count=..., resets_in_sec=..., local_only=...)`, which is what a `stat_memory_circuit_open` writer would read.
- `scripts/agent/memory/services.py:48-60` `MemoryServices.get_activation_mode()` maps those states to `disabled` / `fts-only` / `degraded` / `hybrid` - the four labels the docs list - and has no production caller (`memrev001`).
- `scripts/agent/memory/services.py:5-6` states: "The retired maintenance forwardings and the retired statistics are gone, so the facade carries lifecycle and retrieval delegation only." The facade exposes exactly three methods (`:48`, `:62`, `:71`) and no counter accessor.

Docs statements:
- `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md:55` "The `/memory status` command is retired by ADR-008; the diagnostics owner is `/stats`, which is not yet implemented (SHARED-003)." The second clause is contradicted by `command_defs_list.py:47` and `cmd_config_stats.py`.
- `agent_10_06:55` "The labels and counters below are the retrieval modes and counters of the Episodic Memory layer in the current code."
- `agent_10_06:56-59` lists four `Mode` labels, `Local-only`, `FTS fallback count`, and `Embed skip count` as the `/stats` surface.
- `agent_11_03_memory-module-reference.md:85` (per the memory-module reference) describes `/stats` as reporting the embedding circuit and FTS fallback state.

What `/stats` actually prints about memory: the three always-default fields above. What it does not print: the `Mode` label and `Embed skip count` the docs promise. The only place the memory mode appears in the runtime UI is the startup banner, which prints a two-value string, not the four-label mode: `scripts/agent/startup_banner.py:68-69` `memory_mode = "enabled" if mem_cfg.use_memory_layer else "disabled"`.
- There is also no production source for `stat_memory_consistency_failures`: `scripts/db/session_consistency.py` reports its findings through its own return values and log records, and `rg -n "consistency_fail" scripts` finds no counter to forward.

## Problem
- `/stats` prints three memory fields whose value cannot be anything but the default, so the diagnostics surface silently reports "healthy, zero events" for a subsystem with no data path.
- The docs name a diagnostics owner (`/stats`), declare it unimplemented, and then document a four-label mode and four counters that the implemented command does not produce - a page that is simultaneously stale and aspirational.
- The real counters (`retriever.fts_fallback_count`, `ingestion.stat_embed_skip`, `EmbeddingClientStatus`) are package-internal, so a memory outage (circuit open, FTS fallback) produces no operator-visible signal in the REPL.

## Reason for Change
- Operational truth: counters that are always zero are worse than no counters, because they read as evidence of health.
- Truth: one docs page contradicts itself (`:55` not implemented vs `:56-59` documented surface) and contradicts the code.
- Consistency with `memrev001`: whether these counters get a writer is the same wiring question, and the answer must not be decided twice.
- Production use (2026-12-15): once the layer runs, a circuit-open or FTS-fallback outage must be visible to operators; always-zero counters would hide real outages.

## Implementation Intent
`memrev001` was decided on 2026-12-15 as Option A (wire the layer for production), so Option A below is chosen and Option B is rejected for the memory counters. A field with no possible source (`stat_memory_consistency_failures`) remains a source-or-delete decision.

Option A - connect the layer to `RuntimeStats` (CHOSEN 2026-12-15; `memrev001` Option A is decided):
- Add a counter accessor to the facade (`MemoryServices`), since `retriever`, `ingestion`, and `embedding_client` are already its attributes (`services.py:36-44`), and forward `retriever.fts_fallback_count`, `ingestion.stat_embed_skip`, and `embedding_client.get_status().circuit_open` into `ctx.stats` at one defined point in the turn or shutdown path.
- Add the missing `Mode` and `Embed skip count` lines to the `/stats` view, using `get_activation_mode()` so the docs' four labels become the implemented set, or narrow the docs to the labels the command prints.
- Give `stat_memory_consistency_failures` a real source or delete it: today nothing counts consistency failures anywhere in `scripts/` (`db/session_consistency.py` returns its findings without a counter).

Option B - delete (REJECTED 2026-12-15; kept for the record, except for a field with no source):
- Remove the three `RuntimeStats` fields, the three `_safe()` reads in `cmd_config_stats.py:70-74`, the corresponding fields in the `/stats` view model, and their test fixture lines.
- Rewrite `agent_10_06:53-59` so the memory diagnostics section states what exists: `memory_mode = enabled|disabled` in the startup banner (`startup_banner.py:68-74`) and the internal counters under `scripts/agent/memory/`, and correct the "not yet implemented" claim at `:55` since `/stats` exists.

Reviewer's earlier lean (Option B while unwired) is superseded: the layer is to run in production, so the counters measure a live subsystem and must be connected.

## Target Files or Areas
- `scripts/agent/context.py` (`:286-288`)
- `scripts/agent/commands/cmd_config_stats.py` (`:70-74`) and the `/stats` view model it builds
- `scripts/agent/memory/services.py` (Option A accessor), `scripts/agent/memory/retriever.py` (`:277-327`), `scripts/agent/memory/ingestion.py` (`:80-112`, `:230`), `scripts/agent/memory/embedding_client.py` (`:172-179`)
- `scripts/agent/startup_banner.py` (`:68-74`) - the only live memory mode surface today
- `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` (`:53-59`), `docs/23_agent/agent_11_03_memory-module-reference.md` (`:85`)

## Required Changes
- Land one option completely: no field that is declared, read, and never written may remain.
- Under Option A: state where and when the forward happens (per turn, per search, or at the persist step), because "FTS fallback count ... reset on restart" (`agent_10_06:58`) is a process-lifetime claim that the forward point must match.
- Under Option B: delete the fields, the reads, the view-model fields, the fixture lines, and the docs bullets in the same commit, and fix the stale "not yet implemented" clause.
- Keep `/stats`'s non-memory fields (turns, tool calls, LLM reconnects, tokens) untouched.

## Constraints
- Do not reintroduce a `/memory` command or the retired memory statistics surface: ADR-008 and SHARED-003 retire `/memory status`, and `tests/tools/test_removed_memory_surface_scan.py` asserts the retired names stay absent from `scripts`, `config`, `deploy`, and `tools`. Check the retired-name list before naming any new counter.
- Do not make `/stats` depend on `scripts/agent/memory/` types directly if the import-layer contract (`skills/DESIGN.md` Shared Vocabulary) forbids that edge; forward plain values into `RuntimeStats` instead of exposing service objects.
- `cmd_config_stats.py` already tolerates missing attributes through `_safe()`; if fields are deleted, delete the guarded reads too rather than leaving `_safe(ctx.stats, "stat_memory_...", 0)` lookups for names that no longer exist.
- `docs/` stays English; the SHARED-003 citation must stay accurate.

## Acceptance Criteria
- Under Option A: a test drives the memory path so that `fts_fallback_count` and `stat_embed_skip` increment, and asserts `/stats` output reflects the new values; a test asserts `memory_circuit_open` becomes true when the embedding client's circuit opens.
- Under Option B: `rg -n "stat_memory_" scripts tests docs` returns no match, and `agent_10_06` contains no counter the code does not produce.
- Either way: `agent_10_06:55` no longer claims `/stats` is unimplemented, and every documented memory diagnostic line names the code that produces it.
- `uv run pytest tests/agent/commands -q`, `uv run pytest tests/agent/memory -q`, `uv run ruff check .`, `uv run mypy scripts` stay green.

## Testing Expectations
- Add a `/stats` characterization test first that captures the current three-field output, so the change is a visible diff rather than a silent removal (`tests/agent/commands/test_agent_cmd_config.py:51` and `test_cmd_config_char.py:59` are the fixtures to build on).
- Under Option A, add a test that the forward does not run when the layer is disabled (`use_memory_layer = false`), so the counters stay zero for a disabled layer by behavior rather than by absence.
- Under Option B, assert the retired-name scan still passes and that no `/stats` field silently disappeared from the view model without the docs bullet being removed with it.

## Documentation Impact
- `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md`: the Memory Diagnostics section (`:53-59`).
- `docs/23_agent/agent_11_03_memory-module-reference.md`: the `/stats` claim at `:85`.
- `docs/23_agent/agent_08_03_configuration-tools-memory.md:56-63` mode table becomes implementable only under Option A; under Option B it must reference the startup banner instead of a mode the diagnostics path computes.
- Applies under the `docs/00_index.md` task-scope mapping for operations/observability and memory module-reference pages.

## Out of Scope
- The wiring decision itself (`memrev001`); this issue inherits it.
- The four mode labels' semantics and the gate behavior, defined in `docs/23_agent/agent_11_01_memory-overview-and-modes.md:79-88` and `agent_11_02`.
- The `memory_episodic_retention_*` maintenance job, which is live and reported through its own maintenance-job path (`commands/cmd_session.py:440`).
- RAG-side diagnostics in the same docs page (`:44-50`), which are separate findings.

## Dependencies
- Must follow `memrev001` (decided 2026-12-15, Option A): the forward point this issue adds depends on the construction site that issue adds.
- `cmd_config_stats.py` and the `/stats` view model are also touched by the configuration and startup-path issues (`memrev002`, `startuprev*`); keep this issue's edits in their own commit.
- `agent_10_06:67` claims the persist step runs `memory.on_session_stop()`: that claim is corrected by `memrev001`, not here, so the two edits to this page must be sequenced rather than duplicated.

## Unresolved Questions
- Whether the three `RuntimeStats` fields are a reserved surface awaiting the wiring or debris of the retired memory statistics: `不明`. `services.py:5-6` says the statistics were retired from the facade, but nothing records why the `RuntimeStats` fields and `/stats` reads survived.
- Where `stat_memory_consistency_failures` was expected to be written from: `不明`. No counter for consistency failures exists in `scripts/`.
- Whether the four `Mode` labels are meant to be a `/stats` output at all, or only a description of the layer's internal states: `不明`.
- Whether the startup banner's two-value `memory_mode` should become the four-label mode: `不明`.

## AI Implementation Instruction
`memrev001` is decided (Option A, 2026-12-15), but do not add a counter writer before its construction site exists. First run `rg -n "stat_memory_|fts_fallback_count|stat_embed_skip|get_activation_mode" scripts tests docs registry` and record every hit. Under Option B, delete in one pass: `context.py` fields, `cmd_config_stats.py` reads, view-model fields, test fixtures, and the docs bullets, then confirm `rg` is empty. Under Option A, add the facade accessor and one forward point, and write the test that makes the counter non-zero before touching `/stats`'s view model. In either option, fix `agent_10_06:55`'s "not yet implemented" claim in the same commit, because it is false today regardless of this decision.

## Traceability
- Finding: diagnostics counters with no write path plus a self-contradictory diagnostics page.
- Evidence: `scripts/agent/context.py:286-288`; `scripts/agent/commands/cmd_config_stats.py:70-74`; `scripts/agent/commands/command_defs_list.py:47`; `scripts/agent/memory/retriever.py:277,299-327`; `scripts/agent/memory/ingestion.py:80,112,230`; `scripts/agent/memory/embedding_client.py:172-179`; `scripts/agent/memory/services.py:5-6,48-60`; `scripts/agent/startup_banner.py:68-74`; `tests/agent/commands/test_agent_cmd_config.py:51`; `tests/agent/commands/test_cmd_config_char.py:59`.
- Docs claims involved: `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md:55-59`; `agent_11_03_memory-module-reference.md:85`; `agent_08_03_configuration-tools-memory.md:56-63`.
- Related done work: `amem008` legacy memory removal (retired statistics), `memc001` (vector-optional diagnostics state), SHARED-003, ADR-008.
- Related open issues: `memrev001`, `memrev002`.
