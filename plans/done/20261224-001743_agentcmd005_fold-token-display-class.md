## Goal
- The single-use TokenDisplay layer is folded into _ContextMixin.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Implement after the agentboot plans that regenerate the manifest; before agentcmd003.

## Background
- `rg -n TokenDisplay scripts tests registry tools` finds only `cmd_context.py` and the manifest.

## Problem
A layer with no purpose.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Move _print_token_line into _ContextMixin and delete the class.

## Requirements
- `REQ-001`: TokenDisplay is removed and /context output is unchanged.
- `REQ-002`: The manifest and generated reference match the source.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_context.py` | Modify: move _print_token_line into _ContextMixin and delete TokenDisplay. | It has one subclass and no other user. | REQ-001; AC-1 | rg TokenDisplay scripts tests (checked in Step 2) | `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py` | Verified |
| `registry/manifests/agent_api.yaml` | Modify: regenerate the manifest without the class. | The class is removed. | REQ-002; AC-2 | name: TokenDisplay (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify: re-render the reference table from the manifest. | It lists the class. | REQ-002; AC-2 | TokenDisplay row (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/registry.py` | Composes _ContextMixin. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): rg -n TokenDisplay scripts tests registry finds nothing and the context command tests pass.
- `AC-2` (`REQ-002`): uv run python tools/generate_reference_table.py --check passes.

## Tests
- tests/agent/commands/test_agent_cmd_context.py
- tests/agent/commands/test_cmd_context_refactor.py

## Documentation Impact
Generated reference only; ADR-019 history entries stay.

## Assumptions
- _token_source_label stays a module function.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_context.py` | Modify | Low | N/A | N/A | rsynced |
| `registry/manifests/agent_api.yaml` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Method move without change.

## Implementation steps
1. **Phase 1: Fold**
   - [ ] Move the method. (REQ-001; `scripts/agent/commands/cmd_context.py`)
2. **Phase 2: Regenerate**
   - [ ] Manifest and reference. (REQ-002; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | uv run pytest tests/agent/commands/test_agent_cmd_context.py tests/agent/commands/test_cmd_context_refactor.py -q | all pass | not run at plan time |
| changed files | Static | uv run python tools/run_validation_gates.py | no new finding | not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: The method order changes resolution. → **Mitigation**: No other class defines the method.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Fold | Completed | — | 20261224-015315 |  |
| 2 | Regenerate | Completed | — | 20261224-015315 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003813_01_scripts_agent_commands_cmd_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003813_02_registry_manifests_agent_api.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003813_03_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234950_agentcmd005_fold-token-display-class.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001743
- **Evidence revision**: f380b284440ad791ddfbdeba2111b9a5d6fa2048
- **Related target files**: `scripts/agent/commands/cmd_context.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_context.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/commands/test_cmd_context_refactor.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `registry/manifests/agent_api.yaml` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003813 -->
