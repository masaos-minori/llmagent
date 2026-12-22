## Goal
- Correct three Overview claims against current code: label Memory injection as conditional in the per-turn order, replace the shutdown WAL paragraph's constants and "no data loss" claim with ordering, bounded time, failure visibility, and an operator caution, and drop retired-name narrative from current-spec prose.

## Priority
Medium

## Scope
- **In-Scope**: the "Processing Order within a Turn" Memory Injection step in `docs/01_overview/overview_01_02-arch-pipelines.md`; the "WAL Checkpoint" step and the `memories_vec` sentence in `docs/01_overview/overview_01_03-arch-features.md`; the `memories_vec` sentence in the "Vector schema" bullet of `docs/41_db/db_08_active_databases.md`.
- **Out-of-Scope**: removing code compatibility names or `embed_dim`; the `MemoryLayer` mention in the `scripts/agent/memory/services.py` docstring (code, left unless the maintainer asks); Episodic Memory query semantics; process topology and config isolation text (the overview003 Plan); the MDQ/RAG classifier path citation at `overview_01_02-arch-pipelines.md:61` (an open implementation procedure, a different line); the same retired-name sentences in `db_03_architecture_and_schema-migration-and-scaling.md:66` and `db_05_api_and_operations-protocol-and-backend.md:26` `:32` (not named by the Issue, recorded in `UNK-02`).
- **Dependencies**: the open implementation procedure for `overview_01_02-arch-pipelines.md` edits line `:61` only, so the two edits are independent and applied one at a time; the overview003 Plan edits neighbouring Overview pages, so Overview edits are applied one Plan at a time.

## Background
Verified at current source (Step 2):
- Memory injection: `docs/01_overview/overview_01_02-arch-pipelines.md:69` lists "Memory Injection" as unconditional step 1 of a "hardcoded" order (`:67`). `scripts/agent/conversation_state_manager.py` `_inject_episodic_memory` (`:164`) appends nothing when `ctx.services_required.memory` is `None` or returns no snippets, never blocks the turn, and on an exception sets `ctx.conv.memory_disabled = True`; the next success clears `memory_disabled` and logs a recovery warning. Adversarial correction to the Issue: the degraded state is not permanent for the session; it self-clears on the next successful injection. The injected block is marked `_memory_injected` (ephemeral). The page already states RAG runs only through the `rag_run_pipeline` tool, which needs no change (checked in Step 2).
- WAL paragraph: `docs/01_overview/overview_01_03-arch-features.md` "WAL Checkpoint" step states the retry count 3, the PASSIVE and TRUNCATE sequence, the backup naming rule, and "Since SQLite will read existing WAL files upon the next startup, no data loss occurs". Code: `scripts/agent/wal_checkpoint_manager.py` `_MAX_TRUNCATE_ATTEMPTS = 3` (`:52`), `_checkpoint_step` returns `(False, errors)` when PASSIVE copies no frames over a non-empty WAL, TRUNCATE exhausts retries, or the deadline stops the step; `_backup_step` (`:302`) copies only the `-wal` file to a `.partial` path and publishes it after a size check (`:399-405`), with no content hash and no copy of the main database file. The shutdown order is: snapshot, diagnostics then memory persistence (`scripts/agent/repl.py:133-134`), bounded by one deadline, checkpoint, backup, report (`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:80-94`) (checked in Step 2).
- Owner of the detail: the operations document lists the shutdown steps, the shared deadline, the PASSIVE to TRUNCATE fallback "retried only while the remaining deadline allows", and atomic backup publication; it does not state the attempt count or the backup naming rule. Adversarial answer to the Issue's unknown: the constants have no documentation owner, and the code is their source (checked in Step 2).
- Retired names: `overview_01_03-arch-features.md:61` and `docs/41_db/db_08_active_databases.md:56` state "`memories_vec` is the legacy name of the session vector table and `db/schema_sql.py` declares no such table". The same sentence is also in `db_03_architecture_and_schema-migration-and-scaling.md:66`, and `db_05_api_and_operations-protocol-and-backend.md:26` and `:32` name the legacy tables; the Issue lists only the first two. `memory_embed_dim` and `MemoryStore.embed_dim` are live and not touched (checked in Step 2).
- Overlap with open procedures: `implementations/20261222-105643_12_docs_01_overview_overview_01_02-arch-pipelines.md.md` replaces the module name on line `:61` only; `implementations/20261222-105643_11_docs_23_agent_agent_03_01_turn-processing-flow-overview.md.md` targets another file (checked in Step 2).
- No target file has a docs size ceiling entry in `tools/_docs_size_exceptions.py` (checked in Step 3).

## Problem
A reader can conclude that Memory always runs and that a failed shutdown checkpoint cannot lose data; current-spec prose also keeps a retired-name narrative and mechanical retry constants that can drift from the code.

## Reason for Change
The WAL sentence can lead an operator to skip checking a failed checkpoint, so it should be corrected soon; the other two are accuracy and drift fixes.

## Implementation Intent
Mark the Memory injection step as conditional (memory configured and returning snippets; failure degrades the turn's memory for the period and self-clears; injected text is ephemeral) with the link to `agent_11_01_memory-overview-and-modes.md`. Rewrite the WAL step to: ordering (diagnostics, then memory persistence, then checkpoint, then backup), one shared deadline, failure and timeout recorded per step and reported, and the caution that the published WAL backup is a size-checked copy of the WAL file alone and does not prove full recovery; point to the operations document for step detail and keep no constants. Delete the retired-name sentences in `overview_01_03` and `db_08`, keeping the statement of the current table and mode.

## Requirements
- `REQ-001`: The per-turn order marks Memory injection as conditional, distinguishes it from the unconditional steps, and links `agent_11_01_memory-overview-and-modes.md`.
- `REQ-002`: The WAL step states ordering, bounded shutdown, and failure visibility, carries no retry count and no backup naming rule, and does not claim that no data loss occurs.
- `REQ-003`: The WAL step carries an operator caution that a failed checkpoint needs attention and that a published WAL backup is a size-checked copy of the WAL file and not proof of full recovery.
- `REQ-004`: No current-spec prose in `overview_01_03` or `db_08` narrates `memories_vec` as a legacy name; the current session vector table and its mode stay stated; ADR historical records are untouched.
- `REQ-005`: The FTS-only fallback description and the replay and idempotency statements are preserved, and no code, `embed_dim`, function list, or retry constant is added.
- `REQ-006`: `tools/check_docs_consistency.py` (removed-name check) and the docs quality, structure, and content-policy checks report no new finding, and the shutdown and memory tests pass as evidence.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/01_overview/overview_01_02-arch-pipelines.md` | Modify: mark the "Memory Injection" step of "Processing Order within a Turn" as conditional | The step reads as unconditional, but `_inject_episodic_memory` appends nothing without a wired layer or snippets | REQ-001; REQ-005; AC-1; AC-5 | `docs/01_overview/overview_01_02-arch-pipelines.md:67-69`; `scripts/agent/conversation_state_manager.py` `_inject_episodic_memory` `:164` (checked in Step 2) | `tests/agent/memory` | Verified |
| `docs/01_overview/overview_01_03-arch-features.md` | Modify: rewrite the "WAL Checkpoint" step and delete the `memories_vec` sentence in "Scope of sqlite-vec Extension Application" | The step claims no data loss and repeats constants, and the sentence narrates a retired name | REQ-002; REQ-003; REQ-004; REQ-005; AC-2; AC-3; AC-4; AC-5 | `docs/01_overview/overview_01_03-arch-features.md:61` `:70`; `scripts/agent/wal_checkpoint_manager.py` `_checkpoint_step` `:195`, `_backup_step` `:302`; `scripts/agent/repl.py:133-134` (checked in Step 2) | `tests/agent/test_session_persister.py` | Verified |
| `docs/41_db/db_08_active_databases.md` | Modify: delete the `memories_vec` legacy-name sentence from the `session.sqlite` "Vector schema" bullet | The sentence narrates a retired name in current-spec prose | REQ-004; AC-4; AC-5 | `docs/41_db/db_08_active_databases.md:56` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/conversation_state_manager.py` | Behavior source of the conditional injection and the self-clearing degraded state; not modified | REQ-001 |
| `scripts/agent/session_persister.py` | Diagnostics and memory persistence behavior and the capacity refusal; not modified | REQ-002 |
| `scripts/agent/repl.py` | The persist order (`:133-134`); not modified | REQ-002 |
| `scripts/agent/resource_shutdown_coordinator.py` | The bounded shutdown sequence and outcome reporting; not modified | REQ-002 |
| `scripts/agent/wal_checkpoint_manager.py` | Checkpoint and backup behavior; not modified | REQ-002; REQ-003 |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Owner of the shutdown step detail the Overview points to; not modified | REQ-002 |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Link target for the injection conditions; not modified | REQ-001 |
| `tests/agent/test_session_persister.py` | Evidence run for the cited shutdown behavior; not modified | REQ-006 |
| `tools/check_docs_consistency.py` | The removed-name check and its historical-line exemption; not modified | REQ-004; REQ-006 |

## Acceptance Criteria
- AC-1 (REQ-001): The per-turn order labels Memory injection conditional and links `agent_11_01_memory-overview-and-modes.md`.
- AC-2 (REQ-002): The WAL step contains no "no data loss" claim, no attempt count, and no backup file naming rule, and names the order and the shared deadline.
- AC-3 (REQ-003): The WAL step carries the operator caution on a failed checkpoint and on the WAL backup.
- AC-4 (REQ-004): `rg -n "memories_vec" docs/01_overview docs/41_db/db_08_active_databases.md` returns no current-spec narrative.
- AC-5 (REQ-005): `git diff` shows the FTS-only fallback and replay statements unchanged and adds no function list or constant.
- AC-6 (REQ-006): `uv run python tools/check_docs_consistency.py` and `uv run python tools/run_validation_gates.py` report no new finding.

## Tests
- No new pytest: documentation-only (the Issue's Testing Expectations).
- REQ-006 evidence: `uv run pytest tests/agent/test_session_persister.py tests/agent/memory -q`.
- REQ-004, REQ-006: `uv run python tools/check_docs_consistency.py` and `uv run python tools/run_validation_gates.py`.
- Diff-cover baseline: `N/A: no scripts/ Python target`.

## Documentation Impact
The documentation change itself: conditions of Memory injection, shutdown failure behavior, and the operator caution about WAL, in the Overview pages and db_08 named by `docs/00_index.md`. The operations document is the owner of the shutdown detail and is not changed.

## Assumptions
- Step detail beyond order, deadline, and failure visibility has its owner in the operations document and the code; the Overview keeps no constants (`skills/DESIGN.md` "Avoid implementation-reference duplication").
- The `_memory_injected` marker is the code-level meaning of "injected text is ephemeral"; the Overview states the behavior, not the marker.
- Overlap judgment (Step 8b): the overview001 Plan also targets `db_08_active_databases.md` (the persistence-role sentence at `:33`, a different passage, so the designs do not contradict) and is a sequencing-only overlap, applied one at a time; the open implementation procedure for `overview_01_02-arch-pipelines.md` edits line `:61` only, so it is compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the checkpoint attempt count and backup naming rule need a documented owner | The operations document does not state them; the code is their source | Recommended: no owner document, the Overview drops them and points to the operations document and the code; the maintainer may ask for a short statement in the operations document in a separate Issue | False |
| UNK-02 | Whether the retired-name sentences in `db_03_architecture_and_schema-migration-and-scaling.md:66` and `db_05_api_and_operations-protocol-and-backend.md:26` `:32` should also go | The Issue names only `overview_01_03` and `db_08`; whether the removed-name check requires the historical exemption for these lines is not run | Run `tools/check_docs_consistency.py` at implementation; file a separate Issue for the other two pages if wanted | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/01_overview/overview_01_02-arch-pipelines.md` | Modify | Low: one list item; another open procedure edits line `:61` | 0 | N/A | not applicable (rsynced) |
| `docs/01_overview/overview_01_03-arch-features.md` | Modify | Low: two passages of one page | 2 | N/A | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Low: one sentence; the overview001 Plan edits another sentence of this file | 19 | N/A | not applicable (rsynced) |

## Design
- Path A: three docs rows, no code, interface, or schema change; no consumer scan (no symbol removed); the code files are reference rows.
- Predictable fallout (Step 3): module and skill size gates not applicable; pinned counts: `rg` over `tests/` for the three file names finds no assertion on the changed passages beyond the removed-name rule, which only exempts historical lines and does not require the sentence; tool inventory and generated blocks not affected.
- The overview001 Plan also edits `db_08_active_databases.md` (the persistence-role sentence at `:33`, a different passage); the two edits are applied one at a time with no shared line.
- Wording: state the conditional step as "when a Memory service is wired and returns snippets", and the WAL caution as a statement of what the backup is (a size-checked copy of the `-wal` file), not as a recovery procedure.

## Implementation steps
1. **Phase 1: Per-turn order**
   - [ ] Mark the "Memory Injection" step conditional with the degraded-state behavior and the `agent_11_01` link (REQ-001; REQ-005; `docs/01_overview/overview_01_02-arch-pipelines.md`).
2. **Phase 2: WAL step and retired name in features page**
   - [ ] Rewrite the "WAL Checkpoint" step: order, shared deadline, failure visibility, operator caution, pointer to the operations document (REQ-002; REQ-003; REQ-005; `docs/01_overview/overview_01_03-arch-features.md`).
   - [ ] Delete the `memories_vec` sentence (REQ-004; same file).
3. **Phase 3: db_08**
   - [ ] Delete the `memories_vec` legacy-name sentence from the "Vector schema" bullet (REQ-004; `docs/41_db/db_08_active_databases.md`).
4. **Phase 4: Verification**
   - [ ] Run `uv run pytest tests/agent/test_session_persister.py tests/agent/memory -q`, `uv run python tools/check_docs_consistency.py`, and `uv run python tools/run_validation_gates.py`; no deploy step (no `scripts/` or `config/` change) (REQ-006; `docs/01_overview/overview_01_02-arch-pipelines.md`; `docs/01_overview/overview_01_03-arch-features.md`; `docs/41_db/db_08_active_databases.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/01_overview/overview_01_02-arch-pipelines.md` | Docs review against `_inject_episodic_memory` | sentence check | Memory step conditional, other steps unchanged |
| `docs/01_overview/overview_01_03-arch-features.md` | Docs review against the shutdown code | `rg -n "no data loss|memories_vec" docs/01_overview/overview_01_03-arch-features.md` | No match; caution present |
| `docs/41_db/db_08_active_databases.md` | Removed-name check | `uv run python tools/check_docs_consistency.py` | No new finding |
| Cited behavior | Unit evidence | `uv run pytest tests/agent/test_session_persister.py tests/agent/memory -q` | Pass |
| Changed files | Static checks | `uv run python tools/run_validation_gates.py` | No new finding |

## Risks
- **Risk**: the rewritten WAL step omits a detail an operator relied on (retry count, backup file name) → **Mitigation**: the step points to the operations document and the code; the dropped constants are recorded in `UNK-01`.
- **Risk**: the new caution is read as a recovery procedure → **Mitigation**: it states only what the backup is and that a failed checkpoint needs attention.
- **Risk**: this Plan and the overview001 and overview003 Plans edit the same pages in one window → **Mitigation**: apply one Plan at a time and re-read each file before its edit; the open procedure for `overview_01_02` touches only `:61`.
- **Risk**: deleting the `memories_vec` sentence leaves the same narrative in `db_03` and `db_05` → **Mitigation**: recorded in `UNK-02` for a separate Issue.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Per-turn order: Memory injection conditional | Completed | — | 20261222-155040 |  |
| 2 | Features page: WAL step and retired name | Completed | — | 20261222-155040 |  |
| 3 | db_08: retired-name sentence | Completed | — | 20261222-155040 |  |
| 4 | Evidence tests, consistency check, validation gates | Completed | — | 20261222-155040 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-144600_01_docs_01_overview_overview_01_02-arch-pipelines.md.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261222-144600_02_docs_01_overview_overview_01_03-arch-features.md.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261222-144600_03_docs_41_db_db_08_active_databases.md.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-113439_overview004_overview-memory-wal-accuracy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-130024
- **Evidence revision**: 4a4f3f3773d83731205abb726dd9044d7bb67100
- **Related target files**: `docs/01_overview/overview_01_02-arch-pipelines.md`, `docs/01_overview/overview_01_03-arch-features.md`, `docs/41_db/db_08_active_databases.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; `docs/01_overview/overview_01_02-arch-pipelines.md:69`, `scripts/agent/conversation_state_manager.py:164` | `docs/01_overview/overview_01_02-arch-pipelines.md` | Phase 1 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes; `docs/01_overview/overview_01_03-arch-features.md:70`, `scripts/agent/wal_checkpoint_manager.py:195` `:302`, `scripts/agent/repl.py:133-134` | `docs/01_overview/overview_01_03-arch-features.md` | Phase 2 | AC-2 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-003 | Implementation Intent; backup scope at `scripts/agent/wal_checkpoint_manager.py:399-405` | `docs/01_overview/overview_01_03-arch-features.md` | Phase 2 | AC-3 | Validation plan row 2 | Derived from confirmed evidence |
| REQ-004 | Required Changes; `docs/01_overview/overview_01_03-arch-features.md:61`, `docs/41_db/db_08_active_databases.md:56` | `docs/01_overview/overview_01_03-arch-features.md`, `docs/41_db/db_08_active_databases.md` | Phase 2, Phase 3 | AC-4 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-005 | Constraints | `docs/01_overview/overview_01_02-arch-pipelines.md`, `docs/01_overview/overview_01_03-arch-features.md` | Phase 1, Phase 2 | AC-5 | Validation plan rows 1-2 | Explicit in issue |
| REQ-006 | Acceptance Criteria and Testing Expectations | `docs/01_overview/overview_01_02-arch-pipelines.md`, `docs/01_overview/overview_01_03-arch-features.md`, `docs/41_db/db_08_active_databases.md` | Phase 4 | AC-6 | Validation plan rows 4-5 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-144600 -->
