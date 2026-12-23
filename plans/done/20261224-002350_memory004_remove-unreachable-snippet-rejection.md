## Goal
- Filtered snippet results always carry text, and callers have no rejection branch.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: N/A: none.

## Background
- The only constructor always passes a string and no reason; no memory code reads the reason.

## Problem
Callers carry branches for an impossible state.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Tighten `FilteredSnippet` to required text, drop `reason`, and remove the unreachable branches.

## Requirements
- `REQ-001`: `FilteredSnippet.text` is `str`, the `reason` field is gone, and no caller tests for a missing text.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/snippet_filter.py` | Modify: type `text` as `str`, remove `reason`, and drop the rejection wording from the `filter_pii` docstring. | The state cannot occur. | REQ-001; AC-1 | filter_pii is the only constructor (checked in Step 2) | `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify: remove the `filtered.text is None` return and the refused-snippets wording. | Unreachable branch. | REQ-001; AC-1 | _try_extract_from_message (checked in Step 2) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify: assign `filtered.text` directly in `_snippet_text`. | Unreachable fallback. | REQ-001; AC-1 | MemoryInjectionService._snippet_text (checked in Step 2) | `tests/agent/memory/test_injection.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/memory/test_memory_injection_security.py` | Asserts the returned text is a string | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): mypy passes, `rg -n -e 'text is None' -e reason scripts/agent/memory/snippet_filter.py` finds nothing, and the filter and injection tests pass.

## Tests
- `tests/agent/memory/test_snippet_filter.py`
- `tests/agent/memory/test_memory_injection_security.py`
- `tests/agent/memory/test_injection.py`
- `tests/agent/memory/test_memory_extract.py`

## Documentation Impact
None: generated reference rows do not change.

## Assumptions
- No consumer outside memory reads `reason`.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/snippet_filter.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/memory/extract.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/memory/injection.py` | Modify | Low | N/A | N/A | rsynced |

## Design
Type tightening only; redaction patterns are untouched.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001; `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/injection.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/agent/memory/test_snippet_filter.py tests/agent/memory/test_memory_injection_security.py tests/agent/memory/test_injection.py tests/agent/memory/test_memory_extract.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A future filter wants to reject a snippet → **Mitigation**: Reintroduce it with that filter

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-015408 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003936_01_scripts_agent_memory_snippet_filter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003936_02_scripts_agent_memory_extract.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003936_03_scripts_agent_memory_injection.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235109_memory004_remove-unreachable-snippet-rejection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002350
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/injection.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/snippet_filter.py` | 1 | AC-1 | `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/extract.py` | 1 | AC-1 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/injection.py` | 1 | AC-1 | `tests/agent/memory/test_injection.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003936 -->
