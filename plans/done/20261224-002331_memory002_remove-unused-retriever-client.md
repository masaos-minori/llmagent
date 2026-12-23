## Goal
- `HybridRetriever` no longer accepts or stores an embedding client it never reads.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: Implement after plan agentboot003, which also edits `scripts/agent/factory.py`.

## Background
- `rg -n 'retriever\.embed_client|\.embed_client\b' scripts tests` finds only the assignment.

## Problem
Dead constructor parameter.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the constructor parameter, the attribute, the import, and the factory argument.

## Requirements
- `REQ-001`: `HybridRetriever` has no `embed_client` parameter or attribute, and the factory passes none.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify: remove the `embed_client` parameter, attribute, and the `EmbeddingClient` import. | The attribute is never read. | REQ-001; AC-1 | rg embed_client scripts tests tools: only the assignment (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/factory.py` | Modify: stop passing `embed_client` to `HybridRetriever`. | The parameter is removed. | REQ-001; AC-1 | HybridRetriever( call in _build_memory_services (checked in Step 2) | `tests/agent/test_agent_factory.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/services.py` | Confirms the client is reached through the services facade, not the retriever | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'embed_client' scripts/agent/memory/retriever.py` finds nothing and mypy passes.

## Tests
- `tests/agent/memory/test_memory_retriever.py`
- `tests/agent/test_agent_factory.py`

## Documentation Impact
None: the generated reference shows only the class name.

## Assumptions
- No test passes `embed_client` to the retriever constructor.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/factory.py` | Modify | Low | N/A | N/A | rsynced |

## Design
Pure removal; the factory keeps building the client for ingestion, injection, and the facade.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001; `scripts/agent/memory/retriever.py`, `scripts/agent/factory.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/agent/memory/test_memory_retriever.py tests/agent/test_agent_factory.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A caller outside scripts and tests passes the argument → **Mitigation**: Repository-wide search found none

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-015339 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003855_01_scripts_agent_memory_retriever.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003855_02_scripts_agent_factory.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235107_memory002_remove-unused-retriever-client.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002331
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/factory.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/retriever.py` | 1 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/factory.py` | 1 | AC-1 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003855 -->
