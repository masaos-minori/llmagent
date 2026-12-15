# Episodic Memory layer has no production construction site while the manifest and docs present it as wired

## Priority
High

## Decision
- Decided 2026-12-15 by the owner: **Option A - wire the layer**. Quote: "Episodic Memoryを本番環境で利用します".
- Scope of the decision: Episodic Memory is to be used in production. Option B (declare dormant) is rejected and its steps below are retained only as the rejected alternative.
- Downstream issues updated on 2026-12-15 to follow this decision: `memrev002` (plumb keys), `memrev003` (threshold decision needed before first production run), `memrev004` (land before wiring), `memrev005` (connect counters), `memrev006` (remove `project` before wiring), `memrev007` (land before wiring), `memrev008` (make the stage reachable), `memrev009` and `memrev010` (production-code framing).
- Still open: the production entry points covered (REPL only or also the workflow engine) - see Unresolved Questions.

## Summary
Record one decision for `scripts/agent/memory/`: either wire `MemoryServices` into `AppServices` and the shutdown persistence step, or declare the layer dormant and correct the manifest, docstrings, and documents that state it is live. Today no production code constructs any memory service, yet four documents and the API manifest describe a wired subsystem.

## Background
Evidence label for every bullet: `Explicit in code` or `Explicit in docs`, verified by repository scan on 2026-12-14.

- Package size: 19 modules, 98188 B total (`stat -c "%s %n" scripts/agent/memory/*.py`), largest `extract.py` 12118 B, `retriever.py` 12422 B.
- The only production import of the package is one constant: `scripts/agent/llm_turn_runner.py:31` `from agent.memory.snippet_filter import MEMORY_BLOCK_HEADER`, used only to attribute an already-present message to a budget category at `llm_turn_runner.py:237-247`.
- `MemoryServices` (`scripts/agent/memory/services.py:23`) has no production construction site. `rg -n "MemoryServices" scripts` returns only `memory/services.py:3,23`, `memory/__init__.py:13,33,61`. `scripts/agent/factory.py` contains no `memory` match at all.
- `AppServices` (`scripts/agent/context.py:336-393`) has no `memory` attribute, so `ctx.services_required.memory` does not exist.
- No caller outside `scripts/agent/memory/` exists for `MemoryIngestionService.on_session_stop` (`ingestion.py:84`), `save_event` (`write_ops.py:73`), `extract_memories` (`extract.py`), `MemoryStore` (`store.py`), `HybridRetriever`, or `EmbeddingClient`. Callers are only the package itself and `tests/agent/memory/`.
- The shutdown persistence step body is `scripts/agent/repl.py:106` registering `repl.py:114-123`, which calls `self._persister.capture_snapshot()` and `persist_session_diagnostics()` only; it performs no extraction or persistence of episodic events.
- The layer is exercised by 13 test modules under `tests/agent/memory/` (`test_memory_layer.py`, `test_injection.py`, `test_memory_retriever.py`, `test_memory_store.py`, `test_snippet_filter.py`, and 8 more), including `test_memory_layer.py:761` `TestMemoryServicesFacade`, which asserts the facade delegates to its sub-services.
- Maintenance machinery does run in production against tables nothing writes: `/session` retention (`scripts/agent/commands/cmd_session.py:440` -> `db_session_ops.py:91-101` -> `db_maintenance_service.py:172-194` -> `db/episodic_retention.py`) reads five `memory_episodic_retention_*` config keys (`config/agent.toml:145-150`) and deletes rows from `episodic_events`.
- Docs and manifest statements that assume wiring:
  - `scripts/agent/memory/services.py:5` "Replaces MemoryLayer as the AppServices.memory type." and `:24` "Facade over memory sub-services; injected into AppServices.memory."
  - `registry/manifests/memory_api.yaml:184` "injected into AppServices.memory", mirrored into the generated table `docs/23_agent/agent_11_04_memory-module-reference-generated.md:76`.
  - `docs/23_agent/agent_11_03_memory-module-reference.md:92` `save_event` ... "are not retired: they are the live write path, called by session-end extraction from `scripts/agent/memory/ingestion.py`."
  - `docs/23_agent/agent_12_reference-api.md:207-215` "Caller: `Orchestrator`, `AgentREPL` (at startup/shutdown)" and `:78` lists `MemoryServices` (`ctx.services_required.memory.on_user_prompt()`) as a callee of the turn path.
  - `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md:67` persistence step "and `memory.on_session_stop()` extraction and persistence".
  - `docs/23_agent/agent_01_system-overview.md:62` lists `MemoryServices` as a runtime component.
- History: `amem008_legacy-memory-removal` and `memc001`-`memc006` (issues/done) rebuilt this layer around the episodic model and hardened its contracts. `issues/done/20261207-160240_memc002_memory-contract-embedding-dedup.md` states "the memory layer has no production construction site ... fixes are verified at module and unit-test level". No open or done work item records a wiring decision.

## Problem
- The manifest and five documents describe contracts the runtime does not have: no `AppServices.memory`, no startup injection, no shutdown extraction, no live write path. A reader, and any AI agent planning from `docs/`, would implement against an interface that does not exist.
- The layer's tests are green while nothing calls the layer, so the suite certifies behavior that cannot occur in production and cannot regress if the wiring breaks.
- Retention and five retention config keys operate on `episodic_events`, a table production never writes, so the maintenance path reports healthy work over an empty table.
- (Superseded by the 2026-12-15 decision: once the layer is wired, the eager import is no longer wasted.) The eager package import (`scripts/agent/memory/__init__.py:18-39`, 24 re-exported names) pulls the whole layer, including the `httpx` embedding client and the SQLite store, into every production process for one string constant at `llm_turn_runner.py:31`.

## Reason for Change
- Truth: four documents and the API manifest make false structural claims. `docs/` and `registry/manifests/` are the project's contract surface.
- Maintainability: 98 KB of production code plus 13 test modules are maintained without any production reachability, and every future memory review inherits that ambiguity.
- Operational clarity: the retention job and the diagnostics counters (`memrev005`) are judged against a layer whose state is never populated.

## Implementation Intent
Two mutually exclusive outcomes. The owner chose Option A on 2026-12-15 (see Decision); implement Option A only.

Option A - wire the layer (CHOSEN):
- Construct `MemoryServices` in `scripts/agent/factory.py` from `ctx.cfg.memory`, inject it as an `AppServices` attribute, and pass the configured values instead of the package's module-level defaults (`memrev002`, `memrev003` are the follow-up work for that path).
- Register episodic extraction in the existing bounded persist step (`repl.py:114-123`) rather than a new step, so the shutdown deadline and outcome record already own it.
- Keep `use_memory_layer` (`config_dataclasses.py:228`) as the enable switch and give it a behavior reader, since today only the banner reads it (`startup_banner.py:68-74`).

Option B - declare the layer dormant (REJECTED 2026-12-15; kept for the record):
- Keep the code and its tests, and state in `docs/` and `registry/manifests/memory_api.yaml` that the layer has no production construction site, so the tests are contract tests for an unwired subsystem.
- Remove the false claims listed in Background, and decide whether `/session` retention stays registered while nothing writes episodic events.

Sequence: decision first, then one commit for code (Option A) or one commit for manifest and docs (Option B). Do not mix the two in one commit.

## Target Files or Areas
- `scripts/agent/factory.py`, `scripts/agent/context.py` (`AppServices`, `:336-393`), `scripts/agent/repl.py` (`:106`, `:114-123`) - Option A only.
- `scripts/agent/memory/services.py` (`:5`, `:24` docstrings), `scripts/agent/memory/__init__.py` (`:18-39` eager re-exports).
- `registry/manifests/memory_api.yaml` (`:180-184`).
- `docs/23_agent/agent_11_03_memory-module-reference.md` (`:85-92`), `agent_11_04_memory-module-reference-generated.md` (`:76`, generated), `agent_12_reference-api.md` (`:78`, `:205-215`), `agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` (`:55`, `:67`), `agent_01_system-overview.md` (`:62`).

## Required Changes
- Replace the "injected into AppServices.memory" claim in `scripts/agent/memory/services.py:24`, `registry/manifests/memory_api.yaml:184`, and the generated table with whatever the decision establishes, and regenerate the generated block with `uv run python tools/generate_reference_table.py --manifests` rather than editing `agent_11_04` by hand.
- Correct `docs/23_agent/agent_11_03_memory-module-reference.md:92`, `agent_12_reference-api.md:78,207-215`, and `agent_10_06...:67` to match the decision.
- Option A additionally: add the construction and injection point, add the persist-step call, and keep the required-services invariant loop (`context.py:368-379`) consistent with the chosen None-ability of the new attribute.
- Option B additionally: state the dormancy once in `docs/23_agent/agent_11_01_memory-overview-and-modes.md` or `agent_11_03`, so the claim is not repeated in five places.

## Constraints
- Do not delete any `scripts/agent/memory/` module as part of this issue; the deletion question belongs to `memrev009`/`memrev010` after the wiring decision.
- Do not reintroduce a JSONL memory archive or a `/memory` command: ADR-008 and SHARED-003 retire them, and `tests/tools/test_removed_memory_surface_scan.py` asserts the retired names stay absent from `scripts`, `config`, `deploy`, and `tools`.
- Respect the import-layer contract in `skills/DESIGN.md` Shared Vocabulary; a factory-side construction must not create a new cross-package edge that `.importlinter` forbids.
- `docs/` content stays in English, and generated blocks stay between their guard comments.
- Any new shutdown call site must run inside the existing `persist_snapshot` deadline (`resource_shutdown_coordinator.py:185-221`, `:405-428`), not as a new step.

## Acceptance Criteria
- `rg -n "AppServices.memory" docs registry scripts` and `rg -n "injected into AppServices" docs registry scripts` return results consistent with the decision (zero false claims either way).
- Option A: a production run (REPL session start and shutdown) constructs the facade, and a test asserts the facade is reached through `AppServices`, not constructed by the test itself.
- Option A: a test asserts `on_session_stop` runs inside the persist step and that a failure there is contained by the coordinator the same way a persist failure is.
- Option B: `docs/` and the manifest state dormancy, and no document claims startup injection, shutdown extraction, or a live write path.
- `uv run python tools/check_docstrings.py`, `uv run ruff check .`, `uv run mypy scripts`, and `PYTHONPATH=scripts uv run lint-imports` stay green.

## Testing Expectations
- Add one test that fails when the wiring is absent or broken. Today no test in `tests/agent/` references `MemoryServices` construction outside `tests/agent/memory/` fixtures (`test_memory_layer.py:764-768`, `test_injection.py:25,225`), so no such test exists to extend.
- Option A: characterization tests first for the persist step outcome (`tests/agent/test_shutdown*.py` family) before adding the memory call, so a memory failure cannot change the shutdown report shape.
- Option B: relabel rather than delete; keep `tests/agent/memory/` green and document that they exercise the contract, not the runtime path.
- Run the memory suite plus the shutdown and factory suites (`tests/agent/test_agent_factory.py`) for either option.

## Documentation Impact
- `docs/23_agent/agent_11_04_memory-module-reference-generated.md` regenerates from the manifest (guarded block).
- Manual edits: `agent_11_03:85-92`, `agent_12:78,205-215`, `agent_10_06:55,67`, `agent_01:62`.
- Per `docs/00_index.md` task-scope mapping, the agent memory docs (`23_agent/agent_11_*`) and the API reference are the affected pages.

## Out of Scope
- The inert config keys and their duplicated literals (`memrev002`), the dedup threshold source of truth (`memrev003`), the `/stats` memory counters (`memrev005`), and the unreachable `EPISODIC_MEMORY` budget stage (`memrev008`). Each depends on this decision but is a separate finding.
- Module consolidation of the sub-2KB memory modules (`memrev009`) and the unused vocabulary in `enums.py`/`types.py` (`memrev010`).
- Contract hardening already completed by `amem003`, `memc001`, `memc002`, and `memc004`.
- The retired JSONL surface, tracked under SHARED-003.

## Dependencies
- `memrev002` and `memrev003` are only actionable after this decision: with Option A chosen, the config keys become meaningful and those issues proceed as wiring work (not removal). They follow the construction site added here.
- `memrev009` and `memrev010` (module consolidation, unused vocabulary) must treat the layer as production code, not dormant, when judging what is unused.
- `memrev005` and `memrev008` describe symptoms of the same unwired state; land this decision first so they do not restate it.
- `mcprev010` (open) edits `scripts/agent/shared/enums.py` and `agent/shared/exceptions.py`, whose docstring pointer text (`shared/enums.py:4`, `shared/exceptions.py:10`) names `agent.memory.enums` and `agent.memory.exceptions`. If this issue changes those homes, coordinate the ordering.

## Unresolved Questions
- Resolved 2026-12-15: whether the missing wiring was a deferral or an oversight is moot; the owner decided to use the layer in production (Option A).
- Which turn-path point consumes `on_user_prompt` under Option A: `不明` (still open; must be settled in the plan). `llm_turn_runner.py:237-247` can already attribute a memory block, but nothing builds one; `snippet_filter.build_memory_block` (`:117`) has no production caller.
- Whether Option A covers the production REPL only or also the workflow engine: `不明` (the decision text does not say; confirm with the owner before planning).
- Under Option A, `/session` retention stays registered (it becomes meaningful once events are written); the Option B question is moot.
- Production-readiness items not covered by the decision: embedding endpoint availability from the production host, and whether `use_memory_layer` defaults to enabled in `config/agent.toml`: `不明`.

## AI Implementation Instruction
Do not start by changing code. The owner chose Option A on 2026-12-15; quote the Decision section at the top of the implementation procedure. Then, for Option A, add the construction site and the persist-step call in one commit, and the manifest and docs corrections in a second commit. For Option B, change only docstrings, the manifest, and the four docs pages, then regenerate `agent_11_04` with `uv run python tools/generate_reference_table.py --manifests`. Verify each claim you write with `rg` against `scripts/` in the same pass; do not reuse the wording currently in `agent_11_03:92` or `agent_12:207-215`.

## Traceability
- Finding: unwired production subsystem asserted as live by manifest and docs.
- Evidence: `scripts/agent/memory/services.py:23`; `scripts/agent/context.py:336-393`; `scripts/agent/factory.py` (no `memory` match); `scripts/agent/llm_turn_runner.py:31`; `scripts/agent/repl.py:106,114-123`; `scripts/agent/commands/cmd_session.py:440`; `registry/manifests/memory_api.yaml:184`; `docs/23_agent/agent_11_03_memory-module-reference.md:92`; `docs/23_agent/agent_12_reference-api.md:78,207-215`; `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md:67`.
- Related done work: `amem001`-`amem011`, `memc001`-`memc006`, `amem008_legacy-memory-removal`, `start004`, `memory001`.
- Related open issues: `memrev002`, `memrev003`, `memrev005`, `memrev008`, `memrev009`, `memrev010`, `mcprev010`.
