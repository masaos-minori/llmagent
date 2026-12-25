## Goal
- Move `group_turn_messages` and `reducible_units` into `context_assembly.py` and delete `history_selection_policy.py`.

## Priority
Low

## Scope
- **In-Scope**: The two functions, the module, its test imports, and the ADR-021 Implementation References entry.
- **Out-of-Scope**: Other small modules.
- **Dependencies**: N/A: none

## Background
N/A: covered by Problem

## Problem
`Explicit in code`: the module is 1743 bytes and its only production importer is `agent/context_assembly.py`. It imports only `shared.types`, is not an entry point, and ADR-021 records no decision that keeps it separate.

## Reason for Change
A separate file for two helpers adds navigation cost without an independent boundary.

## Implementation Intent
Move the code unchanged.

## Requirements
- `REQ-001`: Function names and behavior do not change after the move.
- `REQ-002`: No current document or script cites the removed path.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context_assembly.py` | Define the two functions here instead of importing them. | Merge target. | REQ-001; AC-1 | `scripts/agent/context_assembly.py` `_unprotected_units` (checked in Step 3) | `tests/agent/test_history_selection_policy.py` | Verified |
| `scripts/agent/history_selection_policy.py` | Delete the module. | Its content moved. | REQ-001; AC-1 | `scripts/agent/history_selection_policy.py` `reducible_units` (checked in Step 3) | `tests/agent/test_history_selection_policy.py` | Verified |
| `tests/agent/test_history_selection_policy.py` | Import from `agent.context_assembly`. | The import path changes. | REQ-001; AC-1 | `tests/agent/test_history_selection_policy.py` import (checked in Step 3) | itself | Verified |
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | Fold the removed Implementation References entry into the `context_assembly.py` entry. | It cites the removed path. | REQ-002; AC-2 | `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` Implementation References (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding-conditional.md` | Holds the small-file merge policy. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the moved tests, `lint-imports`, and `check_module_size.py` pass.
- `AC-2` (`REQ-002`): `rg -n 'history_selection_policy' scripts docs` returns nothing.

## Tests
- (`REQ-001`) Existing tests, import path only.
- (`REQ-002`) Reference checks in the validation gates.

## Documentation Impact
Update ADR-021 Implementation References and regenerate the reference tables.

## Assumptions
- Per-candidate owner approval: given through the user's instruction to take the recommended option for owner decisions.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context_assembly.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/history_selection_policy.py` | Delete | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_history_selection_policy.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
Owner decision (user instruction: take the recommended option): approve this merge. The candidate meets every condition of the Small-file merge policy.

## Implementation steps
1. **Phase 1: context_assembly.py**
   - [ ] Define the two functions here instead of importing them. (`REQ-001`; `scripts/agent/context_assembly.py`)
2. **Phase 2: history_selection_policy.py**
   - [ ] Delete the module. (`REQ-001`; `scripts/agent/history_selection_policy.py`)
3. **Phase 3: test_history_selection_policy.py**
   - [ ] Import from `agent.context_assembly`. (`REQ-001`; `tests/agent/test_history_selection_policy.py`)
4. **Phase 4: adr_02_02_021_agent-context-assembly-and-reduction.md**
   - [ ] Fold the removed Implementation References entry into the `context_assembly.py` entry. (`REQ-002`; `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`)

### Release units
**Unit**: merge-history-selection | **Phases**: 1, 2, 3, 4 | **Reason**: the move, the deletion, and the importers change together.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/` | Unit | `uv run pytest tests/agent -q` | Pass; diff coverage of changed lines meets the toolchain threshold | diff-cover: empty diff at plan time |

## Risks
- **Risk**: A consumer outside the searched paths uses a removed name. → **Mitigation**: mypy over `scripts/`, the full test suite, and the reference checks.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | context_assembly.py | Completed | — | 20261225-174522 |  |
| 2 | history_selection_policy.py | Completed | — | 20261225-174522 |  |
| 3 | test_history_selection_policy.py | Completed | — | 20261225-174522 |  |
| 4 | adr_02_02_021_agent-context-assembly-and-reduction.md | Completed | — | 20261225-174522 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-173313_01_scripts_agent_context_assembly.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-173313_02_scripts_agent_history_selection_policy.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-173313_03_tests_agent_test_history_selection_policy.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-173313_04_docs_10_adr_adr_02_02_021_agent-context-assembly-and-reduction.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164428_histmerge001_merge-history-selection-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-173106
- **Evidence revision**: b0385375f1c0d7755ca5a858f568e05ffcfc1b7a
- **Related target files**: `scripts/agent/context_assembly.py`, `scripts/agent/history_selection_policy.py`, `tests/agent/test_history_selection_policy.py`, `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Step 3 | `scripts/agent/context_assembly.py` | 1 | AC-1 | `tests/agent/test_history_selection_policy.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `scripts/agent/history_selection_policy.py` | 2 | AC-1 | `tests/agent/test_history_selection_policy.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `tests/agent/test_history_selection_policy.py` | 3 | AC-1 | `tests/agent/test_history_selection_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | 4 | AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-173313 -->
