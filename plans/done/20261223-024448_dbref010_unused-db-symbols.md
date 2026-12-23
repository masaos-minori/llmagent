## Goal
- The unused symbols `DocumentRow`, `PurgeCounts` and `coalesce_str` no longer exist.

## Priority
Low

## Scope
- **In-Scope**: Deleting the three definitions, the `PurgeCounts` re-export in `agent/services/models.py` and its docstring mention.
- **Out-of-Scope**: `SessionRow`, `MessageRow`, `DbHealthMetrics`, `begin_exclusive`, and `WalCheckpointCounts` with its re-export.
- **Dependencies**: Runs after the dbref009 Plan, which removes the package re-export of the two DTOs.
  - **Depends on**: plans/20261223-024349_dbref009_db-package-facade.md | phase all | it removes `DocumentRow` and `PurgeCounts` from `scripts/db/__init__.py`; deleting them first would break the package import

## Background
`PurgeCounts` was meant as the return type of the session purge, which now returns `MaintenanceResult` with the same counts. `DocumentRow` lost its last user with the store protocols.

## Problem
Two DTOs and one helper are defined and re-exported but never constructed, annotated or called.

## Reason for Change
Dead types look like live contracts.

## Implementation Intent
Delete the three symbols and their re-exports.

## Requirements
- `REQ-001`: Delete `DocumentRow` and `PurgeCounts` from `db.models` and `coalesce_str` from `db.helper`.
- `REQ-002`: Delete the `PurgeCounts` import and `__all__` entry from `agent/services/models.py` and update its module docstring.
- `REQ-003`: No reference to the three names remains and behavior is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/models.py` | Modify: delete `PurgeCounts` from the `db.models` import, from `__all__` and from the module docstring. | It re-exports a type that is removed. | REQ-002, REQ-003 / AC-1, AC-2 | Docstring line naming `PurgeCounts`, the import list and `__all__ = [` with `PurgeCounts` (checked in Step 2) | `tests/agent` | Verified |
| `scripts/db/models.py` | Modify: delete the dataclasses `PurgeCounts` and `DocumentRow`. | No construction or annotation use. | REQ-001, REQ-003 / AC-1, AC-2 | `class PurgeCounts`, `class DocumentRow`; `rg` finds only definitions and re-exports (checked in Step 2) | `tests/db` | Verified |
| `scripts/db/helper.py` | Modify: delete the function `coalesce_str`. | No caller. | REQ-001, REQ-003 / AC-1, AC-2 | `def coalesce_str`; `rg -nw coalesce_str` finds only the definition (checked in Step 2) | `tests/db/test_sqlite_helper.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/__init__.py` | Re-exports both DTOs today; the dbref009 Plan removes it. | REQ-003 |
| `scripts/db/maintenance.py` | `purge_old_sessions` returns `MaintenanceResult`, confirming nothing to wire. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002, REQ-003): `rg -nw 'DocumentRow|PurgeCounts|coalesce_str' scripts tests tools deploy docs` returns nothing.
- `AC-2` (REQ-003): `uv run pytest tests/db tests/agent` passes, and `mypy` and `lint-imports` pass.

## Tests
- `REQ-003`: existing `tests/db` and `tests/agent`; no new test for a deletion.

## Documentation Impact
N/A: no document names the three symbols (`rg`, checked in Step 2).

## Assumptions
- No consumer outside the repository: the modules are internal to the deployed `scripts/` tree.
- Overlap judgment: the mcpcallref010 Plan adds a field to `McpProbeResult` in `scripts/agent/services/models.py`; compatible, a different part of the file.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/models.py` | Modify | Low | 13 | High (94% single author) | not applicable (rsynced) |
| `scripts/db/models.py` | Modify | Low | 4 | High (95% single author) | not applicable (rsynced) |
| `scripts/db/helper.py` | Modify | Low | 7 | High (98% single author) | not applicable (rsynced) |

## Design
Path B: names are removed from two modules' public surface. Deletion only, no alternative to choose.

Consumer scan (`tools/scan_change_consumers.py` with the three names, and `rg -nw`, checked in Step 3): `scripts/db/__init__.py` (reference row, handled by the dbref009 Plan), `scripts/agent/services/models.py` (target row); no other importer of `PurgeCounts` through the agent module. The other candidates the tool listed import different names from `db.models` or only execute `db/helper.py`: not affected. Fallout check: files only shrink; no inventory or pinned count changes. Persisted schema: not touched.

## Implementation steps
1. **Phase 1: Remove the re-export**
   - [ ] Delete `PurgeCounts` from `scripts/agent/services/models.py` (REQ-002).
2. **Phase 2: Delete the definitions**
   - [ ] Delete `PurgeCounts` and `DocumentRow` from `scripts/db/models.py` (REQ-001).
   - [ ] Delete `coalesce_str` from `scripts/db/helper.py` (REQ-001).
3. **Phase 3: Verification**
   - [ ] Run the Validation plan for `scripts/db/models.py`, after repeating the repository search (REQ-003).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/models.py` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/` | Static | AC-1 `rg` | No match | Matches (definitions, re-exports) |
| `tests/db`, `tests/agent` | Unit | `uv run pytest tests/db tests/agent -q -n auto` | Pass | Pass (part of the full run: 20564 passed, 14 skipped) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A user appears between planning and implementation. → **Mitigation**: Repeat the search immediately before deletion, as the Issue requires.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Drop PurgeCounts re-export | Completed | — | 20261223-170540 |  |
| 2 | Delete the three symbols | Completed | — | 20261223-170540 |  |
| 3 | Run the checks | Completed | — | 20261223-170540 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-164157_01_scripts_agent_services_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-164157_02_scripts_db_models.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261223-164157_03_scripts_db_helper.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004409_dbref010_unused-db-symbols.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-024448
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/services/models.py`, `scripts/db/models.py`, `scripts/db/helper.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Required Changes | `scripts/agent/services/models.py` | 1 | AC-1, AC-2 | `tests/agent` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/agent/services/models.py` | 1 | AC-1, AC-2 | `tests/agent` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/db/models.py` | 2, 3 | AC-1, AC-2 | `tests/db` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/db/models.py` | 2, 3 | AC-1, AC-2 | `tests/db` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/db/helper.py` | 2 | AC-1, AC-2 | `tests/db/test_sqlite_helper.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria | `scripts/db/helper.py` | 2 | AC-1, AC-2 | `tests/db/test_sqlite_helper.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-164157 -->
