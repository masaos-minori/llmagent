## Goal
- Replace the two identical `_resolve_required_capability` methods in `McpServerStarter` and `HttpServerLifecycleManager` with one `shared.tool_catalog` helper that owns the single `(OSError, tomllib.TOMLDecodeError)` fallback and keeps each caller's distinct warning prefix.

## Priority
Medium

## Scope
- **In-Scope**: add `required_capability_or_none` to `scripts/shared/tool_catalog.py`; call it from `scripts/agent/startup_mcp_starter.py` and `scripts/agent/http_lifecycle.py`; delete both private methods and the imports they leave unused; re-point and extend the tests.
- **Out-of-Scope**: the third copy of the same fallback in `scripts/agent/services/mcp_health.py` (`_load_catalog_for_gates`), the `_interruptible_sleep` consolidation, caching of the catalog, `HealthChecker` semantics, the D-6 legacy `ready` fallback, tool-discovery fail-closed enforcement (REQ-005), and `/reload` handling.
- **Dependencies**: Sequencing-only: the interruptible-sleep consolidation and the lifecycle-snapshot Plan also edit `scripts/agent/startup_mcp_starter.py` and `scripts/agent/http_lifecycle.py`; land one at a time. The startup-batch work inside `startup_mcp_starter.py` must not introduce a helper of the same name. No blocking dependency.

## Background
`McpServerStarter._resolve_required_capability` (`scripts/agent/startup_mcp_starter.py:229-246`) and `HttpServerLifecycleManager._resolve_required_capability` (`scripts/agent/http_lifecycle.py:352-367`) both call `load_tool_catalog()`, catch `(OSError, tomllib.TOMLDecodeError)`, warn, return `None`, else `required_capability_for(catalog, server_key)`; only the log prefix differs (`Post-startup health check` vs `Lifecycle`).

## Problem
One fail-open rule is implemented twice, so the caught-exception tuple can drift. Verification against the tree found three corrections to the Issue. (1) The Issue's proposed `logger: logging.Logger` parameter does not fit: the starter's `logger` is `shared.logger.Logger`, a wrapper that is not a `logging.Logger` subclass (it delegates through `__getattr__`), and `scripts/shared/tool_catalog.py` documents that it performs no logging, so the helper takes the caller's `warn` callable instead. (2) The same fallback exists a third time at `scripts/agent/services/mcp_health.py:257-268` (`_load_catalog_for_gates`, which returns the catalog and logs without a server key), so the duplication is three-fold; this Plan keeps it out of scope because the Issue scopes two methods and its helper returns a capability, and records it for a follow-up. (3) The tests patch `load_tool_catalog` on the caller modules (`tests/agent/test_http_lifecycle_health_check.py:647,651,657` and `tests/agent/test_startup_mcp_starter.py:122-123`), so once the lookup moves into the shared module those patches must target `shared.tool_catalog.load_tool_catalog`, and the three direct calls to the deleted method (`:648,652,659`) must move to the helper's tests.

## Reason for Change
Removes the drift risk named in the Issue with the smallest change that keeps the `shared` leaf contract.

## Implementation Intent
Add `required_capability_or_none(server_key, *, warn, context, config_dir=None) -> str | None` beside `load_tool_catalog` and `required_capability_for`. On `OSError` or `tomllib.TOMLDecodeError` it calls `warn("%s: tool catalog unavailable for %r: %s", context, server_key, exc)` and returns `None`, so the emitted text is identical to today's. Each caller passes `logger.warning` and its context and keeps its D-6 / REQ-005 reasoning as a comment. No caching, no semantic change.

## Requirements
- `REQ-001`: Add `required_capability_or_none` to `scripts/shared/tool_catalog.py` with one `except (OSError, tomllib.TOMLDecodeError)`, emitting through a caller-supplied `warn` callable and importing nothing from `agent`, `mcp_servers`, `rag`, or `db`.
- `REQ-002`: `HttpServerLifecycleManager` calls the helper with `context="Lifecycle"`, passes the value to the health poll unchanged, and `_resolve_required_capability`, `tomllib`, `load_tool_catalog`, and `required_capability_for` imports are removed where unused.
- `REQ-003`: `McpServerStarter._readiness_failure` calls the helper with `context="Post-startup health check"`, and its `_resolve_required_capability`, `tomllib`, and catalog imports are removed where unused.
- `REQ-004`: The D-6 fallback is unchanged: an unreadable catalog resolves to `None` with the same warning text, never an exception, and the catalog is still read once per call (no caching).
- `REQ-005`: Tests assert the helper's behavior (value, absent entry, unreadable catalog with warning) in `tests/shared/test_tool_catalog.py`, re-point the existing patches to `shared.tool_catalog`, keep the poll-receives-the-capability assertion, and add a starter-side fallback test.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/tool_catalog.py` | Modify | Add `required_capability_or_none` and its `Callable`/`tomllib` use; keep the module free of logging and agent imports | REQ-001, REQ-004; AC-1, AC-2 | `scripts/shared/tool_catalog.py:1-58` holds `load_tool_catalog` (raises `OSError`/`TOMLDecodeError`) and `required_capability_for`; the docstring states it performs no logging (checked in Step 3) | `tests/shared/test_tool_catalog.py` | Verified |
| `tests/shared/test_tool_catalog.py` | Modify | Add helper tests: catalog value, absent entry, unreadable catalog and invalid TOML each return `None` and call `warn` once with the expected message | REQ-001, REQ-004, REQ-005; AC-2, AC-4 | `tests/shared/test_tool_catalog.py:21-39` already tests `load_tool_catalog` with `tmp_path` catalogs (checked in Step 3) | itself | Verified |
| `scripts/agent/http_lifecycle.py` | Modify | Replace the method with a call to the helper at the poll setup and remove the unused imports | REQ-002, REQ-004; AC-1, AC-3 | `scripts/agent/http_lifecycle.py:349,352-367` is the call and the method; `:29` imports `tomllib`, `:36` the catalog functions, used only there (checked in Step 3) | `tests/agent/test_http_lifecycle_health_check.py` | Verified |
| `tests/agent/test_http_lifecycle_health_check.py` | Modify | Re-point the three patches to `shared.tool_catalog`, replace the three direct method calls with the surviving poll path, and patch the helper at `:563` | REQ-002, REQ-005; AC-3, AC-4 | `tests/agent/test_http_lifecycle_health_check.py:563,647-660` patch and call `_resolve_required_capability` and `hl_module.load_tool_catalog` (checked in Step 2) | itself | Verified |
| `scripts/agent/startup_mcp_starter.py` | Modify | Replace the method with a call to the helper in `_readiness_failure` and remove the unused imports | REQ-003, REQ-004; AC-1, AC-3 | `scripts/agent/startup_mcp_starter.py:223,229-246` is the call and the method; `:15` imports `tomllib`, `:26` the catalog functions, used only there (checked in Step 3) | `tests/agent/test_startup_mcp_starter.py` | Verified |
| `tests/agent/test_startup_mcp_starter.py` | Modify | Re-point the catalog patch at `:122-123` to `shared.tool_catalog` and add a fallback test: unreadable catalog logs the warning and readiness proceeds through the legacy `ready` field | REQ-003, REQ-005; AC-3, AC-4 | `tests/agent/test_startup_mcp_starter.py:113-135` patches `starter_module.load_tool_catalog`; no test covers the starter's fallback (rg `tool catalog unavailable` finds only `test_http_lifecycle_health_check.py:660`) (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/mcp_health.py` | Holds the third copy (`_load_catalog_for_gates`, `:257-268`) that stays out of scope and keeps its own `load_tool_catalog` import and tests | REQ-001 |
| `scripts/shared/logger.py` | Shows `Logger` is a wrapper with `__getattr__` delegation, which is why the helper takes a `warn` callable | REQ-001 |
| `scripts/agent/http_lifecycle_health_checker.py` | `HealthChecker.is_ready(report, required)` consumes the resolved value and must not read the catalog (REQ-005 of the readiness work) | REQ-002 |
| `tests/agent/test_mcp_health_posture.py` | Patches `agent.services.mcp_health.load_tool_catalog`; unaffected because the third copy is untouched | REQ-004 |
| `.importlinter` | The `shared` leaf contract the helper must keep (no import from `agent`, `mcp_servers`, `rag`, `db`) | REQ-001 |

## Acceptance Criteria
- AC-1: `rg -n "_resolve_required_capability" scripts tests` returns no match, and `rg -n "TOMLDecodeError" scripts/agent/startup_mcp_starter.py scripts/agent/http_lifecycle.py` returns no match (REQ-001, REQ-002, REQ-003).
- AC-2: exactly one handler of `load_tool_catalog()` for the required-capability path exists, in `scripts/shared/tool_catalog.py`, and that module still imports nothing from `agent`, `mcp_servers`, `rag`, or `db` (REQ-001).
- AC-3: the two warning texts are unchanged: `Post-startup health check: tool catalog unavailable for 'srv': ...` and `Lifecycle: tool catalog unavailable for 'srv': ...` (REQ-002, REQ-003, REQ-004).
- AC-4: `uv run pytest tests/shared/test_tool_catalog.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_startup_mcp_starter.py` then `uv run pytest tests/agent tests/shared` pass (REQ-005).
- AC-5: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept / 0 broken; `uv run mypy scripts/agent scripts/shared`, `uv run ruff check scripts tests`, `uv run python tools/check_module_size.py`, and `uv run python tools/generate_reference_table.py --check` pass (REQ-001..REQ-003).

## Tests
- `tests/shared/test_tool_catalog.py`: new tests for the helper with a `tmp_path` catalog (value returned), a server without an entry (`None`, no warning), a missing file and an invalid TOML file (`None` and `warn` called once with the `%s: tool catalog unavailable for %r: %s` format) (REQ-001, REQ-004, REQ-005).
- `tests/agent/test_http_lifecycle_health_check.py`: the poll-receives-the-capability test patches the helper by name on `hl_module`; the unreadable-catalog test patches `shared.tool_catalog.load_tool_catalog` and asserts `Lifecycle: tool catalog unavailable` in `caplog` through the poll-setup path (REQ-002, REQ-005).
- `tests/agent/test_startup_mcp_starter.py`: existing capability-proof test re-pointed; new test proves an unreadable catalog logs `Post-startup health check: tool catalog unavailable` and readiness falls back to the legacy `ready` field (REQ-003, REQ-005).

## Documentation Impact
N/A: `rg -n "load_tool_catalog|required_capability_for" docs registry` finds only the ADR prose that the Agent reads the catalog through `scripts/shared/tool_catalog.py`, which stays true; no document names the private methods and the manifest lists no member of this module (REQ-001). `uv run python tools/generate_reference_table.py --check` confirms no drift.

## Assumptions
- The helper takes `warn: Callable[..., None]` so `scripts/shared/tool_catalog.py` still performs no logging itself and the starter's `shared.logger.Logger` (typed `Any` through `__getattr__`) and the lifecycle manager's `logging.Logger` both fit.
- The `%(funcName)s` field of the log record will name the helper instead of the deleted method; no test or document pins it, and the message text is unchanged.
- Overlap on `scripts/agent/http_lifecycle.py` with the lifecycle-snapshot Plan and on `scripts/agent/startup_mcp_starter.py` with the sleep Plan was judged compatible in Step 8b: each edits different functions and imports, and whichever lands later re-reads the import block.
- Re-reading the catalog per probe attempt in `_readiness_failure` is preserved; adding caching would change `/reload` visibility and is not part of this Plan.
- Overlap on `scripts/agent/startup_mcp_starter.py` and `tests/agent/test_http_lifecycle_health_check.py` with the shared interruptible sleep Plan was judged compatible in Step 8b: that Plan touches the stagger sleep and the clock-advancing fake, this Plan touches the capability resolver and the catalog-patch tests; the hunks are disjoint.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the third copy in `scripts/agent/services/mcp_health.py` should adopt the helper | The Issue scopes two methods; the third returns the catalog and logs without a server key | Maintainer decides; if wanted, file a follow-up Issue after this Plan lands | False |
| UNK-02 | Whether re-reading the catalog on every probe retry is intended | No comment states the intent | Left unchanged; revisit in a separate Issue with a `/reload` visibility check | False |
| UNK-03 | Whether operators rely on the `funcName` of the warning record | No test or document pins it | Accepted as a harmless change; noted in Assumptions | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/tool_catalog.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_tool_catalog.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle.py` | Modify | Medium | 5 | High (97% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_health_check.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_mcp_starter.py` | Modify | Medium | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_starter.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: six modification targets, a new public function in a `shared` module, and the removal of two private methods.

Architecture: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD `ba0a25ccc`; the `shared` leaf contract is respected because the helper imports only stdlib and existing `shared` names. Both callers already import `shared.tool_catalog`, so no new edge is created.

Dependency graph: `rg` over `scripts tests docs registry` shows `load_tool_catalog` consumers at `agent/services/mcp_health.py` (third copy, out of scope), `agent/services/mcp_tool_discovery.py` (fail-closed enforcement, untouched), `startup_mcp_starter.py`, and `http_lifecycle.py`; the private methods are referenced only by the three direct tests and one patch in `test_http_lifecycle_health_check.py`.

Consumer scan (new public function, two private removals): every candidate is a target row or a reference row; `tools/scan_change_consumers.py` is text-only and was not needed beyond the `rg` pass.

Predictable fallout check: module size - `scripts/shared/tool_catalog.py` 2149 B, `startup_mcp_starter.py` 11205 B, `http_lifecycle.py` 20733 B, all far under the 32768 B gate; skill size: no instruction file touched; pinned counts: none; tool inventory: no `tools/*.py` change; generated blocks: the helper is not a manifest entry (rg over `registry` found no `tool_catalog` member row).

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, database, lock, or dependency change, so `ss` and `pip-audit` do not apply.

Validation quality baseline (HEAD `ba0a25ccc`, 2026-12-15): `radon cc -s` `_readiness_failure` A (4), `_resolve_required_capability` A (2); `vulture --min-confidence 80` on the three source targets exit 0 with the targets scanned; `bandit -c pyproject.toml` reports only the pre-existing B404 (`subprocess` import) at `scripts/agent/startup_mcp_starter.py:13`. diff-cover: changed `scripts/` lines are the new helper (covered by the new shared tests) and two call replacements (covered by the re-pointed caller tests); the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Add the shared helper**
   - [ ] Add `required_capability_or_none` and its tests; nothing else changes yet (REQ-001, REQ-004, REQ-005; `scripts/shared/tool_catalog.py`, `tests/shared/test_tool_catalog.py`)
2. **Phase 2: Migrate the lifecycle manager**
   - [ ] Call the helper from the poll setup, delete the method and the unused imports, and re-point the lifecycle tests in the same step (REQ-002, REQ-004, REQ-005; `scripts/agent/http_lifecycle.py`, `tests/agent/test_http_lifecycle_health_check.py`)
3. **Phase 3: Migrate the starter**
   - [ ] Call the helper from `_readiness_failure`, delete the method and the unused imports, re-point the starter test, and add the fallback test (REQ-003, REQ-004, REQ-005; `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`)
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-004; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/tool_catalog.py` | Unit | `uv run pytest tests/shared/test_tool_catalog.py` | New helper tests pass |
| `scripts/agent/http_lifecycle.py` | Unit | `uv run pytest tests/agent/test_http_lifecycle_health_check.py` | Pass with re-pointed patches |
| `scripts/agent/startup_mcp_starter.py` | Unit | `uv run pytest tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py` | Pass, including the new fallback test |
| `scripts/` | Static | `uv run mypy scripts/agent scripts/shared`; `uv run ruff check scripts tests` | No new error; no unused import |
| `scripts/shared/` | Contract | `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check` | 10 kept, 0 broken; ALL OK; no drift |
| `scripts/agent/`, `scripts/shared/` | Suite and coverage | `uv run pytest tests/agent tests/shared`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: a test still patches `hl_module.load_tool_catalog` or `starter_module.load_tool_catalog` after the import is removed and fails with `AttributeError` → **Mitigation**: the re-pointing is in the same phase as the import removal, and the rg in AC-1 finds leftovers.
- **Risk**: the `warn` callable is the starter's `Logger`-wrapped `warning`, which could behave differently from `logging.Logger.warning` → **Mitigation**: `Logger.__getattr__` delegates to the stdlib logger; the new starter test asserts the emitted message.
- **Risk**: the shared module's docstring promise of no logging is read as broken → **Mitigation**: the helper only calls a caller-supplied callable and the docstring is updated to say so.
- **Risk**: the third copy diverges from the helper later → **Mitigation**: recorded as UNK-01 for a follow-up Issue rather than silently widening scope.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: add the shared helper and its tests (rows 1-2) | Completed | — | 20261215-183847 |  |
| 2 | Phase 2: migrate `HttpServerLifecycleManager` and its tests (rows 3-4) | Completed | — | 20261215-183847 |  |
| 3 | Phase 3: migrate `McpServerStarter` and its tests (rows 5-6) | Completed | — | 20261215-183847 |  |
| 4 | Phase 4: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-101430_01_scripts_shared_tool_catalog.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-101430_03_scripts_agent_http_lifecycle.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-101430_05_scripts_agent_startup_mcp_starter.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-141004_mcprev004_share-capability-resolver.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-095439
- **Evidence revision**: ba0a25ccc213df3d83b6a88eb6862cbd8de5703d
- **Related target files**: `scripts/shared/tool_catalog.py`, `tests/shared/test_tool_catalog.py`, `scripts/agent/http_lifecycle.py`, `tests/agent/test_http_lifecycle_health_check.py`, `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; Step 2: `shared.logger.Logger` is not a `logging.Logger` | `scripts/shared/tool_catalog.py` | 1 | AC-1, AC-2 | `tests/shared/test_tool_catalog.py` | Derived from confirmed evidence |
| REQ-004 | Issue Constraints | `scripts/shared/tool_catalog.py` | 1 | AC-1, AC-2 | `tests/shared/test_tool_catalog.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent; Step 2: `shared.logger.Logger` is not a `logging.Logger` | `tests/shared/test_tool_catalog.py` | 1 | AC-2, AC-4 | `tests/shared/test_tool_catalog.py` | Derived from confirmed evidence |
| REQ-004 | Issue Constraints | `tests/shared/test_tool_catalog.py` | 1 | AC-2, AC-4 | `tests/shared/test_tool_catalog.py` | Explicit in issue |
| REQ-005 | Issue Testing Expectations; Step 2 found the patch targets on both caller modules | `tests/shared/test_tool_catalog.py` | 1 | AC-2, AC-4 | `tests/shared/test_tool_catalog.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; `http_lifecycle.py:349-367` | `scripts/agent/http_lifecycle.py` | 2 | AC-1, AC-3 | `tests/agent/test_http_lifecycle_health_check.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/agent/http_lifecycle.py` | 2 | AC-1, AC-3 | `tests/agent/test_http_lifecycle_health_check.py` | Explicit in issue |
| REQ-002 | Issue Required Changes; `http_lifecycle.py:349-367` | `tests/agent/test_http_lifecycle_health_check.py` | 2 | AC-3, AC-4 | `tests/agent/test_http_lifecycle_health_check.py` | Confirmed by repository evidence |
| REQ-005 | Issue Testing Expectations; Step 2 found the patch targets on both caller modules | `tests/agent/test_http_lifecycle_health_check.py` | 2 | AC-3, AC-4 | `tests/agent/test_http_lifecycle_health_check.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes; `startup_mcp_starter.py:223-246` | `scripts/agent/startup_mcp_starter.py` | 3 | AC-1, AC-3 | `tests/agent/test_startup_mcp_starter.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/agent/startup_mcp_starter.py` | 3 | AC-1, AC-3 | `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-003 | Issue Required Changes; `startup_mcp_starter.py:223-246` | `tests/agent/test_startup_mcp_starter.py` | 3 | AC-3, AC-4 | `tests/agent/test_startup_mcp_starter.py` | Confirmed by repository evidence |
| REQ-005 | Issue Testing Expectations; Step 2 found the patch targets on both caller modules | `tests/agent/test_startup_mcp_starter.py` | 3 | AC-3, AC-4 | `tests/agent/test_startup_mcp_starter.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-101430 -->
