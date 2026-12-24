## Goal
- Make the description of the `agent` to `mcp_servers` dependency match the one import that exists.

## Priority
Low

## Scope
- **In-Scope**: The layer comment, the layer description, and one coverage omit entry.
- **Out-of-Scope**: Import-linter contracts, runtime code, and moving the constant to `shared`.
- **Dependencies**: N/A: none

## Background
N/A: covered by Problem and Reason for Change.

## Problem
`.importlinter` and `rules/env.md` describe the dependency as installer only. The only import is `MCP_TOOL_SCHEMA_VERSION`, no installer module exists, and `pyproject.toml` still omits one from coverage.

## Reason for Change
The description is used to judge whether a new import is allowed, and it names a use that does not exist.

## Implementation Intent
Describe the dependency as it is and remove the exclusion for the missing file.

## Requirements
- `REQ-001`: The layer descriptions state that `agent` imports `mcp_servers` only for the tool schema version constant.
- `REQ-002`: The coverage omit list no longer names the missing installer module.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `.importlinter` | Modify the dependency hierarchy comment. | The comment names an installer use. | REQ-001 / AC-1, AC-2 | `.importlinter` line 14, `agent → rag, db, shared, mcp_servers (installer only)` (checked in Step 3) | N/A: comment only | Verified |
| `rules/env.md` | Modify the `agent` line of the layer description. | The line names an installer use. | REQ-001 / AC-1, AC-2 | `rules/env.md` line 48 (checked in Step 3) | N/A: documentation only | Verified |
| `pyproject.toml` | Delete the omit entry for the installer and its comment. | The omitted file does not exist. | REQ-002 / AC-1, AC-2 | `pyproject.toml` lines 168-169; `ls` reports no such file (checked in Step 3) | N/A: coverage configuration | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/mcp_tool_discovery_fetch.py` | Holds the only import of `mcp_servers` from `agent`. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `rg -n "installer" .importlinter rules/env.md pyproject.toml` returns no match.
- `AC-2` (`REQ-001`, `REQ-002`): `PYTHONPATH=scripts uv run lint-imports` keeps all contracts and `uv run python tools/run_validation_gates.py` passes.

## Tests
Import-linter and validation gates (REQ-001, REQ-002). No unit test.

## Documentation Impact
`rules/env.md`: the layer boundary description (REQ-001).

## Assumptions
- The import stays. Moving the constant to `shared` is a separate decision.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `.importlinter` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `rules/env.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `pyproject.toml` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Change wording and one dead configuration entry. No contract changes. Skill size: `rules/env.md` has 12817 B of headroom. `rg -n "installer" tools tests` found no pinned copy of the omit list.

## Implementation steps
1. **Phase 1: Correct the descriptions and the omit list**
   - [ ] Reword the comment (REQ-001; `.importlinter`).
   - [ ] Reword the layer line (REQ-001; `rules/env.md`).
   - [ ] Remove the omit entry and its comment (REQ-002; `pyproject.toml`).
2. **Phase 2: Verify**
   - [ ] Run the search of AC-1, `lint-imports`, and the validation gates (REQ-001, REQ-002; `.importlinter`, `rules/env.md`, `pyproject.toml`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the three targets | Static | `rg -n "installer" .importlinter rules/env.md pyproject.toml` | No match | 4 matches (fails before the change) |
| layer contracts | Static | `PYTHONPATH=scripts uv run lint-imports` | All kept | 10 kept, 0 broken |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | No gates selected on a clean tree |

## Risks
- **Risk**: The wording reads as permission to import more from `mcp_servers` → **Mitigation**: Name the constant as the only use.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Correct the descriptions and the omit list | Completed | — | 20261224-162505 |  |
| 2 | Verify | Completed | — | 20261224-162505 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|---|---|---|---|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---|---|---|---|---|---|
| implementations/20261224-160715_01_.importlinter.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-160715_02_rules_env.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-160715_03_pyproject.toml.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-154126_layerdoc001_agent-mcp-layer-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-155252
- **Evidence revision**: ef8ec08b39cfd9cc49a6fab06043f2f641c70fff
- **Related target files**: `.importlinter`, `rules/env.md`, `pyproject.toml`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `.importlinter` | 1, 2 | AC-1, AC-2 | `rg` search of AC-1, `lint-imports`, validation gates | Confirmed by repository evidence |
| REQ-001 | Required Changes | `rules/env.md` | 1, 2 | AC-1, AC-2 | `rg` search of AC-1, `lint-imports`, validation gates | Confirmed by repository evidence |
| REQ-002 | Required Changes | `pyproject.toml` | 1, 2 | AC-1, AC-2 | `rg` search of AC-1, `lint-imports`, validation gates | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-160715 -->
