## Goal
- Remove the `MemoryServices` options production never uses and make the documents match what `/stats` prints.

## Priority
Low

## Scope
- **In-Scope**: Remove `use_memory_layer`, `db_config`, the embedding-client fallback, and the `disabled` label; require `embedding_client`; update the factory, tests, and two documents.
- **Out-of-Scope**: The `hybrid` / `fts-only` / `degraded` labels, `/stats` output, the startup banner's configuration-based label, and the `use_memory_layer` configuration key.
- **Dependencies**: Runs after the trimming-stage Plan (memref002), which edits the same facade module and facade test construction.
  - **Depends on**: plans/20261223-014956_memref002_dormant-snippet-trimming-stage.md | phase all | same facade module and the same test construction

## Background
Verification on 2026-12-23 corrected the Issue: the owner question was already answered by `memrev005` `REQ-003` (`/stats` prints no memory line without a layer), so the code is right and the `disabled` wording in the documents is wrong.

## Problem
The factory returns `None` when the layer is off and never passes `use_memory_layer`, so the `disabled` branch is unreachable; `_db_config` is never read; the `getattr(retriever, "embed_client")` fallback never runs.

## Reason for Change
A disabled layer has two representations and the facade has unused inputs.

## Implementation Intent
Make the embedding client a required argument and delete the switch and the stored configuration.

## Requirements
- `REQ-001`: `MemoryServices` takes no `use_memory_layer` or `db_config` argument and stores neither.
- `REQ-002`: `embedding_client` is a required argument with no fallback, and `get_activation_mode()` returns only `fts-only`, `degraded`, or `hybrid`, unchanged for every production construction.
- `REQ-003`: `agent_11_01` and `agent_11_03` state that `/stats` prints no memory line without a layer and do not list `disabled` as a printed label; `/stats` output is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/services.py` | Modify: delete the two arguments, their attributes, the fallback, the `disabled` branch, and the `DbConfig` import; make `embedding_client` required and remove the `None` checks that follow from the optional type. | None of them is used by production. | `REQ-001`, `REQ-002` / `AC-1`, `AC-2` | `scripts/agent/memory/services.py` `use_memory_layer: bool = True`, `self._db_config = db_config`, `getattr(` (checked in Step 2) | `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_injection.py` | Verified |
| `scripts/agent/factory.py` | Modify: delete the `db_config=ctx.cfg.db` argument of the `MemoryServices(...)` call only. | The parameter no longer exists. | `REQ-001` / `AC-1` | `scripts/agent/factory.py` `embedding_client=embed_client,` followed by `db_config=ctx.cfg.db,` in the facade construction (checked in Step 2) | `tests/agent/test_agent_factory.py` | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify the two facade constructions to pass an embedding client and no `db_config`. | The signature changes. | `REQ-001`, `REQ-002` / `AC-2` | `tests/agent/memory/test_memory_layer.py` `return MemoryServices(`, `db_config=MIN_DB_CONFIG,` in `_services` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_injection.py` | Modify the facade construction to pass an embedding client by keyword and no `db_config`, if the trimming-stage change kept it. | The signature changes. | `REQ-001`, `REQ-002` / `AC-2` | `tests/agent/memory/test_injection.py` `injection, MagicMock(), MagicMock(), MagicMock(), db_config=MagicMock()` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Rewrite the `/stats` sentence above the mode table. | It says `/stats` prints `disabled`. | `REQ-003` / `AC-3` | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` `prints the short mode label (`hybrid`, `fts-only`, `degraded`, or `disabled`` (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Rewrite the `/stats` bullet to list three labels and state the no-layer case. | It lists `disabled`. | `REQ-003` / `AC-3` | `docs/23_agent/agent_11_03_memory-module-reference.md` `` `/stats` prints the memory mode (`hybrid`, `fts-only`, `degraded`, `disabled`) `` (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/cmd_config_stats.py` | Reads the counters only when the facade exists. | `REQ-003` |
| `scripts/agent/startup_banner.py` | Its `disabled` label comes from configuration. | `REQ-003` |
| `plans/done/20261215-111239_memrev005_stats-memory-diagnostics.md` | `REQ-003`: no memory line without a layer. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n "use_memory_layer|_db_config|getattr" scripts/agent/memory/services.py` prints nothing.
- `AC-2` (`REQ-002`): `mypy` passes and the memory layer, injection, and factory tests pass.
- `AC-3` (`REQ-003`): No document says that `/stats` prints `disabled`, and the `/stats` tests pass unchanged.

## Tests
- `REQ-001`, `REQ-002`: Memory layer, injection, and factory tests with the adjusted constructions.
- `REQ-003`: `tests/agent/commands/test_agent_cmd_config.py` passes unchanged.

## Documentation Impact
Required: `agent_11_01` and `agent_11_03` (`REQ-003`). The generated reference lists the class name only, so it does not change; confirm with the reference check.

## Assumptions
- The mode table of `agent_11_01` keeps its `Memory layer disabled` row: it describes a system mode, and only the `/stats` label claim is wrong.
- Overlaps on `factory.py` with other Plans are compatible: they edit other functions. Overlaps on the memory layer test and `agent_11_01` with the unused-parameter Plan (memref005) are compatible: other cases and sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/services.py` | Modify | Low | 5 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | Low | 13 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_injection.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: a constructor signature changes and more than three files.
- Consumer scan by `rg` for `MemoryServices(`: the factory and the three test constructions in the target rows. `use_memory_layer` elsewhere is the configuration key: not affected.
- Fallout: the files shrink; no list or count changes.

## Implementation steps
1. **Phase 1: Facade and factory**
   - [ ] Change the constructor and the factory call (`REQ-001`, `REQ-002`; `scripts/agent/memory/services.py`, `scripts/agent/factory.py`)
2. **Phase 2: Tests**
   - [ ] Update the constructions (`REQ-001`, `REQ-002`; `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_injection.py`)
3. **Phase 3: Documents**
   - [ ] Rewrite the two statements (`REQ-003`; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`)
4. **Phase 4: Verification**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`, and deploying is the user's decision after commit and push (`REQ-001`; `scripts/agent/memory/services.py`)

### Release units
**Unit**: facade-signature | **Phases**: 1, 2 | **Reason**: existing tests pass the removed argument

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/`, factory and `/stats` | Unit | `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py tests/agent/commands/test_agent_cmd_config.py` | All pass | 483 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A production construction relies on the fallback. → **Mitigation**: The factory is the only production construction and passes the client.
- **Risk**: `/stats` output changes. → **Mitigation**: `cmd_config_stats` is not edited; its tests run unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the unused facade inputs | Completed | — | 20261223-153816 |  |
| 2 | Update the facade constructions | Completed | — | 20261223-153816 |  |
| 3 | Correct the /stats label sentences | Completed | — | 20261223-153816 |  |
| 4 | Run validation and deployment check | Completed | — | 20261223-153816 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-153458_1_scripts_agent_memory_services.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-153458_2_scripts_agent_factory.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-153458_5_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-153458_6_docs_23_agent_agent_11_03_memory-module-reference.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003118_memref004_memory-facade-unused-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-015131
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/memory/services.py`, `scripts/agent/factory.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_injection.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/agent/memory/services.py` | 1, 4 | AC-1, AC-2 | `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (fallback, label) | `scripts/agent/memory/services.py` | 1, 4 | AC-1, AC-2 | `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes | `scripts/agent/factory.py` | 1 | AC-1 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `tests/agent/memory/test_memory_layer.py` | 2 | AC-2 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (fallback, label) | `tests/agent/memory/test_memory_layer.py` | 2 | AC-2 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes | `tests/agent/memory/test_injection.py` | 2 | AC-2 | `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (fallback, label) | `tests/agent/memory/test_injection.py` | 2 | AC-2 | `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-3 | /stats tests | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `docs/23_agent/agent_11_03_memory-module-reference.md` | 3 | AC-3 | /stats tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-153458 -->
