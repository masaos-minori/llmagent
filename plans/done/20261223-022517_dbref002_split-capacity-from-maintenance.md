## Goal
- The capacity collector lives in a new `scripts/db/capacity.py`, and `scripts/db/maintenance.py` contains no capacity code.

## Priority
Low

## Scope
- **In-Scope**: Moving `_MEASURED_FIELDS`, `_BYTES_PER_MB`, `_SECONDS_PER_HOUR`, `StoreMeasurement` and `CapacityCollector` to `db/capacity.py`, repointing importers and test patch targets, and correcting two docstrings.
- **Out-of-Scope**: Capacity thresholds and metrics, behavior changes, a compatibility re-export from `maintenance.py`, and re-export from `db/__init__.py`.
- **Dependencies**: Sibling issues dbref003 and dbref004 also edit `scripts/db/maintenance.py`; do not run them in parallel with this Plan. Unimplemented RAG implementation procedures also edit `ingester.py` (compatible, see Assumptions).
  - **Depends on**: plans/20261223-022432_dbref001_purge-archives-dead-except.md | phase all | both edit `scripts/db/maintenance.py`; dbref001 goes first

## Background
`_MEASURED_FIELDS`, `StoreMeasurement` and `CapacityCollector` sit at the end of `scripts/db/maintenance.py`, which is 29581 B against a 32768 B module-size limit.

## Problem
Two unrelated responsibilities share a module that has little room left.

## Reason for Change
The next maintenance change is likely to hit the size gate.

## Implementation Intent
Create `db/capacity.py`, move the collector verbatim, update importers, and correct the docstrings.

## Requirements
- `REQ-001`: Move the capacity definitions and their constants to the new `scripts/db/capacity.py` with no behavior change and no re-export from `maintenance.py`.
- `REQ-002`: Every consumer and every test patch target of the moved names refers to `db.capacity`.
- `REQ-003`: The `maintenance.py` docstring no longer claims corruption recovery, and the `mdq_capacity.py` docstring names `db.capacity.CapacityCollector`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/capacity.py` | Create: new module with `StoreMeasurement`, `CapacityCollector` and their constants, moved verbatim with their imports. | Gives capacity measurement its own module. | REQ-001 / AC-1 | The definitions under the `Capacity measurement` banner of `scripts/db/maintenance.py` use only `shared.capacity_metrics`, `db.config`, `db.recovery.run_integrity_check`, `db.recovery_classification.DbCondition`, `shutil`, `time`, `dataclass`, `Path` (checked in Step 3) | `tests/db/test_db_maintenance.py`, `tests/integration/test_capacity_policy_invariant.py` | Verified |
| `scripts/db/maintenance.py` | Modify: delete the capacity section and its now-unused imports, and drop the recovery claim from the module docstring. | Removes the second responsibility. | REQ-001, REQ-003 / AC-1, AC-4 | `shared.capacity_metrics` names, `CAPACITY_STORE_PATH_KEYS`, `CAPACITY_THRESHOLD_PAIRS`, `CapacityThresholds`, `run_integrity_check`, `DbCondition` and `shutil` are used only in the capacity section; docstring says `and corruption recovery` (checked in Step 3) | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/agent/capacity_monitor.py` | Modify: import `CapacityCollector` from `db.capacity`. | Importer of the moved class. | REQ-002 / AC-2 | `from db.maintenance import CapacityCollector` (checked in Step 3) | `tests/agent/test_capacity_monitor.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_capacity.py` | Modify: import from `db.capacity` and correct the docstring reference. | Importer of the moved class. | REQ-002, REQ-003 / AC-2, AC-4 | Import `from db.maintenance import CapacityCollector` and docstring `db.maintenance.CapacityCollector.measure_store` (checked in Step 3) | N/A: covered by AC-2 and the lint and type checks | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify: import `CapacityCollector` from `db.capacity`. | Importer of the moved class. | REQ-002 / AC-2 | `from db.maintenance import CapacityCollector`, used at `CapacityCollector(db_cfg, thresholds)` (checked in Step 3) | N/A: covered by AC-2 and the lint and type checks | Verified |
| `tests/db/test_db_maintenance.py` | Modify: import the moved names from `db.capacity` and repoint the `db.maintenance.run_integrity_check`, `db.maintenance.shutil.disk_usage` and `db.maintenance.time.monotonic` patch strings to `db.capacity`. | The collector tests patch the old module. | REQ-002 / AC-3 | `class TestCapacityCollector` patches all three strings (checked in Step 3) | itself | Verified |
| `tests/integration/test_capacity_policy_invariant.py` | Modify: import `CapacityCollector` from `db.capacity`. | Importer of the moved class. | REQ-002 / AC-2, AC-3 | `from db.maintenance import CapacityCollector` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/__init__.py` | Imports from `db.maintenance`; confirms none of the moved names is re-exported. | REQ-001 |
| `scripts/db/recovery.py` | Owner of `run_integrity_check`; must not import the new module (no cycle). | REQ-001 |
| `deploy/deploy.sh` | Syncs `scripts/` as a tree, so a new module is deployed without an edit. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n 'Capacity(Collector|Thresholds|Level)|StoreMeasurement|_MEASURED_FIELDS|capacity_metrics' scripts/db/maintenance.py` returns nothing.
- `AC-2` (REQ-002): `rg -n 'db\.maintenance import.*Capacity|db\.maintenance\.(run_integrity_check|shutil|time|CapacityCollector)' scripts tests` returns nothing.
- `AC-3` (REQ-002): `uv run pytest tests/db tests/agent/test_capacity_monitor.py tests/integration/test_capacity_policy_invariant.py` passes.
- `AC-4` (REQ-003): `rg -n 'corruption recovery|recover_corruption' scripts/db/maintenance.py` returns nothing, and `rg -n 'db\.maintenance\.CapacityCollector' scripts` returns nothing.

## Tests
- `REQ-001`, `REQ-002`: the existing `TestCapacityCollector` cases and the capacity invariant tests, unchanged except for import and patch targets.

## Documentation Impact
N/A: no `docs/` file names the collector or its module (`rg -ln 'CapacityCollector|StoreMeasurement' docs` returns nothing).

## Assumptions
- Unimplemented RAG procedures under `implementations/` (timestamps 20261222-2023*, -2054*, -2103*) edit other parts of `scripts/rag/ingestion/ingester.py`. This Plan changes one import line, so the order is free; locate the line by content.
- The collector tests stay in `tests/db/test_db_maintenance.py`; only their targets move.
- Overlap judgment: the dbref001 Plan also targets `scripts/db/maintenance.py`; sequencing dependency (recorded as `Depends on`), its one-clause removal does not contradict this move.
- The `recover_corruption` line in the `maintenance.py` maintenance-schedule docstring is removed together with the recovery claim, because the Issue places recovery in `recovery.py`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/capacity.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/db/maintenance.py` | Modify | Low | 4 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/capacity_monitor.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_capacity.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Low | 15 | High (98% single author) | not applicable (rsynced) |
| `tests/db/test_db_maintenance.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_capacity_policy_invariant.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (new module). Recorded consumers of the moved names (`rg`, checked in Step 3): `agent/capacity_monitor.py`, `mcp_servers/mdq/mdq_capacity.py`, `rag/ingestion/ingester.py`, `tests/db/test_db_maintenance.py`, `tests/integration/test_capacity_policy_invariant.py`: all target rows. `db/__init__.py`: not affected (no re-export of the three names).

- Architecture: `db.capacity` imports `db.config`, `db.recovery`, `db.recovery_classification` and `shared`; nothing in `db` imports `db.capacity`, so there is no cycle and no import-contract change.
- Fallout: `maintenance.py` shrinks by the capacity section; the new module is far below 32768 B; `ingester.py` (30660 B) does not grow; no tool inventory or generated block changes.
- Operational: no schema, process or lock change; `deploy.sh` rsyncs `scripts/` with `--delete`.
- History: see the churn column of `Affected areas`.

## Implementation steps
1. **Phase 1: Create the module and remove the old section**
   - [ ] Create `scripts/db/capacity.py` from the capacity section (REQ-001).
   - [ ] Remove the section, unused imports and the recovery claim from `scripts/db/maintenance.py` (REQ-001, REQ-003).
2. **Phase 2: Repoint consumers and tests**
   - [ ] Repoint `scripts/agent/capacity_monitor.py`, `scripts/mcp_servers/mdq/mdq_capacity.py` and `scripts/rag/ingestion/ingester.py` (REQ-002, REQ-003).
   - [ ] Repoint `tests/db/test_db_maintenance.py` and `tests/integration/test_capacity_policy_invariant.py` (REQ-002).
3. **Phase 3: Verification**
   - [ ] Run the Validation plan for `scripts/db/capacity.py` and `scripts/db/maintenance.py` (REQ-001, REQ-002, REQ-003).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/capacity.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: move | **Phases**: 1, 2 | **Reason**: removing the names from `maintenance.py` breaks every importer until it is repointed

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/maintenance.py` | Static | AC-1 `rg` | No match | Matches (the section to move) |
| `scripts/`, `tests/` | Static | AC-2 and AC-4 `rg` | No match | Matches (the references to repoint) |
| `tests/db`, capacity tests | Unit and integration | `uv run pytest tests/db tests/agent/test_capacity_monitor.py tests/integration/test_capacity_policy_invariant.py -q` | Pass | 769 passed (`tests/db` with the two capacity test modules) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A patch string left on `db.maintenance` still resolves for `shutil` and `time` and silently stops controlling the collector. → **Mitigation**: AC-2 searches for every old patch prefix.
- **Risk**: A hidden importer of the old names exists. → **Mitigation**: `rg` over `scripts/` and `tests/`, plus mypy and pytest.
- **Risk**: Parallel edits to `maintenance.py` by sibling Plans. → **Mitigation**: The `Depends on` order and the sequencing note in Dependencies.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create db/capacity.py and trim maintenance.py | Completed | — | 20261223-164755 |  |
| 2 | Repoint importers and patch targets | Completed | — | 20261223-164755 |  |
| 3 | Run the checks | Completed | — | 20261223-164755 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-163143_01_scripts_db_capacity.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-163143_02_scripts_db_maintenance.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-163143_03_scripts_agent_capacity_monitor.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163143_04_scripts_mcp_servers_mdq_mdq_capacity.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163143_05_scripts_rag_ingestion_ingester.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163143_06_tests_db_test_db_maintenance.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004401_dbref002_split-capacity-from-maintenance.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-022517
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/db/capacity.py`, `scripts/db/maintenance.py`, `scripts/agent/capacity_monitor.py`, `scripts/mcp_servers/mdq/mdq_capacity.py`, `scripts/rag/ingestion/ingester.py`, `tests/db/test_db_maintenance.py`, `tests/integration/test_capacity_policy_invariant.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes, Constraints | `scripts/db/capacity.py` | 1, 3 | AC-1 | `tests/db/test_db_maintenance.py`, `tests/integration/test_capacity_policy_invariant.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes, Constraints | `scripts/db/maintenance.py` | 1, 3 | AC-1, AC-4 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes | `scripts/db/maintenance.py` | 1, 3 | AC-1, AC-4 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `scripts/agent/capacity_monitor.py` | 2 | AC-2 | `tests/agent/test_capacity_monitor.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes | `scripts/mcp_servers/mdq/mdq_capacity.py` | 2 | AC-2, AC-4 | AC-2 `rg`, capacity tests | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes | `scripts/mcp_servers/mdq/mdq_capacity.py` | 2 | AC-2, AC-4 | AC-4 `rg` | Explicit in issue |
| REQ-002 | Issue Required Changes | `scripts/rag/ingestion/ingester.py` | 2 | AC-2 | AC-2 `rg`, capacity tests | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes | `tests/db/test_db_maintenance.py` | 2 | AC-3 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes | `tests/integration/test_capacity_policy_invariant.py` | 2 | AC-2, AC-3 | `tests/integration/test_capacity_policy_invariant.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-163143 -->
