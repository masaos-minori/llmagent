## Goal
- Declare the typed `get_process_info` accessor on `LifecycleManagerProtocol`, read `termination_outcome` by attribute in `McpStatusService`, delete the `getattr` fallback, and delete the lossy dict accessor `get_process_snapshot` together with its delegations once no consumer remains.

## Priority
Medium

## Scope
- **In-Scope**: add `get_process_info` to the protocol; switch `scripts/agent/services/mcp_status.py` to it; migrate the tests that stub or call the dict accessor; delete `get_process_snapshot` from the protocol, `HttpServerLifecycleManager`, and both router classes, and the `asdict` import that becomes unused.
- **Out-of-Scope**: the redundant cast, the `cfg: Any` parameter and the uninterpreted probe in the same service module, `ProcessInfoSnapshot`'s field set (including making `termination_outcome` an enum), lifecycle state semantics, and the termination code paths.
- **Dependencies**: Sequencing-only: the other mcprev Plans edit `scripts/agent/services/mcp_status.py`; land one at a time. The startup-batch work on `McpServerStarter` internals and the startup-mode docs batch must not add protocol members in the same window. No blocking dependency.

## Background
`McpStatusService` reads the process snapshot with `getattr(lifecycle, "get_process_snapshot", None)` and then `snapshot.get("termination_outcome")`. `LifecycleManagerProtocol` declares the dict-returning `get_process_snapshot` but not the typed `get_process_info -> ProcessInfoSnapshot | None`, which all three implementations already define (`scripts/agent/http_lifecycle.py:232`, `scripts/agent/lifecycle_router.py:159,394`).

## Problem
`ctx.services_required.lifecycle` is typed as the protocol and is never `None`, so the `getattr` guard excludes a state the types already exclude. The dict form (`asdict` of the dataclass) turns the field into an untyped `Any` that reaches the user-visible `last_shutdown_result` column, so renaming the field would silently produce an empty cell. Verification against the tree found two corrections to the Issue: (1) the Issue says `tests/agent/commands/test_cmd_mcp.py:49,338,378` stub `get_transport_state`; in fact `:52`, `:341`, and `:381` stub `get_process_snapshot` (the dict accessor) on a `MagicMock` lifecycle, so switching the consumer makes `get_process_info()` return an auto-created mock and breaks the two retained-record row tests unless they are migrated to `ProcessInfoSnapshot` values; (2) `TestSnapshotLogicalIdentifier` in `tests/agent/test_http_lifecycle.py:536-565` and the retained-record test at `tests/agent/test_http_lifecycle_integration.py:1836-1842` read dict keys from the accessor, so deleting the accessor also needs those migrated to attribute access.

## Reason for Change
Makes the status row's three data sources typed and retires the only duplicate snapshot accessor whose sole production consumer is the guard being deleted.

## Implementation Intent
Add the typed accessor to the protocol (return type imported under `TYPE_CHECKING`, since `lifecycle_protocol.py` already has that block and `from __future__ import annotations`), switch the consumer, migrate every test off the dict accessor, then delete the dict accessor in one final step. The Issue's alternative of keeping both accessors is rejected: no consumer, manifest entry, or document names `get_process_snapshot`.

## Requirements
- `REQ-001`: Declare `get_process_info(self, server_key: str) -> ProcessInfoSnapshot | None` on `LifecycleManagerProtocol` with the return type under `TYPE_CHECKING`.
- `REQ-002`: In `McpStatusService`, replace the `getattr` fallback with `lifecycle.get_process_info(key)` and read `snapshot.termination_outcome`; keep `last_shutdown_result` a `str` normalized by `or ""`.
- `REQ-003`: Migrate the three `test_cmd_mcp.py` lifecycle stubs from `get_process_snapshot` dicts to `get_process_info` returning `ProcessInfoSnapshot`, keeping the rendered-row assertions unchanged.
- `REQ-004`: Migrate the remaining dict-accessor tests to `get_process_info` and attribute access, and delete the two accessor-delegation tests of `get_process_snapshot`.
- `REQ-005`: Delete `get_process_snapshot` from `HttpServerLifecycleManager`, `_ServerLifecycleRouter`, `_SubprocessLifecycleManager`, and the protocol, plus the unused `asdict` import; `rg -n "get_process_snapshot" scripts tests` returns no match.
- `REQ-006`: No behavior change in `/mcp status`: same `last_shutdown_result` string for the same `record.last_outcome`, `""` when there is no snapshot or outcome, and the retained-record operator-action row (REQ-009 AC-1 of the lifecycle work) is preserved.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/lifecycle_protocol.py` | Modify | Add `get_process_info` (return type under `TYPE_CHECKING`) and remove the `get_process_snapshot` declaration | REQ-001, REQ-005, REQ-006; AC-1, AC-4 | `scripts/agent/lifecycle_protocol.py:104-106` declares only the dict form; the `TYPE_CHECKING` block at `:23-24` exists; `scripts/agent/services/models.py` does not import this module (rg, no cycle) (checked in Step 3) | `tests/agent/test_agent_factory.py`, `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/services/mcp_status.py` | Modify | Replace the `getattr` dance with `lifecycle.get_process_info(key)` and attribute access | REQ-002, REQ-006; AC-1, AC-3 | `scripts/agent/services/mcp_status.py:173-183` holds the `getattr` and `snapshot.get(...)`; `:227` consumes `termination_outcome or ""` (checked in Step 3) | `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_agent_mcp_status.py` | Verified |
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Stub `get_process_info` with `ProcessInfoSnapshot` values instead of `get_process_snapshot` dicts | REQ-003, REQ-006; AC-2 | `tests/agent/commands/test_cmd_mcp.py:52,341,381` stub the dict accessor on a `MagicMock` lifecycle (checked in Step 2) | itself | Verified |
| `tests/agent/test_http_lifecycle.py` | Modify | Make `TestSnapshotLogicalIdentifier` read `get_process_info(...)` and `.stderr_log` | REQ-004; AC-2, AC-5 | `tests/agent/test_http_lifecycle.py:541` returns the dict and `:549,555,561` index `snap["stderr_log"]` (checked in Step 3) | itself | Verified |
| `tests/agent/test_http_lifecycle_integration.py` | Modify | Delete the two dict-accessor tests and move the retained-record dict assertion to `get_process_info` | REQ-004; AC-2, AC-5 | `tests/agent/test_http_lifecycle_integration.py:603-619` test the dict accessor; `:1836-1842` reads `snap["termination_outcome"]`, while `:622-640,1823-1827` already cover `get_process_info` (checked in Step 3) | itself | Verified |
| `tests/agent/test_lifecycle.py` | Modify | Delete the two `get_process_snapshot` delegation tests | REQ-004; AC-2, AC-5 | `tests/agent/test_lifecycle.py:1554-1561,1690-1695` test the dict delegations; `:1630-1646,1697-1702` already cover the typed delegations (checked in Step 3) | itself | Verified |
| `scripts/agent/http_lifecycle.py` | Modify | Delete `get_process_snapshot` and the `asdict` import | REQ-005; AC-4 | `scripts/agent/http_lifecycle.py:236-241` is the dict accessor and `:31` imports `asdict` used only at `:241`; `:248` uses `get_process_info`, not the dict (checked in Step 3) | `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_http_lifecycle.py` | Verified |
| `scripts/agent/lifecycle_router.py` | Modify | Delete the two `get_process_snapshot` delegations | REQ-005; AC-4 | `scripts/agent/lifecycle_router.py:143-145` and `:390-392` delegate to the dict accessor (checked in Step 3) | `tests/agent/test_lifecycle.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/models.py` | Declares `ProcessInfoSnapshot` (`:35-51`) and imports no lifecycle module, so a `TYPE_CHECKING` import in the protocol cannot cycle | REQ-001 |
| `scripts/agent/context.py` | Types `AppServices.lifecycle` as `LifecycleManagerProtocol` (`:357,381`) | REQ-002 |
| `scripts/agent/factory.py` | Constructs `_ServerLifecycleRouter` as the production `LifecycleManagerProtocol` | REQ-001 |
| `tests/agent/test_agent_factory.py` | Asserts the router classes conform to `LifecycleManagerProtocol` (`:454`), which mandatorily includes the new member | REQ-001 |
| `registry/manifests/agent_api.yaml` | Lists `LifecycleManagerProtocol` as a class only; no member rows, so no regeneration | REQ-001 |

## Acceptance Criteria
- AC-1: `rg -n "getattr\(lifecycle" scripts` and `rg -n "snapshot.get\(" scripts/agent/services/mcp_status.py` return no match, and `rg -n "def get_process_info" scripts/agent/lifecycle_protocol.py` matches (REQ-001, REQ-002).
- AC-2: no test references `get_process_snapshot`, and the three `test_cmd_mcp.py` stubs return `ProcessInfoSnapshot` values with the same field values as the former dicts (REQ-003, REQ-004).
- AC-3: `uv run mypy scripts/agent` passes with no new suppression and `rg -c "type: ignore" scripts/agent/services/mcp_status.py` reports no match (REQ-002, REQ-006).
- AC-4: `rg -n "get_process_snapshot" scripts tests registry docs` returns no match and `rg -n "asdict" scripts/agent/http_lifecycle.py` returns no match (REQ-005).
- AC-5: `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_integration.py tests/agent/commands/test_cmd_mcp.py` then `uv run pytest tests/agent` pass, the `PYTHONPATH=scripts uv run lint-imports` result stays at 10 kept / 0 broken, and `uv run python tools/check_module_size.py` stays ALL OK (REQ-004, REQ-006).

## Tests
- `tests/agent/commands/test_cmd_mcp.py`: the retained exit-unconfirmed row (`:341`) and signal-not-delivered row (`:381`) keep their rendered `last_shutdown_result` and operator-action assertions with `ProcessInfoSnapshot` stubs; the default stub (`:52`) returns `None` (REQ-003, REQ-006).
- `tests/agent/test_http_lifecycle.py` and `tests/agent/test_http_lifecycle_integration.py`: the logical-identifier and retained-record assertions read attributes of `get_process_info`; the existing typed tests at `:622-640,1823-1827` stay (REQ-004).
- `tests/agent/test_lifecycle.py`: the dict delegation tests are deleted; typed delegation tests `:1630,1697` stay (REQ-004).
- Static proof: in a scratch copy rename `ProcessInfoSnapshot.termination_outcome` and confirm mypy reports the error at `mcp_status.py` (REQ-002).

## Documentation Impact
N/A: `rg -n "get_process_snapshot|get_process_info" docs registry` matches nothing, and `docs/23_agent/agent_02_runtime-architecture.md` and the generated reference list `LifecycleManagerProtocol` as a class without member rows (REQ-001, REQ-005). `uv run python tools/generate_reference_table.py --check` confirms no drift.

## Assumptions
- Deleting the dict accessor is the chosen resolution: after the consumer switch it has no production caller, no manifest entry, and no document mention (rg over `scripts tests registry docs`).
- `HttpServerLifecycleManager` satisfies the protocol structurally and defines `get_process_info`, so adding the member breaks no implementation; the router classes already define it.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans was judged compatible in Step 8b: this Plan edits only the lifecycle snapshot lines, and the shared `typing` import line is untouched by it.
- `ProcessInfoSnapshot.termination_outcome` stays `str | None`; making it an enum is out of scope.
- Overlap on `scripts/agent/http_lifecycle.py` with the shared capability resolver Plan was judged compatible in Step 8b: this Plan deletes the dict snapshot accessor and the `asdict` import, that Plan replaces the `_resolve_required_capability` method and the catalog imports; the hunks are disjoint and whichever lands later re-reads the import block.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the maintainer wants a runtime rather than `TYPE_CHECKING` import of `ProcessInfoSnapshot` in the protocol | `TYPE_CHECKING` is already used for `ShutdownBudget` in the same file and models.py has no back-import | Implementer follows the existing `TYPE_CHECKING` pattern; revisit only if mypy or a runtime check demands it | False |
| UNK-02 | Whether the dict form was meant as a public serialization surface | No consumer, manifest entry, or document names it | Confirmed by the rg in AC-4; reinstate by asking the maintainer only if a consumer appears | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/lifecycle_protocol.py` | Modify | Medium | 2 | High (86% single author) | not applicable (rsynced) |
| `scripts/agent/services/mcp_status.py` | Modify | Medium | 7 | High (90% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_integration.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_lifecycle.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle.py` | Modify | Medium | 5 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/lifecycle_router.py` | Modify | Medium | 3 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: eight modification targets and a protocol member change.

Architecture: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD `ba0a25ccc`. The contracts are cross-package; `agent/lifecycle_protocol.py` gains only a `TYPE_CHECKING` import of `agent.services.models`, and `rg "lifecycle_protocol" scripts/agent/services` finds no back-import, so no cycle.

Dependency graph: `rg` over `scripts tests registry docs` found `get_process_snapshot` only at the four definitions, the one `getattr` consumer, and tests (three test files plus the `MagicMock` stubs). `get_process_info` is defined on `HttpServerLifecycleManager` (`http_lifecycle.py:232`), `_ServerLifecycleRouter` (`lifecycle_router.py:394`), and `_SubprocessLifecycleManager` (`lifecycle_router.py:159`), and used internally at `http_lifecycle.py:248`.

Consumer scan: the change removes a protocol member and three method definitions. Candidates from the `rg` pass are all target rows or reference rows; `tools/scan_change_consumers.py` is text-only and returned only import-line noise for these seeds, so it is not used as evidence beyond that.

Predictable fallout check: module size - every changed source file shrinks or grows by one declaration (`lifecycle_protocol.py` 4308 B, `http_lifecycle.py` 20733 B, `lifecycle_router.py` 17516 B, `mcp_status.py` 16133 B; gate limit 32768 B, `check_module_size.py` ALL OK). Skill size: no instruction file touched. Pinned counts: no test pins the protocol member count. Tool inventory: no `tools/*.py` change. Generated blocks: the generated reference lists the protocol as a class only.

Historical analysis (`fill_affected_areas.py`) supplies the churn and bus-factor columns; operational dependency inspection: no port, database, lock, or dependency change, so `ss` and `pip-audit` do not apply.

Validation quality baseline (HEAD `ba0a25ccc`, 2026-12-15): `radon cc -s` shows every accessor involved as A (1) except `HttpServerLifecycleManager.get_process_snapshot` A (2); `vulture --min-confidence 80` on the three lifecycle sources exit 0 with the targets scanned; `bandit -c pyproject.toml` reports only B404 (`subprocess` import) at `scripts/agent/lifecycle_protocol.py:14` and `scripts/agent/lifecycle_router.py:13`, pre-existing and out of scope, plus the pre-existing B110 in `mcp_status.py`. diff-cover: changed `scripts/` lines are one call replacement and deletions, covered by the migrated `test_cmd_mcp.py` rows; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Type the status read**
   - [ ] Add `get_process_info` to the protocol, drop the dict declaration (no implementation loses a method yet), and switch `McpStatusService` to the typed read; migrate the three lifecycle stubs in the status tests in the same step (REQ-001, REQ-002, REQ-003, REQ-006; `scripts/agent/lifecycle_protocol.py`, `scripts/agent/services/mcp_status.py`, `tests/agent/commands/test_cmd_mcp.py`)
2. **Phase 2: Migrate the remaining tests**
   - [ ] Move the logical-identifier and retained-record tests to `get_process_info` and delete the dict-accessor tests and delegation tests (REQ-004; `tests/agent/test_http_lifecycle.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_lifecycle.py`)
3. **Phase 3: Delete the dict accessor**
   - [ ] Delete `get_process_snapshot` and the `asdict` import from the manager, and the two delegations from the router (REQ-005; `scripts/agent/http_lifecycle.py`, `scripts/agent/lifecycle_router.py`)
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-006; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/`, `scripts/agent/services/` | Unit | `uv run pytest tests/agent/commands/test_cmd_mcp.py tests/agent/services/test_agent_mcp_status.py` | Pass with migrated stubs |
| `scripts/agent/http_lifecycle.py`, `scripts/agent/lifecycle_router.py` | Unit and integration | `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_integration.py` | Pass; no `get_process_snapshot` reference |
| `scripts/agent/` | Static | `uv run mypy scripts/agent`; `uv run ruff check scripts/agent tests/agent` | No new error or suppression |
| `scripts/agent/` | Contract | `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check` | 10 kept, 0 broken; ALL OK; no drift |
| `scripts/agent/` | Full suite | `uv run pytest tests/agent` | Pass |
| `scripts/agent/` | Diff coverage | `rules/toolchain.md` section 7 sequence | At or above 90% |

## Risks
- **Risk**: a `MagicMock` lifecycle returns an auto-created mock from `get_process_info` and corrupts a status row in an unmigrated test → **Mitigation**: Phase 1 migrates all three `test_cmd_mcp.py` stubs, including the default `None` at `:52`, before the consumer lands.
- **Risk**: a hand-written fake or third implementation of the protocol lacks `get_process_info` → **Mitigation**: `rg -n "LifecycleManagerProtocol" scripts tests` shows only the router classes and a conformance test; all define the method.
- **Risk**: the new `TYPE_CHECKING` import hides a real cycle → **Mitigation**: `agent/services/models.py` does not import the protocol module (rg), and mypy and `lint-imports` run in Phase 4.
- **Risk**: deleting the accessor before the tests move breaks collection → **Mitigation**: the deletion is the last code phase, after Phase 2 removes every reference.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: protocol member, typed status read, status-test stubs (rows 1-3) | Completed | — | — | phase complete across procedures 01 and 02: protocol member switched, typed status read with attribute access, three stubs migrated to ProcessInfoSnapshot values; validation green per both procedures. |
| 2 | Phase 2: migrate remaining tests off the dict accessor (rows 4-6) | Completed | — | 20261215-160423 |  |
| 3 | Phase 3: delete `get_process_snapshot` and the `asdict` import (rows 7-8) | Completed | — | 20261215-160653 |  |
| 4 | Phase 4: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision cycle verification: the REQ-005 completion scan, rg get_process_snapshot over scripts tests registry docs, returns no match at HEAD after rows 1-8. The generated artifacts are unchanged, generate_reference_table --check reports no drift, and registry/docs had no reference to the dict accessor before the cycle, so no document update was needed. Full filtered suite confirmation runs were green for every procedure, the last one 19,754 passed and 1 skipped with no flaky occurrence. Deployment was not executed in this cycle: the scripts/ changes are committed for the next deploy sync, which is the user's decision per the hand-off convention. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-101148_01_scripts_agent_lifecycle_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-101148_02_scripts_agent_services_mcp_status.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-101148_06_tests_agent_test_lifecycle.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-101148_07_scripts_agent_http_lifecycle.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-101148_08_scripts_agent_lifecycle_router.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-141008_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-095035
- **Evidence revision**: ba0a25ccc213df3d83b6a88eb6862cbd8de5703d
- **Related target files**: `scripts/agent/lifecycle_protocol.py`, `scripts/agent/services/mcp_status.py`, `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/test_http_lifecycle.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_lifecycle.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/lifecycle_router.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; the protocol declares only the dict form (Step 3) | `scripts/agent/lifecycle_protocol.py` | 1 | AC-1, AC-4 | `tests/agent/test_agent_factory.py`, `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-005 | Issue Implementation Intent (resolve the dict accessor's fate) | `scripts/agent/lifecycle_protocol.py` | 1 | AC-1, AC-4 | `tests/agent/test_agent_factory.py`, `tests/agent/test_lifecycle.py` | Derived from confirmed evidence |
| REQ-006 | Issue Constraints | `scripts/agent/lifecycle_protocol.py` | 1 | AC-1, AC-4 | `tests/agent/test_agent_factory.py`, `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-002 | Issue Required Changes; `mcp_status.py:173-183,227` | `scripts/agent/services/mcp_status.py` | 1 | AC-1, AC-3 | `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-006 | Issue Constraints | `scripts/agent/services/mcp_status.py` | 1 | AC-1, AC-3 | `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_agent_mcp_status.py` | Explicit in issue |
| REQ-003 | Step 2 correction: the Issue named the wrong stubbed method and lines | `tests/agent/commands/test_cmd_mcp.py` | 1 | AC-2 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-006 | Issue Constraints | `tests/agent/commands/test_cmd_mcp.py` | 1 | AC-2 | `tests/agent/commands/test_cmd_mcp.py` | Explicit in issue |
| REQ-004 | Issue Required Changes; Step 3 found the callers in three more test files | `tests/agent/test_http_lifecycle.py` | 2 | AC-2, AC-5 | `tests/agent/test_http_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; Step 3 found the callers in three more test files | `tests/agent/test_http_lifecycle_integration.py` | 2 | AC-2, AC-5 | `tests/agent/test_http_lifecycle_integration.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; Step 3 found the callers in three more test files | `tests/agent/test_lifecycle.py` | 2 | AC-2, AC-5 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-005 | Issue Implementation Intent (resolve the dict accessor's fate) | `scripts/agent/http_lifecycle.py` | 3 | AC-4 | `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_http_lifecycle.py` | Derived from confirmed evidence |
| REQ-005 | Issue Implementation Intent (resolve the dict accessor's fate) | `scripts/agent/lifecycle_router.py` | 3 | AC-4 | `tests/agent/test_lifecycle.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-101148 -->
