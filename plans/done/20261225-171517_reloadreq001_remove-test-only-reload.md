## Goal
- Make `apply_config_dict` the single reload entry point by removing `apply_config`, `_req_to_dict`, and `ConfigReloadRequest`.

## Priority
Medium

## Scope
- **In-Scope**: The DTO, its entry point and imports, tests moved to the flat payload, the `masked_fields` sentence, generated reference tables.
- **Out-of-Scope**: Candidate, prepare, and commit phases.
- **Dependencies**: N/A: none

## Background
`apply_config(req)` came with the DTO refactor (commit `92890116d`). The `/reload` command later passes the raw payload to `apply_config_dict`, and the candidate build (`build_agent_config`) applies the declared type rules.

## Problem
`Explicit in code`: `rg -n 'ConfigReloadRequest|\.apply_config\(req' scripts` finds only the definition, `agent/services/config_reload.py`, and its models module; `agent/commands/cmd_config.py` calls `apply_config_dict` only. The second entry point and its shape checks are used by `tests/agent/services/test_config_reload.py` and related tests.

## Reason for Change
Two entry points with separate type checks obscure which validation protects a reload.

## Implementation Intent
Delete the unused path and re-express behavior tests through `apply_config_dict`.

## Requirements
- `REQ-001`: Remove `apply_config`, `_req_to_dict`, `ConfigReloadRequest`, and unused imports.
- `REQ-002`: `/reload` behavior and error types stay; range rejections and a non-list `masked_fields` stay covered through `apply_config_dict`.
- `REQ-003`: The configuration document describes `masked_fields` without the removed DTO.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/config_reload.py` | Delete `apply_config`, `_req_to_dict`, and the `ConfigReloadRequest` import. | `/reload` calls `apply_config_dict` only. | `REQ-001`, `REQ-002`; AC-1 | `scripts/agent/services/config_reload.py` `apply_config`; `scripts/agent/commands/cmd_config.py` calls `apply_config_dict` (checked in Step 3) | `tests/agent/services/test_config_reload.py` | Verified |
| `scripts/agent/services/models.py` | Delete `ConfigReloadRequest` and the imports only it uses. | Its only consumer is the removed method. | `REQ-001`; AC-1 | `scripts/agent/services/models.py` `ConfigReloadRequest` (checked in Step 3) | `tests/agent/services/test_config_reload_transaction.py`, `tests/agent/services/test_config_pending_state.py` | Verified |
| `tests/agent/services/test_config_reload.py` | Move range tests to `apply_config_dict`, delete DTO-only tests, add a non-list `masked_fields` rejection. | Coverage must survive the removal. | `REQ-002`; AC-2 | `tests/agent/services/test_config_reload.py` `TestApplyConfig` (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_config_reload_transaction.py` | Delete `TestConfigReloadRequestShape` and the import. | DTO shape only. | `REQ-002`; AC-2 | `tests/agent/services/test_config_reload_transaction.py` `TestConfigReloadRequestShape` (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_config_pending_state.py` | Delete the request construction test and the import. | DTO shape only. | `REQ-002`; AC-2 | `tests/agent/services/test_config_pending_state.py` `test_the_reload_request_shape_is_still_validated_at_construction` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Reword the `masked_fields` sentence to name the candidate build. | It names the removed DTO. | `REQ-003`; AC-3 | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` `ConfigReloadRequest.masked_fields` (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/config_section_builders.py` | `_get_list` enforces the `masked_fields` list rule. | `REQ-002` |
| `scripts/agent/commands/cmd_config.py` | The only production caller. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): no `ConfigReloadRequest` or `_req_to_dict` match in `scripts`, `tests`, `docs`.
- `AC-2` (`REQ-002`): reload tests pass, including a non-list `masked_fields` rejection through `apply_config_dict`.
- `AC-3` (`REQ-003`): the document sentence names no removed symbol.

## Tests
- (`REQ-002`) Non-list `masked_fields` rejection and range rejections through `apply_config_dict`.

## Documentation Impact
Update the `masked_fields` statement (`REQ-003`) and regenerate the generated reference tables.

## Assumptions
- The DTO shape rules are unreachable from `/reload` or enforced by the candidate build: probed `build_agent_config` with `masked_fields` as a string, integer, and `[1]` (all rejected with `ConfigReloadValidationError`). `llm`, `rag_tool`, `sse` wrappers exist only in the DTO; the DTO flattened them before `apply_config_dict`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/config_reload.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/services/test_config_reload.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_transaction.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/services/test_config_pending_state.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B check: `/reload` never passes through the removed code, so no validation on its path changes. Compatibility impact: internal API removal only.

## Implementation steps
1. **Phase 1: Remove the entry point**
   - [ ] Delete the two methods and import (`REQ-001`; `scripts/agent/services/config_reload.py`)
2. **Phase 2: Remove the DTO**
   - [ ] Delete the class and unused imports (`REQ-001`; `scripts/agent/services/models.py`)
3. **Phase 3: Move tests**
   - [ ] Rewrite behavior tests (`REQ-002`; `tests/agent/services/test_config_reload.py`)
   - [ ] Delete DTO tests (`REQ-002`; `tests/agent/services/test_config_reload_transaction.py`, `tests/agent/services/test_config_pending_state.py`)
4. **Phase 4: Update the document**
   - [ ] Reword the sentence (`REQ-003`; `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`)

### Release units
**Unit**: remove-reload-request | **Phases**: 1, 2, 3 | **Reason**: the module and tests import the class the second phase deletes.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/services/` | Unit | `uv run pytest tests/agent -n logical -q` | Pass | `tests/agent` 5922 passed |

## Risks
- **Risk**: A rejection loses coverage with the DTO tests. → **Mitigation**: Range and `masked_fields` rejections move to `apply_config_dict`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the entry point | Completed | — | 20261225-171814 |  |
| 2 | Remove the DTO | Completed | — | 20261225-171814 |  |
| 3 | Move tests | Completed | — | 20261225-171814 |  |
| 4 | Update the document | Completed | — | 20261225-171814 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-171523_01_scripts_agent_services_config_reload.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-171523_02_scripts_agent_services_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-171523_06_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164425_reloadreq001_remove-test-only-reload.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-171517
- **Evidence revision**: 6729e29ef84dca724319c025fcd0dad61e2304a4
- **Related target files**: `scripts/agent/services/config_reload.py`, `scripts/agent/services/models.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_transaction.py`, `tests/agent/services/test_config_pending_state.py`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Step 3 | `scripts/agent/services/config_reload.py` | 1 | AC-1 | `tests/agent/services/test_config_reload.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `scripts/agent/services/config_reload.py` | 1 | AC-1 | `tests/agent/services/test_config_reload.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `scripts/agent/services/models.py` | 2 | AC-1 | `tests/agent/services/test_config_reload_transaction.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `tests/agent/services/test_config_reload.py` | 3 | AC-2 | `tests/agent/services/test_config_reload.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `tests/agent/services/test_config_reload_transaction.py` | 3 | AC-2 | `tests/agent/services/test_config_reload_transaction.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `tests/agent/services/test_config_pending_state.py` | 3 | AC-2 | `tests/agent/services/test_config_pending_state.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; Step 3 | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 4 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-171523 -->
