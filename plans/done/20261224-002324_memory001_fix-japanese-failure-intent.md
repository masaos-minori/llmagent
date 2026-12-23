## Goal
- Japanese queries about a failure receive the unresolved-failure boost.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: N/A: none.

## Background
- `_QUERY_INTENT_PATTERN` in `scoring.py` contains the Simplified Chinese word, while `extract.py` uses the Japanese one.

## Problem
A query about a failure gets no unresolved-failure boost.

## Reason for Change
It is a ranking defect found during the memory review.

## Implementation Intent
Replace the Simplified Chinese word in the query intent pattern with the Japanese word and lock it with a scoring test.

## Requirements
- `REQ-001`: The query intent pattern matches the Japanese word for failure that `extract.py` uses, and no longer carries the Simplified Chinese form.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/scoring.py` | Modify: replace the Simplified Chinese word for failure in `_QUERY_INTENT_PATTERN` with the Japanese word. | Japanese queries miss the boost. | REQ-001; AC-1 | _QUERY_INTENT_PATTERN; extract.py Japanese evidence pattern (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify: add a scoring case where a Japanese failure query boosts an unresolved failure event. | No test covers the Japanese word. | REQ-001; AC-1 | imports of agent.memory.scoring.score (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/extract.py` | Holds the Japanese form of the word | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `score()` for an unresolved failure event is higher by the resolution boost when the query holds the Japanese word.

## Tests
- `tests/agent/memory/test_memory_retriever.py`

## Documentation Impact
None.

## Assumptions
- The Chinese form has no intended user.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/scoring.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low | N/A | N/A | rsynced |

## Design
One-word edit in the regular expression; no other alternative of the pattern changes.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001; `scripts/agent/memory/scoring.py`, `tests/agent/memory/test_memory_retriever.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/agent/memory/test_memory_retriever.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A query in Chinese loses the boost → **Mitigation**: Accepted: the project's supported languages are Japanese and English

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-015332 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003841_01_scripts_agent_memory_scoring.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235106_memory001_fix-japanese-failure-intent.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002324
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/agent/memory/scoring.py`, `tests/agent/memory/test_memory_retriever.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/scoring.py` | 1 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_retriever.py` | 1 | AC-1 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003841 -->
