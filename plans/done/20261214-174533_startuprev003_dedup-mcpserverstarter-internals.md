## Goal
- Remove the three duplications inside `scripts/agent/startup_mcp_starter.py`: the required-service guard pair, the SUBPROCESS+HTTP selection condition, and the inlined first-attempt health probe of `verify_health()`, without changing any observable behavior of either stage.

## Priority
Medium

## Scope
- **In-Scope**: one private guard helper used by `start_servers` and `verify_health`; one predicate for the SUBPROCESS+HTTP condition used by both loops; `verify_health()` calling `_verify_single_health()` for the first attempt; keeping the two health-pass log messages distinct; two new characterization tests in `tests/agent/test_startup_mcp_starter.py`.
- **Out-of-Scope**: removing or weakening the fail-closed `None` guards; the `StartupInterrupted` relocation and lazy-import cleanup (sibling Plan startuprev001); changing retry counts, delays or stagger behavior; merging the two stages' control flow; any change to `_readiness_failure()`.
- **Dependencies**: Recommended order from the Issue: the `StartupInterrupted` relocation Plan (startuprev001) lands first, because both edit the imports of `scripts/agent/startup_mcp_starter.py`; this Plan then edits a cycle-free file.
  - **Depends on**: plans/20261214-174430_startuprev001_remove-startup-circular-import.md | phase all | same file; its lazy-import removal changes the lines this Plan edits

## Background
`McpServerStarter` owns MCP subprocess startup (`start_servers`) and the post-startup health poll (`verify_health`). Each stage grew its own copy of the same preconditions and probe code during the startup separation. `scripts/agent/shared/retry_helper.py` already consolidated the retry skeleton.

## Problem
Confirmed in Step 3: (1) the guards `services_required.tools is None` / `lifecycle is None` appear at `:61`/`:63` and `:134`/`:136`; (2) the condition `cfg.startup_mode == StartupMode.SUBPROCESS and cfg.transport == TransportType.HTTP` appears at `:75-78` (inline) and `:139-143` (list comprehension); (3) `verify_health()` inlines the first probe at `:152-166` while `_verify_single_health()` (`:200-221`) holds the same request logic. Step 2 corrections to the Issue: (a) the Issue says persistent failure "degrades the readiness outcome rather than aborting startup", but `retry_once_with_delay` re-raises after the second failure (`scripts/agent/shared/retry_helper.py:75-79`) and `tests/agent/test_startup_mcp_starter.py:236` (`..._retries_then_fails`) asserts the raise, so startup aborts; the Plan preserves the abort. (b) Hoisting the selection into one pre-filtered list would change `start_servers`: its shutdown check at `:70` runs for every configured server, including non-subprocess ones, before the condition is tested; the Plan therefore shares a predicate, not a pre-filtered list.

## Reason for Change
The duplicated probes are the highest-risk copies: readiness semantics (REQ-005 / D-6) already needed follow-up fixes, and each fix must now be applied to two code paths in one method.

## Implementation Intent
Add `_require_mcp_services(ctx)` raising the same two `RuntimeError` messages; add a small module-level predicate (for example `_is_subprocess_http(cfg)`) used by `start_servers` and `verify_health`; give `_verify_single_health()` a keyword flag that selects the log line (`passed` vs `passed ... (after retry)`), call it with the first-attempt value from `verify_health()`'s `try` and keep the `except Exception` -> `retry_once_with_delay(...)` wiring, `fatal_prefix` and `skip_first_attempt=True` unchanged.

## Requirements
- `REQ-001`: The tools/lifecycle guard text exists in exactly one method of `scripts/agent/startup_mcp_starter.py`, raising the same `RuntimeError` messages, and both stages call it first.
- `REQ-002`: The SUBPROCESS+HTTP condition appears exactly once in the file; `start_servers` keeps its per-server shutdown check for every configured server.
- `REQ-003`: `verify_health()` contains no inline `httpx.AsyncClient` probe; the request logic lives only in `_verify_single_health()`, and the two log messages stay distinct.
- `REQ-004`: Characterization tests pin that a first-attempt failure then a retry failure still raises the fatal-prefixed error, and that the first-attempt pass logs the non-retry message.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Add the guard helper and the selection predicate; route the first health attempt through `_verify_single_health()` | `REQ-001`, `REQ-002`, `REQ-003` | `REQ-001`, `REQ-002`, `REQ-003` / AC-1, AC-2, AC-3 | Guards `:61-64`, `:134-137`; condition `:75-78`, `:139-143`; inline probe `:152-166`; `_verify_single_health` `:200-221` (checked in Step 3) | `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py` | Verified |
| `tests/agent/test_startup_mcp_starter.py` | Add the first-fail-then-retry-fail outcome test and the log-distinctness test | `REQ-004` | `REQ-004` / AC-4 | Existing probe tests at `:65-333`; `:236` pins the raise after retry failure (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/shared/retry_helper.py` | Defines the retry semantics (`skip_first_attempt`, re-raise after second failure) the refactor must keep | `REQ-003` |
| `tests/agent/test_startup_mcp_lifecycle.py` | Behavior lock for both stages (sets the services to `None`; shutdown cases); must pass unchanged | `REQ-001`, `REQ-002` |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Documents the post-startup health behavior; confirm unchanged | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg -c "services_required.tools is None" scripts/agent/startup_mcp_starter.py` is 1, and both stages call the helper.
- AC-2 (`REQ-002`): `rg -c "StartupMode.SUBPROCESS" scripts/agent/startup_mcp_starter.py` is 1; the lifecycle shutdown tests (`:190`, `:218`) pass.
- AC-3 (`REQ-003`): `rg "httpx.AsyncClient" scripts/agent/startup_mcp_starter.py` matches only inside `_verify_single_health()`.
- AC-4 (`REQ-004`): the two new tests pass, and all MCP startup and lifecycle tests pass with unchanged outcomes.

## Tests
- T-001 (`REQ-001`, `REQ-002`): `tests/agent/test_startup_mcp_lifecycle.py` passes unchanged.
- T-002 (`REQ-003`, `REQ-004`): new test in `tests/agent/test_startup_mcp_starter.py`: first probe fails, retry fails -> the fatal-prefixed error is raised, same as before.
- T-003 (`REQ-003`, `REQ-004`): new test: first-attempt success logs `Post-startup health check passed for ...` without `(after retry)`; a retry success logs the `(after retry)` variant.

## Documentation Impact
N/A: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` documents behavior that stays unchanged (REQ-003); the implementation phase only re-reads it.

## Assumptions
- Overlap judgment (Step 8b): sequencing dependency with the startuprev001 Plan on `scripts/agent/startup_mcp_starter.py` and `tests/agent/test_startup_mcp_starter.py`; its edits are import lines, this Plan's are method bodies, so the designs do not contradict; the order is declared in Scope.
- The two health-pass log message variants stay distinct (the Issue's default), carried by a keyword flag on `_verify_single_health()`; no test or doc quotes either text (`rg "after retry" tests docs` found no match in Step 3).
- The first-attempt probe may broaden its failure scope only as far as today: it is wrapped by `except Exception`, which stays.
- Startup still aborts on persistent health failure (Step 2 correction (a)).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether operators or log tooling depend on the exact `Post-startup health check passed` text | No consumer found in `tests/`, `docs/`, `config/` in Step 3 | Keep both texts byte-identical, so the question needs no answer | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Modify | Medium: MCP startup and health stages | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_starter.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |

## Design
Path A direct verification (Step 3): `scripts/agent/startup_mcp_starter.py` is imported by `scripts/agent/startup.py` and tests only. Validation baseline (Step 5): `radon cc` rates `start_servers` C (16) and `verify_health` C (11); `vulture --min-confidence 80` and `bandit` report nothing for the file beyond the accepted `B404` import note. Expected effect: both complexities drop. **Decision**: predicate, not pre-filtered list, because of the shutdown-check semantics in Problem (b); alternative (pre-filtered list) rejected for changing behavior. **Fallout** (Step 3 predictable check): `scripts/agent/startup_mcp_starter.py` is 11,671 B (gate 32,768 B), module size not affected; pinned counts, tool inventory, skill size, generated blocks: not affected (no new public symbol: the generated reference lists only public names, to be re-checked by the docs gate).

## Implementation steps
1. **Phase 1: Deduplicate the starter**
   - [ ] Add the guard helper and predicate, call them from both stages, route the first probe through `_verify_single_health()` (`REQ-001`..`REQ-003`; `scripts/agent/startup_mcp_starter.py`)
2. **Phase 2: Characterization tests**
   - [ ] Add the two tests; run them against the pre-change file first to prove they pin current behavior (`REQ-004`; `tests/agent/test_startup_mcp_starter.py`)
3. **Phase 3: Validation and deployment hand-off**
   - [ ] Run the validation commands; commit and push; deploying `scripts/` is a hand-off to `skills/deploy/SKILL.md` and the user's decision (`REQ-001`..`REQ-004`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Static | `uv run ruff check scripts/agent/startup_mcp_starter.py && uv run mypy --no-namespace-packages && uv run bandit -r scripts/agent/startup_mcp_starter.py -c pyproject.toml` | No findings |
| MCP startup tests | Unit | `uv run pytest tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py` | All pass; two new nodes |
| Complexity | Static | `uv run radon cc scripts/agent/startup_mcp_starter.py -s` | `start_servers` and `verify_health` not above their baseline (C 16, C 11) |

## Risks
- **Risk**: A pre-filtered list would drop the shutdown check for non-subprocess servers → **Mitigation**: The Plan uses a shared predicate and the lifecycle tests at `:190`, `:218` cover the shutdown path
- **Risk**: Routing the first probe through `_verify_single_health()` changes the pass log text → **Mitigation**: A keyword flag keeps both texts byte-identical; T-003 pins them
- **Risk**: The Issue's claim that persistent failure degrades readiness is wrong; a refactor following it would weaken the fail-closed abort → **Mitigation**: REQ-004 and T-002 pin the abort

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Deduplicate guards, predicate and first probe in `scripts/agent/startup_mcp_starter.py` | Completed | — | 20261214-195105 | REQ-001..003 |
| 2 | Add the two characterization tests | Completed | — | 20261214-195105 | REQ-004 |
| 3 | Validate and hand off deploy | Completed | — | — | REQ-001..004; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-182130_01_scripts_agent_startup_mcp_starter.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-092809_startuprev003_dedup-mcpserverstarter-internals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-174533
- **Evidence revision**: b36d524a6d3a25928db8fa73336405767b7546ef
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Problem` 1, `Required Changes` row 1 | `scripts/agent/startup_mcp_starter.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Issue `Problem` 2; shutdown check at `:70` found in Step 2 (not in the Issue) | `scripts/agent/startup_mcp_starter.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Problem` 3, `Required Changes` rows 3-4 | `scripts/agent/startup_mcp_starter.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/test_startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Issue `Testing Expectations` row 2; Step 2 correction of the degrade claim | `tests/agent/test_startup_mcp_starter.py` | 2 | AC-4 | N/A | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-182130 -->
