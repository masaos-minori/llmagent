## Goal

Add one construction-checked three-state verification outcome to `scripts/shared/tool_routing_validation.py`, with typed entry points beside the existing drift functions, so a check that did not run reports `skipped` with a named reason instead of an empty container that reads as a passed check (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: typed outcome and its tests

- In scope: `scripts/shared/tool_routing_validation.py` — the outcome type, its closed status and reason sets, and the three typed entry points.
- Out of scope: the signatures and return shapes of `validate_routing_against_live()`, `check_tool_safety_tiers()` and `check_unknown_tool_safety_tiers()`; the agent-layer callers; `scripts/agent/shared/health_models.py`; `scripts/shared/security/result_dto.py`, which is read for shape only.

## Assumptions

- The empty-container shapes are pinned as intended and must keep passing: `tests/shared/test_tool_registry.py:68-71` pins `{}` for a `None` live input, and `tests/shared/test_tool_safety_tiers.py:53-58` pins empty lists for an absent or empty runtime registry (`REQ-002`).
- `scripts/agent/shared/health_models.py:77-83` already declares `StartupCheckStatus.SKIPPED`, so the call-site mapping needs no new vocabulary member (`REQ-004`); the mapping itself is a handoff, not a change in this document.
- `shared` cannot import `agent` (`lint-imports` reports `shared-is-leaf` kept), so the outcome type is defined here rather than derived from `StartupCheckStatus` (`UNK-01` recommended option).
- The Plan's `Design` decision is not to add an import edge: the shape is mirrored from `scripts/shared/security/result_dto.py`, not imported, so this module's fan-out stays as it is.

## Design decisions

- Closed vocabulary as data in the defining module: one `StrEnum` status (`passed`, `skipped`, `failed`) plus a module-level closed reason set for the skipped state, following the pattern `scripts/shared/security/result_dto.py:155-163` and its `__post_init__` guard at `:195-210`. A reason outside the set is rejected at construction, so a reason can never become an open string carrying a value (`REQ-003`, Risk mitigation in the Plan).
- Construction-checked invariants instead of caller-side checks: `skipped` requires a reason from the closed set, `passed` requires no findings, and `failed` requires at least one finding. This is what makes "a passed result means the comparison actually ran" decidable at construction (AC-03).
- Typed entry points are named `verify_*` and delegate to the existing functions: `verify_routing_against_live()`, `verify_tool_safety_tiers()`, `verify_unknown_tool_safety_tiers()`. Delegation keeps one implementation of each comparison, so the drift findings cannot diverge between the two shapes (`REQ-002`).
- The outcome names the check with a closed check id and never a supplied value. Findings are the existing drift strings, which name tool names and server keys; no configuration value, path or credential is placed in the outcome or in a rejection message.

## Alternatives considered

- Change the three existing functions to return the outcome: rejected by `REQ-002`, because three agent-layer callers (`scripts/agent/services/routing_drift.py`, `scripts/agent/services/tool_validation.py`, `scripts/agent/services/mcp_tool_discovery.py`) and three pinned test files consume the current shapes, and those files are outside this Plan's ownership.
- Reuse `SecurityCheckStatus` from `scripts/shared/security/result_dto.py`: rejected because it is the Security Validation domain vocabulary published through the health contract and has no `skipped` member, so borrowing it would couple two domains and still need a new member.
- Map to `StartupCheckStatus.SKIPPED` inside `shared`: rejected by the import-layer contract (`UNK-01`), and recorded as a call-site handoff instead.

## Implementation
### Target file
`scripts/shared/tool_routing_validation.py`

### Procedure

- Add `from __future__ import annotations`, `from dataclasses import dataclass`, and `from enum import StrEnum` to the import block at `scripts/shared/tool_routing_validation.py:9`.
- Add the closed skipped-reason constants and their frozenset beside the existing helper `_resolve_registry` (`:14-20`).
- Add `RoutingCheckStatus` (new), a `StrEnum`, and the frozen dataclass outcome after the reason set.
- Add the three `verify_*` typed entry points after the existing functions, each delegating to the matching existing function and reporting the precondition as a skipped state.
- Leave `validate_routing_against_live` (`:25-44`), `check_tool_safety_tiers` (`:47-72`) and `check_unknown_tool_safety_tiers` (`:74-91`) byte-for-byte unchanged, including their docstrings.

### Method

- Status and reason vocabulary: `RoutingCheckStatus` (new) with `PASSED = "passed"`, `SKIPPED = "skipped"`, `FAILED = "failed"`; reason constants `REASON_LIVE_DATA_ABSENT = "live_data_absent"` (new) and `REASON_DISCOVERY_NOT_RUN = "discovery_not_run"` (new), collected in a `frozenset` the guard reads.
- Outcome dataclass: `check` (one of three closed ids: `routing_ownership` (new), `safety_tier_drift` (new), `unknown_safety_tier_drift` (new)), `status`, `reason: str | None`, `findings: tuple[str, ...]`, and `__post_init__` raising `ValueError` when `status` is `SKIPPED` without a reason in the closed set, when `status` is `PASSED` with a reason or with findings, or when `status` is `FAILED` with no findings. Each message names the `check` id and the violated rule, never the offending value.
- Entry point mapping: `live_tool_lists is None` → `SKIPPED` with `live_data_absent` (new); `runtime_registry is None` or `not runtime_registry.all_tools()` → `SKIPPED` with `discovery_not_run` (new); non-empty delegation result → `FAILED` with those findings; otherwise `PASSED` with no findings.
- Keep the existing TYPE_CHECKING-only imports of `RuntimeToolRegistry` and `ToolRegistry` (`:11-13`) and the runtime `get_registry` import inside `_resolve_registry`; add no other import, so `shared-is-leaf` and the current fan-out are unchanged.

### Details

- The typed entry points take the same parameter names and defaults as the functions they delegate to, so a migrating caller changes only the function name.
- The skipped preconditions are checked in the typed entry point before delegating, mirroring the guards already inside the existing functions (`:35`, `:63`, `:85`); the existing functions stay the single implementation of the comparison.
- Module size stays far below the 32768 B gate: the module is 3620 B today and this row adds the outcome plus three thin entry points.
- `radon cc` records `check_tool_safety_tiers()` at grade B (7); do not inline the comparison into the typed entry point, because that would duplicate the branch and raise complexity.

## Compatibility considerations

- 7 importers and 3 test files use this module; nothing existing changes shape, so `tests/shared/test_tool_registry.py`, `tests/shared/test_tool_safety_tiers.py`, `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` and `tests/agent/test_repl_health.py` keep passing unchanged (AC-02).
- Adoption by the three agent-layer callers is recorded as a handoff in the Plan (`UNK-06`); no caller is edited here, and no caller is edited twice.
- Every new line must be covered: the Plan records a per-file line rate of 1.0 for this module at HEAD, and `diff-cover` treats new lines against that baseline.

## Security considerations

- A skipped safety-tier check becomes visible in the startup report rather than indistinguishable from a verified one, which is the safety-integrity fix this row exists for (`REQ-001`).
- Fatal findings are unchanged: this row adds a reportable state and does not decide severity, so ADR-004's fail-closed safety tiers stay as they are (`REQ-004`).
- The closed reason set plus the no-echo rule in the guard messages keep a configured value, path or credential out of an outcome and out of a construction error.

## Rollback considerations

- Revert this commit together with row `06`, whose tests pin the three exits and the construction guards; reverting the module alone leaves the new tests failing, and reverting the tests alone leaves the outcome unpinned.
- No data, configuration or on-disk state is involved: the outcome is computed at call time.

## Validation plan

- `uv run pytest tests/shared/test_tool_routing_validation.py` (row `06` adds the three exits per entry point plus the construction guards).
- `uv run pytest tests/shared/test_tool_registry.py tests/shared/test_tool_safety_tiers.py tests/mcp_servers/cicd/test_tool_server_layer_consistency.py tests/agent/test_repl_health.py` — regression pins, expected to pass unchanged.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run bandit -r scripts/ -c pyproject.toml` (bandit baseline is now 44 low, 0 medium).
- `uv run lint-imports` — `shared-is-leaf` KEPT, no new edge; `uv run python tools/check_docstrings.py` after touching `scripts/`; `uv run diff-cover`.

## Completion criteria

- Each typed entry point reports `passed`, `skipped` with a reason from the closed set, or `failed` with findings, and no state can be constructed that contradicts its own invariant (AC-01, AC-03).
- The three existing functions are unchanged and their pinned tests pass unchanged (AC-02).
- No outcome text or construction error carries a supplied value, and the import-layer contracts stay kept (AC-10).

## Out of Scope

- Editing `scripts/agent/services/mcp_tool_discovery.py`, `scripts/agent/services/tool_validation.py`, `scripts/agent/services/routing_drift.py` or `scripts/agent/startup_validation.py` to consume the outcome (handoff).
- Adding a member to `StartupCheckStatus` or to `SecurityCheckStatus`.
- Changing which startup findings are fatal.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-031433 | 20261211-031433 |  |
| 2 | Run the paired test procedure `implementations/20261211-003605_06_tests_shared_test_tool_routing_validation.py.md` | Completed | 20261211-031433 | 20261211-031433 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-031433 | 20261211-031433 |  |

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
- **Requirement ID**: `REQ-001` (three-state typed outcome), `REQ-002` (additive, existing shapes kept), `REQ-003` (closed status and reason sets, no value echo)
- **Source issue**: `issues/20261204-102137_shared002_runtime-routing-authority.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-151040_shared002_runtime-routing-authority.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-003605
- **Related target files**: `scripts/shared/tool_routing_validation.py`
