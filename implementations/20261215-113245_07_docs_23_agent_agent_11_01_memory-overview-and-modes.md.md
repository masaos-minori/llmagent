## Goal
Remove the session-start injection claim from `agent_11_01` (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the Key Constraints sentence at line 68. English only.

## Assumptions
- Owner decision of 2026-12-15 (wire the layer) and the answers recorded in the wiring Plan: the per-turn consumer is `ConversationStateManager.handle_memory_injection`, shared by the Orchestrator and the workflow engine adapter.
- The removed legacy step is recoverable with `git show 34e285b12^:scripts/agent/conversation_state_manager.py`; `agent_11_01:97-103` documents its degraded-state behavior.
- Procedures of this Plan are gated on the wiring Plan; the owner clears the marker in each Notes cell.
- Documentation-only row; edit through `skills/python-documentation/SKILL.md`.

## Design decisions
- Keep the per-turn claim and the reduction-order sentence identical to `agent_07_08`.

## Alternatives considered
N/A: wording.

## Implementation
### Target file
`docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Procedure
1. Edit line 68 to describe only the per-turn path. 2. Run the doc gates.

### Method
Do not touch the reduction-order sentence.

### Details
Line `agent_11_01...:68`.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- No session-start injection claim remains; the doc gates pass.

## Out of Scope
- `REDUCTION_ORDER`, protected categories, the classifier, `/context`, the label `source="memory_injection"`, trimming in `injection.py`, the counters, the construction.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the sentence | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the injector reads the optional `AppServices.memory` attribute that Plan adds |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the injector reads the optional `AppServices.memory` attribute that Plan adds |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261214-192208_memrev008_address-unreachable-budget-stage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-111037_memrev008_address-unreachable-budget-stage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-113245
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`
