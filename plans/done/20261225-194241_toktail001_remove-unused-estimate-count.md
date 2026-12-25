## Goal
- Delete the unused estimating token counter.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: `shared/token_estimation.py`, budget logic in `scripts/agent`, configuration keys.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`get_token_count()` has no production caller and is fail-open next to the fail-closed counters.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Delete the function, its private helpers and the unused imports; describe only the exact counters.

## Requirements
- `REQ-001`: `get_token_count`, `_WarnOnce` and `_warn_tokenize_unavailable` no longer exist.
- `REQ-002`: The exact counters keep behavior, signatures and failure codes; response parsing stays covered through `get_exact_token_count()`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/token_counter.py` | Modify: remove the estimating counter and its helpers; rewrite the docstrings. | Unused fail-open counter beside the fail-closed ones. | `REQ-001`, `REQ-002` | `get_token_count`, `_WarnOnce` (checked in Step 2) | `tests/shared/test_token_counter.py` | Verified |
| `tests/shared/test_token_counter.py` | Modify: delete the tests of the removed function; move parsing cases to the exact counter. | Imports removed names. | `REQ-001`, `REQ-002` | imports `get_token_count` (checked in Step 2) | itself | Verified |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Modify: describe only the exact counters in the token counter section. | The section describes a fallback no production path performs. | `REQ-001` | section 5 (checked in Step 2) | documentation gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/token_estimation.py` | Where estimates live. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n -w 'get_token_count|_WarnOnce' scripts tests docs` returns nothing.
- `AC-2` (`REQ-002`): `tests/shared/test_token_counter.py` and `tests/agent` pass.

## Tests
`uv run pytest tests/shared/test_token_counter.py tests/agent -q` (`REQ-001`).

## Documentation Impact
The token counter section of the shared runtime document.

## Assumptions
- No out-of-tree caller exists.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/token_counter.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/shared/test_token_counter.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
Delete the function, its private helpers and the unused imports; describe only the exact counters.

## Implementation steps
1. **Phase 1: token_counter.py**
   - [ ] Update `scripts/shared/token_counter.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_token_counter.py**
   - [ ] Update `tests/shared/test_token_counter.py` as its target row states (`REQ-001`, `REQ-002`)
3. **Phase 3: shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md**
   - [ ] Update `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` as its target row states (`REQ-001`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/shared/token_counter.py` | Unit | `uv run pytest tests/shared/test_token_counter.py tests/agent -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: Parsing coverage is lost. → **Mitigation**: The cases move to the exact counter, which stays fail-closed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `token_counter.py` | Completed | — | 20261225-194433 |  |
| 2 | Update `test_token_counter.py` | Completed | — | 20261225-194433 |  |
| 3 | Update `shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | Completed | — | 20261225-194433 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-194246_01_scripts_shared_token_counter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-194246_03_docs_40_shared_shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-170228_toktail001_remove-unused-estimate-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-194241
- **Evidence revision**: 3f0192dcff08a8ac4a609ef83984e3c7c8bfcd45
- **Related target files**: `scripts/shared/token_counter.py`, `tests/shared/test_token_counter.py`, `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/shared/token_counter.py` | 1 | AC-1 | `tests/shared/test_token_counter.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/shared/token_counter.py` | 1 | AC-2 | `tests/shared/test_token_counter.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/shared/test_token_counter.py` | 2 | AC-1 | `tests/shared/test_token_counter.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/shared/test_token_counter.py` | 2 | AC-2 | `tests/shared/test_token_counter.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md` | 3 | AC-1 | `AC-1` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-194246 -->
