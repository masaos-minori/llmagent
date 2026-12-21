## Goal
- Route `/session stats` through the `DbSessionOps` instance that already owns the cached `DbMaintenanceService`, so every Session maintenance entry in `_cmd_session` uses one owner.

## Priority
Low

## Scope
- **In-Scope**: A `DbSessionOps.stats()` passthrough; `_db_session_stats` reads through `self._db_session_ops.stats()` and keeps the output formatting; removing the then-unused `DbMaintenanceService` import in `cmd_session.py`; the two stats tests that patch the old construction site.
- **Out-of-Scope**: `RagMaintenanceService` construction sites; service constructor internals under `scripts/agent/services/`; the `/session stats` output format.
- **Dependencies**: N/A: none. The cmdrev001 and cmdrev004 Plans also edit `cmd_session.py`, `db_session_ops.py`, and the session test module in other regions (the `purge` path and `_session_list`).

## Background
`DbSessionOps` in `scripts/agent/commands/db_session_ops.py` caches one `DbMaintenanceService` (`_service_for_call`) and serves `health`, `checkpoint`, `vacuum`, `purge`, `recover`, and `retention` through it. `_SessionMixin._db_session_stats` in `scripts/agent/commands/cmd_session.py` (line 141) builds a new `DbMaintenanceService(self._ctx.cfg.db, self._ctx.cfg.maintenance).stats()` on every call, and `DbSessionOps` has no `stats` method. The only two `DbMaintenanceService(` construction sites in `scripts/` are these two. The Issue's open question is answered by the code: `DbMaintenanceService.__init__` stores only the two configuration objects and `stats()` opens its own `SQLiteHelper` connection per call, so the duplicate holds no connection or state and the split is an ownership defect, not a lifecycle defect.

## Problem
Ownership of Session maintenance access is split: `stats` is the only maintenance entry that bypasses the object documented as carrying every run, and each `/session stats` call constructs a throwaway service.

## Reason for Change
Single-owner seams are a recurring architecture rule of this repository, and a cached service object already exists for exactly this access.

## Implementation Intent
Add `DbSessionOps.stats()` as a passthrough to the cached service and call it from `_db_session_stats`, leaving the formatting in the command module.

## Requirements
- `REQ-001`: `DbSessionOps` has a `stats()` method that returns `self._service_for_call().stats()` (a `DbStats`).
- `REQ-002`: `_db_session_stats` obtains its result from `self._db_session_ops.stats()`; `rg "DbMaintenanceService" scripts/agent/commands/cmd_session.py` returns nothing, including the import.
- `REQ-003`: The `/session stats` output (`sessions`, `messages`, `target`) and its job reporting are unchanged.
- `REQ-004`: The two stats tests patch `agent.commands.db_session_ops.DbMaintenanceService`, the site every other maintenance test uses.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/db_session_ops.py` | Modify `DbSessionOps` to add a `stats()` passthrough next to `health()`, and import `DbStats` for its annotation. | `DbSessionOps` exposes no `stats`, so the command module constructs its own service. | REQ-001; AC-1 | `scripts/agent/commands/db_session_ops.py` `health` line 46-49 and `_service_for_call` lines 39-46; `scripts/agent/services/db_maintenance_service.py` `DbMaintenanceService.stats` line 55 (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify `_db_session_stats` to call `self._db_session_ops.stats()` and delete the `DbMaintenanceService` import. | The method constructs `DbMaintenanceService(...)` inline at line 143; the import at line 37 is used only there. | REQ-002, REQ-003; AC-2, AC-3 | `scripts/agent/commands/cmd_session.py` lines 37, 141-152, and the dispatch entry at line 391 (`rg DbMaintenanceService scripts/agent/commands/cmd_session.py` finds lines 37 and 143 only) (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify the two stats tests to patch `agent.commands.db_session_ops.DbMaintenanceService`, and assert the cached instance is reused across two calls. | They patch `agent.commands.cmd_session.DbMaintenanceService`, which no longer exists after the change. | REQ-004, REQ-003; AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` `TestCmdSessionStats` line 1436, patches at lines 1445 and 1465 (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/db_maintenance_service.py` | Shows that the service holds only two configuration objects and no connection. | REQ-001 |
| `tests/agent/commands/test_command_blocking_offload.py` | Constructs `DbSessionOps` and patches `agent.commands.db_session_ops.DbMaintenanceService`. | REQ-004 |
| `scripts/agent/services/models.py` | Defines `DbStats`. | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): `DbSessionOps.stats()` exists, delegates to the cached service, and two calls build one `DbMaintenanceService`.
- AC-2 (REQ-002): `rg "DbMaintenanceService" scripts/agent/commands/cmd_session.py` returns nothing.
- AC-3 (REQ-003, REQ-004): The stats tests pass with the patch at the `db_session_ops` path and the printed pairs are unchanged.
- AC-4 (REQ-004): A test asserts that two stats calls construct the service once.

## Tests
- `REQ-001`, `REQ-003`, `REQ-004`: `uv run pytest tests/agent/commands/test_agent_cmd_session.py -k stats` after moving the patch target, plus the construct-once assertion; `tests/agent/commands/test_command_blocking_offload.py` as a regression check.
- No full-suite run (the issue's Testing Expectations).

## Documentation Impact
N/A: no documentation page names `_db_session_stats` or the construction site (`rg DbMaintenanceService docs` is covered by the docs gates at implementation); the generated reference lists `DbSessionOps` at class level only, so a new method row appears only if the generated-reference check reports it (UNK-01).

## Assumptions
- The cached service is safe for `stats`: it is created lazily from `self._ctx.cfg.db` and `self._ctx.cfg.maintenance`, and `scripts/agent/services/config_reload.py` does not reference the `db` or `maintenance` sections (checked in Step 3), so a reload does not make the cached value stale in a way `health`, `checkpoint`, and `purge` do not already share.
- Compatible overlaps (Step 8b): the cmdrev001 Plan edits the `purge` dispatch and `DbSessionOps.purge`, and the cmdrev004 Plan deletes an assert in `_session_list`; this Plan edits `_db_session_stats`, `DbSessionOps.stats`, and the stats tests, which are different regions.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the generated reference or manifest lists methods of `DbSessionOps`. | The generated page lists the class row; method rows were not checked. | Run `generate_reference_table.py --check` in the docs gates at implementation and regenerate only if it reports drift. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/db_session_ops.py` | Modify | Low: one added method | 4 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low: one method body and an import | 13 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low: test only | 14 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A (3 rows, no public or runtime-facing interface change: `DbSessionOps` is an internal handler of the commands package and gains one method). Direct verification: `rg "DbMaintenanceService\("` over `scripts/` finds exactly the two sites above; `cmd_session.py` imports `DbSessionOps` already (line 24) and uses `self._db_session_ops` (line 60), so no new import is needed there; `db_session_ops.py` imports `DbMaintenanceService` already (line 19) and needs `DbStats` from the service models.
- Fallout: both modules are far below the 32768 B gate; no covered instruction file, pinned count, tool inventory, or generated block changes except the possible reference row (UNK-01).
- Alternative rejected: add a new service owner object; the Issue and the existing seam already name `DbSessionOps`.
- Historical churn (30 days): `test_agent_cmd_session.py` 14, `cmd_session.py` 13, `db_session_ops.py` 4.
- diff-cover baseline: not run; the tree is clean against `master`, so there are no changed lines; the 90% threshold of `rules/toolchain.md` section 7 applies at implementation.

## Implementation steps
1. **Phase 1: Core logic**
   - [ ] Add the `stats()` passthrough (`REQ-001`; `scripts/agent/commands/db_session_ops.py`).
   - [ ] Route `_db_session_stats` through it and delete the import (`REQ-002`, `REQ-003`; `scripts/agent/commands/cmd_session.py`).
2. **Phase 2: Tests**
   - [ ] Move the patch target and add the construct-once assertion (`REQ-003`, `REQ-004`; `tests/agent/commands/test_agent_cmd_session.py`).
3. **Phase 3: Deployment & Verification**
   - [ ] Run the targeted pytest modules and `uv run python tools/run_validation_gates.py` (`REQ-003`; `scripts/agent/commands/cmd_session.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-001`; `scripts/agent/commands/db_session_ops.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/db_session_ops.py` and `cmd_session.py` | Unit | `uv run pytest tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_blocking_offload.py` | Stats tests pass at the new patch target; other cases unchanged. |
| The two modules | Reference and lint gates | `uv run python tools/run_validation_gates.py` | The selected gates pass, including the generated-reference check. |
| Changed `scripts/` lines | Coverage | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | diff-cover at or above 90% on changed lines. |

## Risks
- **Risk**: A test elsewhere patches `agent.commands.cmd_session.DbMaintenanceService`. → **Mitigation**: `rg` in Step 3 found only the two stats tests (lines 1445 and 1465); a missed one fails loudly with an `AttributeError` at patch time.
- **Risk**: The cached service keeps a stale configuration after a reload. → **Mitigation**: See Assumptions: reload does not touch the db or maintenance sections, and six other entries already share the cache.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: `stats()` passthrough and rerouting | Completed | — | 20261221-194131 | Documents 01/02 executed in order; import deleted after rg confirmed no other use. |
| 2 | Tests: patch target and construct-once assertion | Completed | — | 20261221-194131 | Document 03 executed; red-first verified (construct-once case failed against the pre-change code), green after landing. |
| 3 | Deployment and verification | Completed | — | 20261221-194131 | No deploy.sh change. Generated-reference check reported drift from the class docstring summary; manifest and generated page regenerated per the procedure's Verification plan. Targeted 4 passed; batch-end full suite 20304 passed, diff coverage 100%; gates Pass. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-103709_01_scripts_agent_commands_db_session_ops.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-103709_02_scripts_agent_commands_cmd_session.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-103709_03_tests_agent_commands_test_agent_cmd_session.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-031940_cmdrev006_stats-service-instance-bypass.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-095631
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/commands/db_session_ops.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/commands/test_agent_cmd_session.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent (stats passthrough) | `scripts/agent/commands/db_session_ops.py` | 1, 3 | AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Required Changes 1; Acceptance Criteria 1 | `scripts/agent/commands/cmd_session.py` | 1, 3 | AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes 2; Constraints (output unchanged) | `scripts/agent/commands/cmd_session.py` | 1, 3 | AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Target Files (tests); consequence of REQ-002 | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes 2; Constraints (output unchanged) | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-103709 -->
