## Goal
- Replace `cfg: Any` with `cfg: McpServerConfig` on `McpStatusService._probe_single_server_with_interpretation` so mypy checks every attribute read that builds the `/mcp status` row.

## Priority
Medium

## Scope
- **In-Scope**: change the one annotation, add `McpServerConfig` to the existing `TYPE_CHECKING` block, and drop the `Any` import that becomes unused.
- **Out-of-Scope**: deleting `_get_http_status`, the redundant `cast`, the defensive lifecycle `getattr`, `McpServerConfig` fields or validation, and `/mcp status` rendering.
- **Dependencies**: Sequencing-only: land after the Plan that deletes the uninterpreted status probe so line numbers do not shift under this edit; mcprev007 and mcprev008 edit the same file and the same `typing` import line, so land one at a time. No blocking dependency.

## Background
`_probe_single_server_with_interpretation` is the only `Any`-typed parameter in `scripts/agent/services/mcp_status.py`. Its only caller, `probe_all`, passes values from `ctx.cfg.mcp.mcp_servers`, declared `dict[str, McpServerConfig]` at `scripts/agent/config_dataclasses.py:325`.

## Problem
With `cfg: Any`, mypy does not check the reads of `auth_token`, `url`, `auth_headers()`, `transport`, `startup_mode`, `role`, and `is_disabled`; a renamed or retyped field yields no static error and `cfg.transport == TransportType.HTTP` could silently become always false.

## Reason for Change
The probe assembles user-visible `/mcp status` rows; this is the one typing gap in the file that guards rendered output.

## Implementation Intent
Annotate with the concrete class under `TYPE_CHECKING` (annotations are postponed by `from __future__ import annotations`), keep every read unchanged, and run mypy. No Protocol, no suppression.

## Requirements
- `REQ-001`: Change `cfg: Any` to `cfg: McpServerConfig` and import `McpServerConfig` under `TYPE_CHECKING`.
- `REQ-002`: Remove `Any` from the `typing` import because it becomes unused, keeping ruff clean.
- `REQ-003`: No behavior change and no new `type: ignore`; if mypy reports an error at a `cfg.*` read, stop and report it.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/mcp_status.py` | Modify | Annotate `cfg` with `McpServerConfig`, add the `TYPE_CHECKING` import, drop the unused `Any` import | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `scripts/agent/services/mcp_status.py:139` is `cfg: Any`; `scripts/shared/mcp_config.py:100,129-134` declares every attribute read incl. `is_disabled` and `auth_headers`; a scratch copy with the change passed `mypy` with no issues (checked in Step 3) | `tests/agent/services/test_agent_mcp_status.py`, `tests/agent/commands/test_cmd_mcp.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_config.py` | Declares `McpServerConfig` and every attribute the probe reads | REQ-001 |
| `scripts/agent/config_dataclasses.py` | Declares `mcp_servers: dict[str, McpServerConfig]` at `:325`, the caller's source type | REQ-001 |
| `tests/agent/services/test_agent_mcp_status.py` | Exercises `McpStatusService` and `probe_all`; must stay green | REQ-003 |
| `tests/agent/commands/test_cmd_mcp.py` | Asserts the rendered status row built from the probe result | REQ-003 |

## Acceptance Criteria
- AC-1: `rg -n "cfg: Any" scripts/agent/services/mcp_status.py` returns no match and the file has no `Any`-typed parameter (REQ-001).
- AC-2: `uv run ruff check scripts/agent/services` is clean, with no unused `Any` import (REQ-002).
- AC-3: `uv run mypy scripts/agent/services` passes and `rg -c "type: ignore" scripts/agent/services/mcp_status.py` reports no match (REQ-003).

## Tests
- Existing `tests/agent/services/test_agent_mcp_status.py` and `tests/agent/commands/test_cmd_mcp.py` pass unchanged; no test behavior changes (REQ-003).
- Static proof: in a scratch copy rename `cfg.role` to `cfg.roe` and confirm mypy reports the missing attribute, which proves the parameter is checked (REQ-001).

## Documentation Impact
N/A: the docs describe the probe's fields in behavior terms and name no parameter type; the method is private and not a manifest entry (REQ-001). `uv run python tools/generate_reference_table.py --check` confirms no drift.

## Assumptions
- The Issue's unresolved question about `is_disabled` is settled by evidence: it is a `@property` on `McpServerConfig` (`scripts/shared/mcp_config.py:129-132`).
- No test reaches the method's signature directly (`rg -n "_probe_single_server_with_interpretation" tests` finds nothing), so no fake depends on the looser type.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans that edit it (uninterpreted probe deletion, `cfg` typing, redundant cast, lifecycle getattr) was judged compatible in Step 8b: each changes a distinct function or import name and none contradicts another; only the shared `typing` import line needs a re-read by whichever lands later.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `cfg: Any` was introduced to let a test fake pass a looser object | None needed: no test calls the method directly and a scratch mypy run is clean | Confirmed at implementation by the unchanged test run | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/mcp_status.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A (1 file, no interface or schema change). Evidence from Step 3: `agent -> shared` is an existing edge and `mcp_status.py` already imports `shared.mcp_config` at runtime, so the import-layer contract is unaffected. A scratch copy of the file with the annotation, the `TYPE_CHECKING` import, and the narrowed `typing` import passed `MYPYPATH=scripts uv run mypy` with no issues. The `typing` import line is also edited by the Plans for the redundant cast and the lifecycle getattr; whichever lands second adjusts the line.

Validation quality baseline (HEAD `ba0a25ccc`, 2026-12-15): `radon cc -s` `_probe_single_server_with_interpretation` C (20); `vulture --min-confidence 80` exit 0 with the target scanned; `bandit -c pyproject.toml` one pre-existing B110 at `scripts/agent/services/mcp_status.py:363`, out of scope. diff-cover: an annotation-only change has no executable changed line; the threshold of 90% from `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Type the parameter**
   - [ ] Change the annotation to `McpServerConfig`, add the `TYPE_CHECKING` import, and remove the unused `Any` from the `typing` import (REQ-001, REQ-002, REQ-003; `scripts/agent/services/mcp_status.py`)
2. **Phase 2: Verification and deployment hand-off**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-003; `scripts/agent/services/mcp_status.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/services/mcp_status.py` | Static | `uv run mypy scripts/agent/services`; `uv run ruff check scripts/agent/services` | No new error or suppression |
| `scripts/agent/services/` | Unit | `uv run pytest tests/agent/services` then `uv run pytest tests/agent` | Pass unchanged |
| `scripts/agent/services/mcp_status.py` | Gate | `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/generate_reference_table.py --check` | 10 kept, 0 broken; no drift |

## Risks
- **Risk**: mypy reports a real attribute mismatch at a `cfg.*` read → **Mitigation**: stop and report the read and the declared class field instead of adding a suppression (Issue instruction); the scratch run found none.
- **Risk**: the `typing` import line conflicts with the cast and getattr Plans → **Mitigation**: land one at a time and re-read the import line before editing.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: type the `cfg` parameter and drop the unused `Any` import (row 1) | Completed | — | 20261215-145945 |  |
| 2 | Phase 2: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision verification green per procedure Step 2. Deploy hand-off: no deploy executed in the memo3 cycle; the scripts/ change is committed for the next deploy sync, the user's decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-101022_01_scripts_agent_services_mcp_status.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-141003_mcprev003_type-status-probe-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-094824
- **Evidence revision**: ba0a25ccc213df3d83b6a88eb6862cbd8de5703d
- **Related target files**: `scripts/agent/services/mcp_status.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; `mcp_status.py:139` is the only `cfg: Any` (rg, Step 3) | `scripts/agent/services/mcp_status.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/services/test_agent_mcp_status.py`, `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints; `rg -n "Any"` shows the parameter as the only use (Step 3) | `scripts/agent/services/mcp_status.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/services/test_agent_mcp_status.py`, `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints and AI Implementation Instruction | `scripts/agent/services/mcp_status.py` | 1, 2 | AC-1, AC-2, AC-3 | `tests/agent/services/test_agent_mcp_status.py`, `tests/agent/commands/test_cmd_mcp.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-101022 -->
