# Correct Overview claims on Memory injection conditions, WAL shutdown guarantees, and retired names

## Priority
Medium

## Summary
Three statements in the Overview pages are inaccurate or over-detailed against current code: the per-turn order presents Memory injection as unconditional, the WAL shutdown paragraph says no data loss occurs, and the retired name `memories_vec` is narrated in current-spec prose.

## Background
Source: `memo-issue.md` (OVR-GOV-03, OVR-GOV-05), re-verified on 2026-12-22.
- `docs/01_overview/overview_01_02-arch-pipelines.md` ("Processing Order within a Turn") lists Memory Injection as step 1 of a hardcoded order. `scripts/agent/conversation_state_manager.py` (`_inject_episodic_memory`) appends nothing when `services_required.memory` is None or returns no snippets, and a failure sets `memory_disabled` for the session; `config/agent.toml` has `use_memory_layer`. The same page already states correctly that RAG runs only through the `rag_run_pipeline` tool and that the hint only steers tool choice, so that part needs no change.
- `docs/01_overview/overview_01_03-arch-features.md` (WAL Checkpoint step, around line 70) states retry counts and backup naming rules and says "Since SQLite will read existing WAL files upon the next startup, no data loss occurs", which overstates the guarantee when the checkpoint failed.
- `overview_01_03-arch-features.md` (around line 61) and `docs/41_db/db_08_active_databases.md` (around line 56) explain `memories_vec` as "the legacy name"; `scripts/agent/memory/services.py` docstring mentions the retired `MemoryLayer`. `memory_embed_dim` and `MemoryStore.embed_dim` are live (factory, startup validation, write path), so they are not removal candidates.
- Open implementation procedures already target nearby text: `implementations/20261222-105643_12_docs_01_overview_overview_01_02-arch-pipelines.md.md` (module path citation of the MDQ/RAG classifier) and `implementations/20261222-105643_11_docs_23_agent_agent_03_01_turn-processing-flow-overview.md.md`.

## Problem
A reader can conclude that Memory always runs and that a failed shutdown checkpoint cannot lose data; current-spec prose also keeps retired-name narrative and mechanical retry constants that can drift.

## Reason for Change
The WAL sentence can lead an operator to skip checking a failed checkpoint, so it should be corrected soon; the other two are accuracy and drift fixes.

## Implementation Intent
Label the Memory injection step as conditional (memory configured and healthy; failure degrades for the session; injected text is ephemeral) and link `agent_11_01_memory-overview-and-modes.md` for detail. Replace the WAL paragraph's constants and naming rules with ordering, bounded time, failure visibility, and an operator caution that a published WAL backup does not prove full recovery; the owning operations document keeps the detail after verification against `session_persister.py`, `resource_shutdown_coordinator.py`, and `wal_checkpoint_manager.py`. Remove retired-name narrative from current-spec prose; leave code docstrings out unless the maintainer asks.

## Target Files or Areas
- `docs/01_overview/overview_01_02-arch-pipelines.md`
- `docs/01_overview/overview_01_03-arch-features.md`
- `docs/41_db/db_08_active_databases.md`
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (verify the detail has an owner)
- `scripts/agent/conversation_state_manager.py`, `scripts/agent/session_persister.py`, `scripts/agent/resource_shutdown_coordinator.py`, `scripts/agent/wal_checkpoint_manager.py` (read-only evidence)

## Required Changes
- Verify the shutdown path (snapshot, diagnostics before memory persistence, bounded shutdown, checkpoint, backup outcome) from code, then rewrite the WAL paragraph without the unconditional no-data-loss claim.
- Mark Memory injection as conditional in the per-turn order.
- Drop the retired-name sentences in the two docs, keeping the statement of the current table and mode.

## Constraints
- Preserve the FTS-only fallback description and replay/idempotency safeguards.
- Do not delete `embed_dim` or any code; no code change in this issue.
- Keep Overview concise; do not add function lists or retry constants.
- Docs are written in English.

## Acceptance Criteria
- [ ] The per-turn order distinguishes unconditional and conditional steps.
- [ ] The WAL paragraph states bounded shutdown and failure visibility without claiming no data loss.
- [ ] No current-spec prose narrates `memories_vec` or `MemoryLayer` as a legacy name (historical record in ADRs stays).
- [ ] `tools/check_docs_consistency.py` (removed-name check) and the docs quality, structure, and content-policy checks report no new finding.

## Testing Expectations
Not required for the document change. Run the targeted shutdown and memory tests as evidence of the cited behavior (`uv run pytest tests/agent/test_session_persister.py tests/agent/memory -q`) and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Yes. Conditions of Memory injection, shutdown failure behavior, and the operator caution about WAL.

## Out of Scope
- Removing code compatibility names or `embed_dim`.
- Episodic Memory query semantics (checked: the session exclusion keeps NULL-session rows by design in `scripts/agent/memory/retriever.py`).
- Process topology and config isolation text (see `issues/20261222-113438_overview003_process-topology-audit-writer.md`).

## Dependencies
- Coordinate with `implementations/20261222-105643_12_docs_01_overview_overview_01_02-arch-pipelines.md.md` (open; same page, different passage).
- Related: `issues/20261222-113438_overview003_process-topology-audit-writer.md` (sequential edits to the Overview pages).

## Unresolved Questions
- Does the owning operations document already carry the checkpoint retry and backup naming detail? Unknown; if not, decide whether to keep a short pointer instead of deleting it.
- Is retired-name text in `db_08` required by a content-policy or removed-name check as the historical exemption? Unknown until the checkers are run.

## AI Implementation Instruction
Read the cited code before editing. Change only the three identified passages and their direct links. Stop and report if the code contradicts this issue's evidence.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-113439
- **Related target files**: `docs/01_overview/overview_01_02-arch-pipelines.md`, `docs/01_overview/overview_01_03-arch-features.md`, `docs/41_db/db_08_active_databases.md`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
