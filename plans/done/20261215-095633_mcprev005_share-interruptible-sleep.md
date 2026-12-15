## Goal
- Keep one shutdown-aware sleep helper in `scripts/agent/shared/retry_helper.py` (renamed public `interruptible_sleep(shutdown_event, delay)`) and delete the two byte-identical copies in the health checker and the MCP starter.

## Priority
Medium

## Scope
- **In-Scope**: rename and document the surviving helper; delete `_interruptible_poll_sleep` and `McpServerStarter._interruptible_sleep`; migrate both call sites to the surviving argument order; re-point the one test patch and the stale docstring references; add direct behavior tests for the helper.
- **Out-of-Scope**: the capability-resolver consolidation in the same two files, `retry_once_with_delay` semantics and its pre-sleep `is_set()` check, the other `asyncio.wait(FIRST_COMPLETED)` races in `startup.py`, `repl_input_loop.py`, `rag/ingestion/orchestrator.py`, and `eventbus/subscribe_route.py`, and any switch to `asyncio.wait_for`.
- **Dependencies**: Sequencing-only: the capability-resolver Plan also edits `scripts/agent/startup_mcp_starter.py` and the lifecycle-snapshot Plan edits `scripts/agent/http_lifecycle.py` (not this Plan's files); land one at a time. The startup-batch work inside `startup_mcp_starter.py` must not add a second sleep helper. No blocking dependency.

## Background
Three copies of the race `asyncio.wait({sleep, shutdown.wait()}, FIRST_COMPLETED)` exist: `agent/shared/retry_helper.py::_interruptible_sleep(shutdown_event, delay)` (`:84-101`), `agent/http_lifecycle_health_checker.py::_interruptible_poll_sleep(delay, shutdown_event)` (`:49-69`), and `McpServerStarter._interruptible_sleep(self, delay)` (`scripts/agent/startup_mcp_starter.py:248`). The first two take the same arguments in opposite orders.

## Problem
A change to the shutdown rule must be applied in three modules, and the swapped argument order is a silent mis-call hazard. Verification against the tree found corrections to the Issue: (1) the health-check test fake at `tests/agent/test_http_lifecycle_health_check.py:731-734` is `async def _advance(delay, shutdown_event)` and is patched over `hc_module._interruptible_poll_sleep` at `:740`, so after migration both the patch name and the fake's parameter order must change or the fake receives `shutdown_event` as `delay`; (2) the module docstring of `scripts/agent/http_lifecycle_health_checker.py:11` names `_interruptible_poll_sleep` and goes stale; (3) `tests/agent/test_startup_mcp_lifecycle.py:198,507` name the starter method in docstrings; (4) there are exactly three copies (`rg -n "_interruptible" scripts` finds no fourth, and no test patches the retry helper's or the starter's copy); (5) the Issue's open question about the pre-sleep `is_set()` check is settled by the code: with an already-set event, `shutdown_event.wait()` completes on the first loop turn, so `asyncio.wait` returns before the sleep elapses and the helper returns `True` at once, i.e. the other two sites already notice a set event without a sleep, and the short-circuit in `retry_once_with_delay` differs only in raising before any task is created.

## Reason for Change
One implementation of the shutdown-aware sleep, with one documented argument order, in the module the starter already depends on.

## Implementation Intent
Rename `_interruptible_sleep` to `interruptible_sleep` in `retry_helper.py` (three modules import it, so the underscore would mislead), merge in the health checker's fuller docstring, and keep the `(shutdown_event, delay)` order. Call it from both sites with keyword arguments (`shutdown_event=`, `delay=`) so the order cannot be swapped silently. No behavior change: both tasks are still cancelled, no polling is added.

## Requirements
- `REQ-001`: Rename the surviving helper to `interruptible_sleep(shutdown_event, delay)` in `scripts/agent/shared/retry_helper.py`, update its own call in `retry_once_with_delay`, and keep the "no `shutdown_event` configured" clause in its docstring.
- `REQ-002`: Delete `_interruptible_poll_sleep`, call `interruptible_sleep(shutdown_event=..., delay=...)` at the poll loop, and update the module docstring that names it.
- `REQ-003`: Delete `McpServerStarter._interruptible_sleep` and call the shared helper with `shutdown_event=self._shutdown_event` at the stagger path.
- `REQ-004`: Keep cancellation and timing identical: both pending tasks are cancelled, `True` means shutdown fired first, no added sleep or poll interval.
- `REQ-005`: Tests: direct behavior tests for the helper (event unset-with-timeout, set before the call, set mid-delay, `None` event, no pending task left), the health-check patch re-pointed with the fake's parameter order fixed, and the two docstrings corrected.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Modify | Rename to public `interruptible_sleep`, update the in-module call, keep the explicit docstring | REQ-001, REQ-004; AC-1, AC-3 | `scripts/agent/shared/retry_helper.py:57` calls and `:84-101` defines the private helper; the module's only manifest entry is `retry_once_with_delay` (checked in Step 3). Corrected during execution: the rename makes the symbol public, so `registry/manifests/agent_api.yaml` gained an entry for `interruptible_sleep` | `tests/agent/test_retry_helper.py` | Verified |
| `tests/agent/test_retry_helper.py` | Modify | Add direct tests of `interruptible_sleep`: set before the call, set mid-delay, `None` event, full delay elapsed, and no pending task | REQ-001, REQ-004, REQ-005; AC-3, AC-4 | `tests/agent/test_retry_helper.py` imports only `retry_once_with_delay`; `rg -n "_interruptible" tests` finds no direct helper test (checked in Step 2) | itself | Verified |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify | Delete `_interruptible_poll_sleep`, call the shared helper by keyword at the poll loop, and fix the module docstring | REQ-002, REQ-004; AC-1, AC-2 | `scripts/agent/http_lifecycle_health_checker.py:11` (docstring), `:49-69` (copy), `:223` (call) (checked in Step 3) | `tests/agent/test_http_lifecycle_health_check.py` | Verified |
| `tests/agent/test_http_lifecycle_health_check.py` | Modify | Patch `hc_module.interruptible_sleep` and fix the fake `_advance` to the `(shutdown_event, delay)` order | REQ-005; AC-4 | `tests/agent/test_http_lifecycle_health_check.py:731-740` defines `_advance(delay, shutdown_event)` and patches `_interruptible_poll_sleep` (checked in Step 2) | itself | Verified |
| `scripts/agent/startup_mcp_starter.py` | Modify | Delete the method and call the shared helper at the stagger path | REQ-003, REQ-004; AC-1, AC-2 | `scripts/agent/startup_mcp_starter.py:89` calls and `:248-263` defines the method; `:33` already imports from `agent.shared.retry_helper` (checked in Step 3) | `tests/agent/test_startup_mcp_lifecycle.py` | Verified |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify | Correct the two docstrings that name the deleted method | REQ-005; AC-2 | `tests/agent/test_startup_mcp_lifecycle.py:198,507` name `_interruptible_sleep()` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/shared/__init__.py` | States that `agent/shared/` must not import from `agent/commands`, `agent/services`, `agent/memory`, or `agent/repl`; the helper must stay free of those | REQ-001 |
| `scripts/agent/shared/exceptions.py` | `StartupInterrupted` is raised by the retry path that uses the helper | REQ-001 |
| `registry/manifests/agent_api.yaml` | Lists only `retry_once_with_delay` for `retry_helper.py`; no manifest change is required for the renamed helper. Corrected during execution: the public rename does require an entry, and one was added | REQ-001 |

## Acceptance Criteria
- AC-1: `rg -n "return_when=asyncio.FIRST_COMPLETED" scripts/agent/http_lifecycle_health_checker.py scripts/agent/startup_mcp_starter.py` returns no match, `rg -n "def _interruptible_poll_sleep|def _interruptible_sleep" scripts` returns no match, and `rg -n "def interruptible_sleep" scripts` returns exactly the retry helper (REQ-001, REQ-002, REQ-003).
- AC-2: no stale reference remains: `rg -n "_interruptible" scripts tests` returns no match (REQ-002, REQ-003, REQ-005).
- AC-3: the helper is cancelled-clean: after it returns, no task from the race is pending, and the unchanged `retry_once_with_delay` tests still pass (REQ-001, REQ-004).
- AC-4: `uv run pytest tests/agent/test_retry_helper.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_mcp_starter.py` then `uv run pytest tests/agent` pass (REQ-005).
- AC-5: `uv run mypy scripts/agent`, `uv run ruff check scripts/agent tests/agent`, `PYTHONPATH=scripts uv run lint-imports` (10 kept, 0 broken), `uv run python tools/check_module_size.py`, and `uv run python tools/generate_reference_table.py --check` pass (REQ-001..REQ-004).

## Tests
- `tests/agent/test_retry_helper.py`: new tests with a bounded timeout for the event set before the call (`True` promptly), set mid-delay (`True` before the delay), `None` event and unset event (`False` after the delay), and an assertion that no race task stays pending (REQ-004, REQ-005).
- `tests/agent/test_http_lifecycle_health_check.py`: the deadline-capping test keeps its assertions with the fake now taking `(shutdown_event, delay)` and patched at `hc_module.interruptible_sleep` (REQ-005).
- `tests/agent/test_startup_mcp_lifecycle.py`: the existing mid-delay interruption tests (`:198`, `:507`) run unchanged; only their docstrings change. A stagger-path interruption test is added only if `rg` shows none covers `start_servers` stagger interruption (REQ-003, REQ-005). Executed: `rg` showed none, so `test_shutdown_event_during_stagger_delay_raises_promptly` was added, which also covers the changed stagger call for the diff-cover gate.

## Documentation Impact
N/A: `rg -n "_interruptible" docs` returns no match and private helpers are not manifest entries (REQ-001). `docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md` describes the retry in behavior terms and is unaffected because shutdown semantics do not change. `uv run python tools/generate_reference_table.py --check` confirms no drift.

## Assumptions
- Renaming the helper to a public name needs no manifest entry: the manifest lists a curated public API (only `retry_once_with_delay` for this module) and the only generator gate, `tools/generate_reference_table.py --check`, compares manifest and generated table. Corrected during execution (Phase 1): the generator lists public symbols of `scripts/agent/shared/`, so the rename required a manifest entry and the guarded subpackage table block; both regenerated, `--check` reports no drift.
- Calling the helper by keyword removes the argument-order hazard without a signature change.
- Overlap on `scripts/agent/startup_mcp_starter.py` with the shared capability resolver Plan was judged compatible in Step 8b: it replaces `_resolve_required_capability` and catalog imports, this Plan replaces `_interruptible_sleep` and the stagger call; the hunks are disjoint and whichever lands later re-reads the import block.
- An already-set shutdown event returns `True` from the helper without sleeping (the wait task completes on the first loop turn), so adding the pre-sleep `is_set()` check at the other two sites would not change latency; it is left out of scope.
- Overlap on `tests/agent/test_http_lifecycle_health_check.py` with the shared capability resolver Plan was judged compatible in Step 8b: that Plan edits the catalog-patch tests (around lines 563 and 647-660), this Plan edits the clock-advancing fake (around lines 731-740); the hunks are disjoint.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the maintainer wants the helper public (`interruptible_sleep`) or kept underscore-private | No naming convention for cross-module helpers in `rules/coding.md`; `http_lifecycle_health_checker.py` already imports a private name from `agent.secrets_masker` | Plan chooses public because three modules import it; revisit on maintainer objection | False |
| UNK-02 | Whether the pre-sleep `is_set()` check should apply at all three sites | Open question in the Issue | Evidence in Assumptions shows no latency difference; left unchanged and out of scope | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Modify | Medium | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_retry_helper.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify | Medium | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_health_check.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_mcp_starter.py` | Modify | Medium | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: six modification targets and one function rename that three modules import.

Architecture: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD `ba0a25ccc`. The two new intra-agent imports (`http_lifecycle_health_checker` -> `agent.shared.retry_helper`) do not touch a declared contract; `retry_helper.py` imports only `agent.shared.exceptions` at module level and `agent.startup`/`agent.secrets_masker` lazily inside functions, so the sleep helper pulls no startup types and no cycle is created.

Dependency graph: `rg -n "_interruptible" scripts tests docs` lists exactly the three definitions, three call sites, one test patch, and three stale name references; every one is a target row.

Consumer scan (rename of a symbol other modules will import): all candidates are target rows; nothing outside `scripts/agent/` references the names.

Predictable fallout check: module size - `retry_helper.py` 3628 B, `http_lifecycle_health_checker.py` 13744 B, `startup_mcp_starter.py` 11205 B, all under 32768 B; skill size, pinned counts, tool inventory: not affected; generated blocks: no manifest entry changes.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, database, lock, or dependency change, so `ss` and `pip-audit` do not apply.

Validation quality baseline (HEAD `ba0a25ccc`, 2026-12-15): `radon cc -s` both sleep helpers A (3); `vulture --min-confidence 80` exit 0 with targets scanned; `bandit -c pyproject.toml` reports pre-existing B404 at `scripts/agent/http_lifecycle_health_checker.py:25` and B110 at `scripts/agent/shared/retry_helper.py:50,74`, out of scope. diff-cover: changed `scripts/` lines are a rename and two call replacements covered by the retry, health-check, and startup tests plus the new helper tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Rename the surviving helper and lock its behavior**
   - [ ] Add the direct helper tests, then rename `_interruptible_sleep` to `interruptible_sleep` and update its in-module call (REQ-001, REQ-004, REQ-005; `scripts/agent/shared/retry_helper.py`, `tests/agent/test_retry_helper.py`)
2. **Phase 2: Migrate the health checker**
   - [ ] Delete `_interruptible_poll_sleep`, call the shared helper by keyword, fix the module docstring, and re-point the clock-advancing test with the corrected fake order in the same step (REQ-002, REQ-004, REQ-005; `scripts/agent/http_lifecycle_health_checker.py`, `tests/agent/test_http_lifecycle_health_check.py`)
3. **Phase 3: Migrate the starter**
   - [ ] Delete `McpServerStarter._interruptible_sleep`, call the shared helper, and correct the two docstrings (REQ-003, REQ-004, REQ-005; `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py`)
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-004; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Unit | `uv run pytest tests/agent/test_retry_helper.py` | New helper tests and existing retry tests pass |
| `scripts/agent/http_lifecycle_health_checker.py` | Unit | `uv run pytest tests/agent/test_http_lifecycle_health_check.py` | Pass with the re-pointed fake |
| `scripts/agent/startup_mcp_starter.py` | Unit | `uv run pytest tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_mcp_starter.py -k "interrupt or shutdown or stagger"` | Prompt interruption preserved |
| `scripts/agent/` | Static | `uv run mypy scripts/agent`; `uv run ruff check scripts/agent tests/agent` | No new error or suppression |
| `scripts/agent/` | Contract | `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check` | 10 kept, 0 broken; ALL OK; no drift |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: the health-check fake keeps the old `(delay, shutdown_event)` order and receives `shutdown_event` as `delay` → **Mitigation**: the fake and the patch name change in the same phase as the production call, and the call uses keyword arguments.
- **Risk**: a refactor of cancellation (for example `asyncio.wait_for`) leaks a task → **Mitigation**: the body is moved unchanged; the new tests assert no pending task.
- **Risk**: the public rename is read as a new API surface → **Mitigation**: no manifest entry is added; the docstring states it is a startup-internal helper shared by three modules.
- **Risk**: the starter edit collides with the capability-resolver Plan → **Mitigation**: land one at a time; the hunks are disjoint.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: rename the helper and add its behavior tests (rows 1-2) | Completed | 20261215-193239 | 20261215-193239 | executed 2026-12-15 via procedure 01; the no-manifest-entry assumption was disproved (a public rename needs a generated entry), manifest and subpackage table regenerated |
| 2 | Phase 2: migrate the health checker and its test (rows 3-4) | Completed | 20261215-193239 | 20261215-193239 | executed 2026-12-15 via procedure 03; fake re-pointed to hc_module.interruptible_sleep with the corrected parameter order; 30 passed |
| 3 | Phase 3: migrate the starter and fix docstrings (rows 5-6) | Completed | 20261215-193239 | 20261215-193239 | executed 2026-12-15 via procedure 05; method deleted, stagger call keyword form, two companion docstrings reworded, and the conditional stagger-path interruption test added because rg showed none (also closes the diff-cover gap); 22 passed |
| 4 | Phase 4: verification and deployment hand-off (no target row) | Completed | 20261215-193239 | 20261215-193239 | rsynced; deploy is the user's decision. Full filtered suite with coverage 19768 passed 1 skipped, diff-cover 100%, mypy/ruff/pyright/lint-imports/bandit/pre-commit and docs gates Pass; stale-gate false positives recorded in the procedure Notes per the owner-confirmed policy. One flaky failure in the first full run (tests/mcp_servers/test_posture_gate_start_path.py::test_failed_posture_exits_before_binding), green on 3 single-target reruns and 2 later full runs, outside `tools/known_test_failures_baseline.txt` and unrelated to this batch |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-101543_01_scripts_agent_shared_retry_helper.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-101543_03_scripts_agent_http_lifecycle_health_checker.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-101543_05_scripts_agent_startup_mcp_starter.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-141005_mcprev005_share-interruptible-sleep.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-095633
- **Evidence revision**: ba0a25ccc213df3d83b6a88eb6862cbd8de5703d
- **Related target files**: `scripts/agent/shared/retry_helper.py`, `tests/agent/test_retry_helper.py`, `scripts/agent/http_lifecycle_health_checker.py`, `tests/agent/test_http_lifecycle_health_check.py`, `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; `retry_helper.py:57,84-101` | `scripts/agent/shared/retry_helper.py` | 1 | AC-1, AC-3 | `tests/agent/test_retry_helper.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/agent/shared/retry_helper.py` | 1 | AC-1, AC-3 | `tests/agent/test_retry_helper.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent; `retry_helper.py:57,84-101` | `tests/agent/test_retry_helper.py` | 1 | AC-3, AC-4 | `tests/agent/test_retry_helper.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `tests/agent/test_retry_helper.py` | 1 | AC-3, AC-4 | `tests/agent/test_retry_helper.py` | Explicit in issue |
| REQ-005 | Issue Testing Expectations; Step 2 found the swapped fake and docstring references | `tests/agent/test_retry_helper.py` | 1 | AC-3, AC-4 | `tests/agent/test_retry_helper.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; `http_lifecycle_health_checker.py:11,49-69,223` | `scripts/agent/http_lifecycle_health_checker.py` | 2 | AC-1, AC-2 | `tests/agent/test_http_lifecycle_health_check.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/agent/http_lifecycle_health_checker.py` | 2 | AC-1, AC-2 | `tests/agent/test_http_lifecycle_health_check.py` | Explicit in issue |
| REQ-005 | Issue Testing Expectations; Step 2 found the swapped fake and docstring references | `tests/agent/test_http_lifecycle_health_check.py` | 2 | AC-4 | `tests/agent/test_http_lifecycle_health_check.py` | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes; `startup_mcp_starter.py:89,248` | `scripts/agent/startup_mcp_starter.py` | 3 | AC-1, AC-2 | `tests/agent/test_startup_mcp_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Issue Constraints | `scripts/agent/startup_mcp_starter.py` | 3 | AC-1, AC-2 | `tests/agent/test_startup_mcp_lifecycle.py` | Explicit in issue |
| REQ-005 | Issue Testing Expectations; Step 2 found the swapped fake and docstring references | `tests/agent/test_startup_mcp_lifecycle.py` | 3 | AC-2 | `tests/agent/test_startup_mcp_lifecycle.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-101543 -->
