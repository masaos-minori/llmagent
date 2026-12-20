## Goal
- Make `/stats` report the wired memory layer's mode and counters by reading them live from the facade through one accessor, delete the three `RuntimeStats` memory fields that nothing ever writes and the consistency counter that has no source, and correct the diagnostics page.

## Priority
Medium

## Scope
- **In-Scope**: add `MemoryCounters` and `MemoryServices.get_counters()`; change `StatsViewModel` and `/stats` to read them from `ctx.services_required.memory` and print the mode, the circuit state, the FTS fallback count, and the embed-skip count; delete `stat_memory_consistency_failures`, `stat_memory_circuit_open`, `stat_memory_fts_fallback_count`; regenerate the manifest and reference table; update the three documents.
- **Out-of-Scope**: the startup banner's two-value `memory_mode` (left as is, UNK-01), a consistency-failure counter source, the injection step, the wiring itself, `/context`, and the long four-label vocabulary the documents describe (narrowed to the labels the code returns).
- **Dependencies**: Ordering: the accessor reads `AppServices.memory`, which the wiring Plan adds, so this Plan lands after it. It shares the manifest and generated table with the other memory Plans (regenerate once per commit) and edits `agent_10_06` and `agent_11_01`, which other Plans touch in different passages. No other blocking dependency.
  - **Depends on**: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md | phase 1 | the counters are read through the optional `AppServices.memory` attribute that Plan adds

## Background
`/stats` reads three memory values through `_safe(ctx.stats, ...)` (`scripts/agent/commands/cmd_config_stats.py:69-75`) and prints them (`:109-116`). `RuntimeStats` declares the three fields (`scripts/agent/context.py:286-288`) but nothing writes them. The layer's real counters live on its components: `HybridRetriever.fts_fallback_count`, `MemoryIngestionService.stat_embed_skip`, and `EmbeddingClient.get_status().circuit_open`.

## Problem
The command prints always-zero memory counters, and `agent_10_06:53-59` describes a mode label, a local-only line, an FTS fallback count, and an embed skip count as the live diagnostics surface. Verification against the tree and the cutover history changed the design. (1) The three `RuntimeStats` fields were never written even before the cutover: the legacy `/stats` read the counters live from `ctx.services_required.memory.retriever` and its embed client (`_get_mem_circuit_open`, `_get_mem_fts_fallback` removed by commit `34e285b12`), and the cutover replaced those reads with the dead `_safe(ctx.stats, ...)` reads. Forwarding values into `ctx.stats` at a defined point, as the Issue proposes, would create a stale snapshot; restoring a live read through one facade accessor is simpler and correct, and the three fields are then deleted. (2) `stat_memory_consistency_failures` has no possible source (`db/session_consistency.py` returns findings without a counter), so it is deleted. (3) `get_activation_mode()` exists on the facade but returns the short labels `disabled`, `fts-only`, `degraded`, `hybrid`, while `agent_10_06:57` lists four long labels; the documents are narrowed to what the code returns. (4) The claim at `agent_10_06:55` that `/stats` is "not yet implemented" is false: the command exists and has tests (`tests/agent/commands/test_agent_cmd_config.py:100-180`). (5) The test fixtures `tests/agent/commands/test_agent_cmd_config.py:51` and `test_cmd_config_char.py:59` assign the consistency field and break when it is deleted.

## Reason for Change
The layer is to run in production (owner decision of 2026-12-15); an embedding outage or FTS fallback must be visible to operators rather than displayed as zero.

## Implementation Intent
One new accessor `get_counters()` returning a frozen `MemoryCounters` (mode, circuit open, FTS fallback count, embed skip count); `/stats` builds its memory fields from it when the layer exists and omits the lines when it does not; the three dead fields and the consistency view field are deleted in one commit.

## Requirements
- `REQ-001`: Add frozen dataclass `MemoryCounters` (`mode`, `circuit_open`, `fts_fallback_count`, `embed_skip_count`) and `MemoryServices.get_counters()` reading the retriever, the ingestion service, the embedding client status, and `get_activation_mode()` at call time.
- `REQ-002`: `StatsViewModel` carries `memory_mode: str | None`, `memory_circuit_open`, `memory_fts_fallback_count`, and `memory_embed_skip_count`; `_collect_stats` fills them from `ctx.services_required.memory.get_counters()` when the layer exists and leaves defaults otherwise; `memory_consistency_failures` is removed.
- `REQ-003`: `/stats` prints `Memory mode`, the embed state (circuit open or FTS-only fallback count), and `Memory embed skip` when the layer exists, and prints no memory line when it does not.
- `REQ-004`: Delete `RuntimeStats.stat_memory_consistency_failures`, `stat_memory_circuit_open`, and `stat_memory_fts_fallback_count` and the test fixture lines that assign them.
- `REQ-005`: Regenerate `registry/manifests/memory_api.yaml` and the generated reference table so `MemoryCounters` appears and no other row changes.
- `REQ-006`: `agent_10_06` describes the memory diagnostics that exist (the four short mode labels, the circuit and fallback state, the embed-skip count) and drops the false "not yet implemented" claim; `agent_11_03:85` states the embed-skip count is printed; `agent_11_01` names the mode labels the command prints.
- `REQ-007`: A test makes each printed counter non-zero from the real facade components (not from `ctx.stats`) before `/stats` is touched.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/services.py` | Modify | Add `MemoryCounters` and `get_counters()` | REQ-001, REQ-005; AC-1 | `scripts/agent/memory/services.py:36-60` holds the components and `get_activation_mode()`; `retriever.py:277` and `ingestion.py:80,230` hold the counters (checked in Step 3) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify | Add facade tests: counters read live, mode follows the circuit and the enable flag | REQ-001, REQ-007; AC-1 | `tests/agent/memory/test_memory_layer.py:761-800` is the facade test class (checked in Step 2) | itself | Verified |
| `registry/manifests/memory_api.yaml` | Modify | Regenerate with the manifest generator | REQ-005; AC-5 | the generator scans `scripts/agent/memory/` for public classes (checked in Step 3) | N/A: generated file | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Regenerate the guarded block | REQ-005; AC-5 | generated from the manifest (checked in Step 3) | N/A: generated file | Verified |
| `scripts/agent/commands/models.py` | Modify | Update `StatsViewModel`: add the mode and embed-skip fields, remove the consistency field | REQ-002; AC-2 | `scripts/agent/commands/models.py:28-48` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Read the counters from the facade and print the memory lines | REQ-002, REQ-003; AC-2, AC-3 | `scripts/agent/commands/cmd_config_stats.py:45-120` (checked in Step 3) | `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_cmd_config_char.py` | Verified |
| `scripts/agent/context.py` | Modify | Delete the three dead `RuntimeStats` memory fields | REQ-004; AC-4 | `scripts/agent/context.py:286-288`; `rg stat_memory scripts` finds only the declarations and the dead reads (checked in Step 3) | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Remove the consistency fixture line; add `/stats` tests with and without the memory layer | REQ-003, REQ-004, REQ-007; AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_config.py:51,100-180` (checked in Step 2) | itself | Verified |
| `tests/agent/commands/test_cmd_config_char.py` | Modify | Remove the consistency fixture line | REQ-004; AC-4 | `tests/agent/commands/test_cmd_config_char.py:59` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` | Modify | Rewrite the Memory Diagnostics section to match the command | REQ-006; AC-6 | `agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md:53-59` (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | State that `/stats` prints the embed-skip count | REQ-006; AC-6 | `agent_11_03_memory-module-reference.md:85` says the count is only logged (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Name the mode labels `/stats` prints beside the mode table | REQ-006; AC-6 | `agent_11_01_memory-overview-and-modes.md:70-95` describes the modes (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/retriever.py` | `fts_fallback_count` and `last_retrieval_mode` (`:277-327`) | REQ-001 |
| `scripts/agent/memory/ingestion.py` | `stat_embed_skip` (`:80,230`) | REQ-001 |
| `scripts/agent/memory/embedding_client.py` | `get_status()` returns the circuit state (`:172-179`) | REQ-001 |
| `scripts/agent/startup_banner.py` | Two-value `memory_mode` on the banner; unchanged | REQ-006 |
| `scripts/db/session_consistency.py` | Returns findings without a counter, so the consistency field has no source | REQ-004 |

## Acceptance Criteria
- AC-1: `get_counters()` returns the current retriever fallback count, ingestion embed-skip count, circuit state, and the activation mode, and a count incremented on the components appears on the next call (REQ-001, REQ-007).
- AC-2: `StatsViewModel` has no `memory_consistency_failures`; `_collect_stats` returns the memory fields from the facade, and default values when `ctx.services_required.memory` is `None` (REQ-002).
- AC-3: `/stats` output contains `Memory mode`, the embed state, and `Memory embed skip` when the layer exists with non-zero counters, and no memory line when it does not (REQ-003, REQ-007).
- AC-4: `rg -n "stat_memory_" scripts tests` returns no match and `RuntimeStats` has the remaining fields only (REQ-004).
- AC-5: after `uv run python tools/generate_reference_table.py --manifests --type memory`, only the `MemoryCounters` row appears and `--check` reports no drift (REQ-005).
- AC-6: the three documents match the command; `rg -n "not yet implemented" docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` shows no `/stats` claim; the doc gates pass; `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports` pass (REQ-006).

## Tests
- Write first: facade tests that raise the retriever's `fts_fallback_count`, the ingestion `stat_embed_skip`, and the embed client's circuit state, then assert `get_counters()` (REQ-001, REQ-007).
- `/stats` tests with a stub facade returning non-zero counters and with `memory = None` (REQ-003).
- Remove the two fixture assignments and confirm the existing `/stats` tests still pass (REQ-004).
- Run the diagnostics-related suites unchanged (REQ-002).

## Documentation Impact
Required (REQ-006): `agent_10_06`, `agent_11_03`, `agent_11_01`, plus the regenerated `agent_11_04` and manifest (REQ-005), located through `docs/00_index.md` task-scope mapping; edits follow `skills/python-documentation/SKILL.md` and the doc gates of `rules/tool-gates.md`; docs stay in English.

## Assumptions
- Owner decision of 2026-12-15 (wire the layer; connect the counters) as recorded in the Issue; the live-read design replaces the Issue's forward-into-`ctx.stats` idea on the evidence above and is the smaller change.
- The startup banner keeps its two-value `memory_mode` (UNK-01); it reads configuration at startup and `/stats` shows the runtime mode.
- Overlap with the other memory Plans on the manifest and generated table, on `agent_10_06` and `agent_11_01`, and on `context.py` (different dataclass) is sequencing only; land the wiring Plan first and regenerate once per commit.
- Overlaps found by the Step 8b report were each judged compatible: the mixin pass-through Plan removes an `__init__` in `cmd_config_stats.py` while this Plan edits `_collect_stats` and `_cmd_stats`; the config-plumbing Plan edits the `memory_min_importance` fixture line in `test_agent_cmd_config.py` and `test_memory_layer.py` while this Plan edits the consistency fixture line and the facade tests; `context.py` is edited by the wiring Plan (`AppServices`), the injection Plan (`ConversationState`), and this Plan (`RuntimeStats`) in different classes; the manifest and generated table are regenerated once per commit by the memory Plans. Land the wiring Plan first.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the banner's two-value `memory_mode` should become the four-label mode | Not decided; the banner runs before the layer is built | Left unchanged; revisit with the maintainer | False |
| UNK-02 | Where `stat_memory_consistency_failures` was expected to be written | No counter exists anywhere in `scripts/` | Deleted rather than invented | False |
| UNK-03 | Whether operators rely on the long mode labels in `agent_10_06` and `agent_11_01` | No code ever printed them | Documents narrowed to the labels the code returns | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/services.py` | Modify | Medium | 4 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/memory_api.yaml` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/models.py` | Modify | Medium | 0 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Medium | 4 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/context.py` | Modify | Medium | 9 | High (96% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_config_char.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: twelve targets (a new public dataclass, a view model change, a command change, deletion of three runtime fields, generated files, and three documents).

Architecture: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD `886ebaef7`; `commands` already reads `ctx.services_required`; `MemoryCounters` lives in `agent.memory.services`, imported lazily by no one (the command reads attributes). Dependency graph: `rg "stat_memory_"` finds the three declarations, the three dead reads, and two test fixture lines; `StatsViewModel` is constructed in `cmd_config_stats.py` and read by its printer.

Consumer scan (new public class, removal of three fields): all candidates are rows; `registry` and the generated table are regenerated.

Predictable fallout check: generated blocks - one new `MemoryCounters` row; pinned counts: `tests/agent/commands/test_agent_cmd_config.py` asserts printed lines for stats, so the output ordering must keep existing lines; module size: far under 32768 B; skill size and tool inventory: not affected.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, lock, or dependency change. Persisted schema check: none.

Validation quality baseline (HEAD `886ebaef7`, 2026-12-15): `_collect_stats` and `_cmd_stats` are small A/B-level functions; `vulture --min-confidence 80` exit 0 for the touched files. diff-cover: new lines are covered by the facade and `/stats` tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Add the facade accessor**
   - [ ] Write the counter tests first, then add `MemoryCounters` and `get_counters()` (REQ-001, REQ-007; `scripts/agent/memory/services.py`, `tests/agent/memory/test_memory_layer.py`)
2. **Phase 2: Regenerate the manifest and reference table**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests --type memory` and confirm only the new class row appears (REQ-005; `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`)
3. **Phase 3: Read live in `/stats` and delete the dead fields**
   - [ ] Change the view model and the command, delete the three runtime fields and the fixture lines, and add the `/stats` tests in one commit (REQ-002, REQ-003, REQ-004, REQ-007; `scripts/agent/commands/models.py`, `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/context.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_cmd_config_char.py`)
4. **Phase 4: Correct the documents**
   - [ ] Rewrite the Memory Diagnostics section, the embed-skip note, and the mode-label note and run the doc gates (REQ-006; `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`)
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-007; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/services.py` | Unit | `uv run pytest tests/agent/memory/test_memory_layer.py` | Pass; counters read live |
| `scripts/agent/commands/` | Unit | `uv run pytest tests/agent/commands/test_agent_cmd_config.py tests/agent/commands/test_cmd_config_char.py` | Pass with and without the layer |
| manifest and reference | Generator | `uv run python tools/generate_reference_table.py --manifests --type memory`; `--check` | Only `MemoryCounters` added; no drift |
| `scripts/` | Static and contract | `uv run ruff check .`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_docstrings.py` | Clean; 10 kept, 0 broken |
| `docs/23_agent/` | Doc gates | `uv run python tools/run_validation_gates.py` | All applicable doc checkers pass |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: `/stats` raises when the facade raises → **Mitigation**: the command reads through a guarded call and falls back to the default fields, as the other facade reads in this command do.
- **Risk**: deleting `RuntimeStats` fields breaks a reader this review missed → **Mitigation**: `rg "stat_memory_" scripts tests docs` is the AC-4 gate and the type checker reports attribute errors.
- **Risk**: the new public class changes the manifest in more than one row → **Mitigation**: inspect the generator diff and stop if other rows change.
- **Risk**: the wiring Plan is not implemented first → **Mitigation**: structured dependency; without `AppServices.memory` the command shows no memory line.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: add the facade accessor and its tests (rows 1-2) | Completed | — | 20261215-153903 |  |
| 2 | Phase 2: regenerate manifest and reference (rows 3-4) | Completed | — | 20261215-153903 |  |
| 3 | Phase 3: read live in `/stats` and delete the dead fields (rows 5-9) | Completed | — | 20261215-153903 | one commit |
| 4 | Phase 4: correct the documents (rows 10-12) | Completed | — | 20261215-153903 |  |
| 5 | Phase 5: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-113355_01_scripts_agent_memory_services.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-113355_03_registry_manifests_memory_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-113355_04_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-113355_05_scripts_agent_commands_models.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-113355_06_scripts_agent_commands_cmd_config_stats.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-113355_07_scripts_agent_context.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-113355_08_tests_agent_commands_test_agent_cmd_config.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-113355_10_docs_23_agent_agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-113355_11_docs_23_agent_agent_11_03_memory-module-reference.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-113355_12_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-192205_memrev005_address-stats-memory-counters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-111239
- **Evidence revision**: 886ebaef748e455dd5af6d27328b4803999ddf23
- **Related target files**: `scripts/agent/memory/services.py`, `tests/agent/memory/test_memory_layer.py`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, `scripts/agent/commands/models.py`, `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/context.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_cmd_config_char.py`, `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent (Option A); legacy live reads at `34e285b12^` | `scripts/agent/memory/services.py` | 1 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-005 | Issue Documentation Impact (manifest signature change) | `scripts/agent/memory/services.py` | 1 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-001 | Issue Implementation Intent (Option A); legacy live reads at `34e285b12^` | `tests/agent/memory/test_memory_layer.py` | 1 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-007 | Issue AI Implementation Instruction | `tests/agent/memory/test_memory_layer.py` | 1 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-005 | Issue Documentation Impact (manifest signature change) | `registry/manifests/memory_api.yaml` | 2 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Issue Documentation Impact (manifest signature change) | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 2 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-002 | Issue Implementation Intent; `cmd_config_stats.py:69-75`, `models.py:40-42` | `scripts/agent/commands/models.py` | 3 | AC-2 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-002 | Issue Implementation Intent; `cmd_config_stats.py:69-75`, `models.py:40-42` | `scripts/agent/commands/cmd_config_stats.py` | 3 | AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_cmd_config_char.py` | Confirmed by repository evidence |
| REQ-003 | Issue Implementation Intent (add the missing Mode and Embed skip lines) | `scripts/agent/commands/cmd_config_stats.py` | 3 | AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_cmd_config_char.py` | Confirmed by repository evidence |
| REQ-004 | Step 2: no writer exists; Issue: source-or-delete for the consistency field | `scripts/agent/context.py` | 3 | AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-003 | Issue Implementation Intent (add the missing Mode and Embed skip lines) | `tests/agent/commands/test_agent_cmd_config.py` | 3 | AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-004 | Step 2: no writer exists; Issue: source-or-delete for the consistency field | `tests/agent/commands/test_agent_cmd_config.py` | 3 | AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Confirmed by repository evidence |
| REQ-007 | Issue AI Implementation Instruction | `tests/agent/commands/test_agent_cmd_config.py` | 3 | AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-004 | Step 2: no writer exists; Issue: source-or-delete for the consistency field | `tests/agent/commands/test_cmd_config_char.py` | 3 | AC-4 | `tests/agent/commands/test_cmd_config_char.py` | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact; Step 2 finding (4) | `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact; Step 2 finding (4) | `docs/23_agent/agent_11_03_memory-module-reference.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Documentation Impact; Step 2 finding (4) | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 4 | AC-6 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-113355 -->
