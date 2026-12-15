## Goal
- Delete the redundant `cast(McpServerHealthState, ...)` in `_resolve_health_state` and its now-unused `cast` import so the function returns the typed registry value directly.

## Priority
Low

## Scope
- **In-Scope**: change `_resolve_health_state` to `return registry.get_state(key)` and drop `cast` from the `typing` import.
- **Out-of-Scope**: enabling `warn_redundant_casts`, any repository-wide cast sweep, `McpServerHealthRegistry` and its state machine, the `cfg: Any` parameter, and the lifecycle `getattr`.
- **Dependencies**: Sequencing-only: `scripts/agent/services/mcp_status.py` is edited by the Plans for the uninterpreted probe, the `cfg` typing, and the lifecycle getattr; land one at a time. The `typing` import line is shared with the `cfg` typing Plan. No blocking dependency.

## Background
`_resolve_health_state` ends with `return cast(McpServerHealthState, registry.get_state(key))`. `registry` is `McpServerHealthRegistry | None` (`scripts/agent/context.py:361,387`) and `McpServerHealthRegistry.get_state` already returns `McpServerHealthState` (`scripts/shared/mcp_health.py:105`).

## Problem
The cast states that the type is not derivable although it is, so it makes a checked value look unchecked, and no tool removes it because `warn_redundant_casts` is off (`pyproject.toml:127-132` sets only `warn_return_any` and `warn_unused_ignores`).

## Reason for Change
Smallest item of the batch; keeps `mcp_status.py` free of type escape hatches.

## Implementation Intent
Delete the cast and the import; run mypy. If mypy reports an error at that line, report what `get_state` declares instead of restoring the cast.

## Requirements
- `REQ-001`: Change the return to `return registry.get_state(key)` and keep the `UNAVAILABLE` fallback and the return annotation.
- `REQ-002`: Drop `cast` from the `typing` import; keep `TYPE_CHECKING` and, until the `cfg` typing Plan lands, `Any`.
- `REQ-003`: No behavior change and no new suppression; `_resolve_health_state(...).value.upper()` yields the same string.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/mcp_status.py` | Modify | Remove the redundant cast and the unused `cast` import | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `scripts/agent/services/mcp_status.py:72` is the cast, `:11` imports `cast`; a scratch copy without the cast passed `mypy` with no issues; `scripts/shared/mcp_health.py:105` declares the return type (checked in Step 3) | `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_agent_mcp_status.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | Declares `health_registry: McpServerHealthRegistry | None` and `services_required` that carry the type | REQ-001 |
| `scripts/shared/mcp_health.py` | Declares `McpServerHealthRegistry.get_state -> McpServerHealthState` | REQ-001 |
| `tests/agent/commands/test_cmd_mcp.py` | Stubs `registry.get_state.return_value` with each state at `:297,319,414,436`, so it exercises this function | REQ-003 |

## Acceptance Criteria
- AC-1: `rg -n "cast\(" scripts/agent/services/mcp_status.py` returns no match and the `typing` import no longer names `cast` (REQ-001, REQ-002).
- AC-2: `uv run ruff check scripts/agent/services` is clean (no `F401` for `cast`) and `uv run mypy scripts/agent/services` passes with no new suppression (REQ-002, REQ-003).
- AC-3: `uv run pytest tests/agent/commands/test_cmd_mcp.py tests/agent/services` and then `uv run pytest tests/agent` pass unchanged (REQ-003).

## Tests
- Existing tests suffice: `tests/agent/commands/test_cmd_mcp.py` drives `_resolve_health_state` with mocked registries of each state, and `cast` is a runtime no-op, so no new test is required (REQ-003).
- Typing proof: the absence of a mypy error at the changed line is the proof that the cast was redundant (REQ-001).

## Documentation Impact
N/A: no document names `_resolve_health_state` or claims a cast, and the function is private and not a manifest entry (REQ-001). `uv run python tools/generate_reference_table.py --check` confirms no drift.

## Assumptions
- The cast is not load-bearing for test fakes: the tests use `MagicMock` registries, which satisfy any signature at runtime, and mypy does not check test doubles against `AppServices` here.
- `Any` stays in the `typing` import until the `cfg` typing Plan removes its use.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans that edit it (uninterpreted probe deletion, `cfg` typing, redundant cast, lifecycle getattr) was judged compatible in Step 8b: each changes a distinct function or import name and none contradicts another; only the shared `typing` import line needs a re-read by whichever lands later.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the cast was added for an older mypy configuration or a removed indirection | No comment states a reason | Not needed: a scratch mypy run on the changed file is clean | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/mcp_status.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A (1 file, no interface or schema change). Evidence from Step 3: annotation chain `context.py:361` -> `context.py:387` -> `mcp_health.py:105` carries `McpServerHealthState` to the return; `shared/mcp_health.py` is already imported by the file, so the import layer is unaffected. Scratch mypy run on a copy without the cast: `Success: no issues found`.

Validation quality baseline (HEAD `ba0a25ccc`, 2026-12-15): `radon cc -s` `_resolve_health_state` A (2); `vulture --min-confidence 80` exit 0 with the target scanned; `bandit -c pyproject.toml` one pre-existing B110 at `scripts/agent/services/mcp_status.py:363`, out of scope. diff-cover: one changed executable line whose behavior is identical (cast is a no-op) and is covered by `test_cmd_mcp.py`; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Delete the cast**
   - [ ] Return `registry.get_state(key)` and remove `cast` from the `typing` import (REQ-001, REQ-002, REQ-003; `scripts/agent/services/mcp_status.py`)
2. **Phase 2: Verification and deployment hand-off**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-003; `scripts/agent/services/mcp_status.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/services/mcp_status.py` | Static | `uv run mypy scripts/agent/services`; `uv run ruff check scripts/agent/services` | No error, no unused import |
| `scripts/agent/commands/`, `scripts/agent/services/` | Unit | `uv run pytest tests/agent/commands/test_cmd_mcp.py tests/agent/services` then `uv run pytest tests/agent` | Pass unchanged |
| `scripts/agent/services/mcp_status.py` | Gate | `uv run python tools/generate_reference_table.py --check` | No drift |

## Risks
- **Risk**: mypy reports an error after the deletion → **Mitigation**: stop and report what `get_state` declares; never restore the cast or add `type: ignore` (Issue instruction). The scratch run found none.
- **Risk**: the `typing` import line conflicts with sibling Plans → **Mitigation**: land one at a time and re-read the import line before editing.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: delete the cast and the unused import (row 1) | Completed | — | 20261215-150903 |  |
| 2 | Phase 2: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision verification green per procedure Step 2. Deploy hand-off: no deploy executed in the memo3 cycle; the scripts/ change is committed for the next deploy sync, the user's decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-101037_01_scripts_agent_services_mcp_status.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-141007_mcprev007_delete-redundant-health-cast.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-094825
- **Evidence revision**: ba0a25ccc213df3d83b6a88eb6862cbd8de5703d
- **Related target files**: `scripts/agent/services/mcp_status.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; `mcp_status.py:72` is the only `cast(` in the file (rg, Step 3) | `scripts/agent/services/mcp_status.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-002 | Issue Implementation Intent; `cast` is used once | `scripts/agent/services/mcp_status.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints | `scripts/agent/services/mcp_status.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/services/test_agent_mcp_status.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-101037 -->
