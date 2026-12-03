## Goal

Report the `mdq.sqlite` level in the health body for the process that owns it, through the capability state and reason code already composed here (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/mcp_servers/mdq/health_check.py`. The reason code it writes is defined by Plan row 36.

## Assumptions
- This module reports the level the process already has; it does not measure and does not read another process's configuration.
- `details` carries only non-sensitive state today, so the capacity reporting goes through the capability state and reason code, not through a measured value.

## Design decisions
- The level joins the readiness decision at the capability mapping, because this module is the mdq reporting point and the condition-to-state mapping is already here.
- A capacity-critical store must produce the degraded state with the capacity reason code, so the state and the code are written together; a condition that does not block readiness keeps reporting no reason code.
- No measured number is added to `details`: the existing rule that no path or count is carried stays, so only the level is reported.
- Correction on where the branch goes: `CAPABILITY_STATE_BY_CONDITION` (`scripts/mcp_servers/mdq/health_check.py:68-74`) maps a condition name to a state name only and carries no reason code, so a capacity branch cannot live in that dict. The branch belongs in `_corpus_capability()` (`:89-109`), which is the function that composes state and code together. The level-to-state mapping itself is taken from Plan row 37 (`capability_state_for_level()` in `scripts/mcp_servers/heath_response.py`), so one definition is read by both sides instead of a second local mapping.
- Correction on precedence between the two axes: a dependency failure already reports `unavailable` and keeps its availability reason code, and the observed condition decides the state; the capacity level can only raise an `ok` reading to `degraded` (AC-3, a capacity-critical store must not read as normally available) and adds its code as the reason. The store stays serviceable at critical because AC-4 keeps the safe reads available, so capacity alone never produces `unavailable`.
- Correction on where the level comes from: the procedure says to read it from the tracker for this process's store, but no plan row constructs a tracker for the mdq process — the only construction in the repository is `scripts/db/maintenance.py:746` — and this module's fan-out does not include `db.maintenance`. So the level arrives through an optional keyword-only `capacity` parameter defaulting to `None` on `_corpus_capability()` and `check_health()`, as in Plan rows 20, 21, 22, 27 and 29: without a supplied tracker the reported body is identical to what it is today, and wiring the tracker for this process is a separate work item.

## Alternatives considered
- Reporting the level as a `details` entry — rejected: `details` is non-sensitive state and a measured size would widen what the body exposes; the closed vocabularies are the contract surface.
- Deciding readiness here for the whole Agent — rejected: readiness for the Agent's own store is `scripts/agent/services/mcp_health.py` (Plan row 39), and each process reports only its own store.

## Implementation
### Target file
`scripts/mcp_servers/mdq/health_check.py`
### Procedure
- Add the capacity branch to the capability composition in `_corpus_capability()` so a critical level for `mdq.sqlite` produces the degraded state with the capacity reason code, reusing `capability_state_for_level()` from Plan row 37 rather than a local mapping.
- Read the level from the shared revalidation tracker for this process's store through an optional keyword-only `capacity` parameter (`RevalidationTracker | None = None`) on `_corpus_capability()` and `check_health()`, since no plan row constructs a tracker for the mdq process.
### Method
- Reuse `CapabilityState` and the contract constants; `_health_response()` already derives the reason list from the capability states, so no new aggregation is added.
- The store key is `MDQ_STORE_KEY` from `db.config`, the same key the admission guard in `scripts/mcp_servers/mdq/mdq_service.py` reads.
- A `None` capacity tracker assigns no level, so the existing condition mapping is unchanged for a process that has no tracker wired.
### Details
- Precedence inside the composition: a dependency failure keeps reporting `unavailable` with the availability code as it does today; otherwise the observed condition decides the state, and the capacity level can only raise an `ok` reading to `degraded`, contributing its code when it is critical.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_health_posture.py`
  - Procedure: add a case that a critical level for `mdq.sqlite` produces the degraded state with the capacity reason code, and that no measured value appears in `details`.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_mdq_health_posture.py` reports the new case passing.
  - Correction on the target's scope: this file is the bind-gate test (its docstring pins the Security Posture HTTP bind gate) and has no capability case today; the cases that pin the condition-to-state mapping live in `tests/mcp_servers/mdq/test_mdq_health.py` (`TestHealthReportsStateCodes`, `:114`) and the details-key enumeration is pinned there at `:135-143`. The new case is still added to the plan-named file because the plan's target table is frozen, and it asserts the mapping through `_corpus_capability()` with a supplied tracker rather than through the bind gate, which a capacity level cannot affect.

## Compatibility considerations
- This module is the health endpoint for the mdq server; the existing cases that pin the condition-to-state mapping must keep passing, since only the capacity branch is new.
- The readiness condition reported for other causes is unchanged.
- Verified against source: production fan-in is 1 (`scripts/mcp_servers/mdq/mdq_server.py`, `tools/scan_import_graph.py mcp_servers.mdq.health_check`). The module gained two imports, `shared.capacity_metrics` for the tracker type and the mapping from `mcp_servers.health_response`; both keep the import-layer contract (`mcp_servers` may import `shared`), and `lint-imports` reports 10 contracts kept.
- Verified against source: the existing pins pass unchanged — `tests/mcp_servers/mdq/test_mdq_health.py`, `test_mdq_health_endpoint.py` and `test_mdq_health_stale.py` report 38 passed together with this file's 7.
- Follow-up, outside the plan's target table: nothing constructs a tracker for the mdq process, so the capacity branch is inert until a caller supplies one. Wiring it means building the tracker from `db.config.build_capacity_thresholds()` and feeding it the measurement the Plan row 18 collector produces in this process; that is not a row in the plan's target table, so it is recorded here rather than implemented.

## Security considerations
- No new trust boundary; the body reports a level computed by the owning process. No path, count, or measured value is exposed.

## Rollback considerations
- Revert the commit; the reason code it writes is defined by Plan row 36 and must be reverted together.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_health_posture.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A capacity-critical `mdq.sqlite` is reported as degraded with the capacity reason code for the mdq process, and no capacity-critical store is reported as normally available (AC-3).

## Out of Scope
- The reason-code vocabulary, the level classification, the store measurement, and the Agent-side readiness decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | Capacity branch added to _corpus_capability() (the function that composes state and code), not to CAPABILITY_STATE_BY_CONDITION, which maps names only and carries no code. The level-to-state mapping is reused from Plan row 37 via capability_state_for_level(). The level arrives through an optional keyword-only capacity parameter on _corpus_capability() and check_health(), because no plan row constructs a tracker for the mdq process; the store key is the local MDQ_STORE_KEY = "mdq", the key CAPACITY_STORE_PATH_KEYS uses and the key the mdq admission guard reads. |
| 2 | Add or update tests per Validation plan (companion `tests/mcp_servers/mdq/test_mdq_health_posture.py`) | Completed | 2026-12-04 | 2026-12-04 | 4 cases added in the plan-named file: critical level reports degraded with the capacity code; no measured value reaches details; no tracker supplied keeps the body as it is today; a dependency failure keeps unavailable and its availability code. The plan-named file is the bind-gate test, so the cases assert the probe body through check_health() rather than the gate. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-04 | 2026-12-04 | tests/mcp_servers/mdq/test_mdq_health_posture.py reports 7 passed (3 existing, 4 new); the health tests in the same directory report 38 passed unchanged; ruff, mypy, check_test_taxonomy, generate_reference_table --check, check_module_size, lint-imports (10 kept) and the validation gates pass. Module 19074 B, production fan-in 1, fan-out 11 with shared.capacity_metrics added. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 2026-12-04 | — | documentation is Plan row 48; nothing to update in this row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007`, `AC-3`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/mcp_servers/mdq/health_check.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py`
