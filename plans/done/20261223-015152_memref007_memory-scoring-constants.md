## Goal
- Give each scoring factor its own named constant and take the recency window default from the shared default.

## Priority
Low

## Scope
- **In-Scope**: Add a recurrence cap constant and a branch-match constant, and use `MEMORY_RECENCY_DAYS` for the default window.
- **Out-of-Scope**: Weight tuning and any change of a numeric score.
- **Dependencies**: N/A: none

## Background
Verification on 2026-12-23 confirmed the Issue. The shared cap was written down in a comment, so this is a naming change.

## Problem
`score` caps the recurrence factor with `_RECENCY_MAX_BOOST`, `_RECENCY_DAYS` restates `shared.memory_defaults.MEMORY_RECENCY_DAYS`, and the branch bonus is an unnamed addition.

## Reason for Change
Changing the recency weight silently changes the recurrence cap.

## Implementation Intent
Add `_RECURRENCE_MAX_BOOST` and `_BRANCH_MATCH_BOOST` and replace `_RECENCY_DAYS` with the shared default.

## Requirements
- `REQ-001`: The recurrence cap and the branch bonus each have their own constant; `_RECENCY_MAX_BOOST` bounds recency only.
- `REQ-002`: The default recency window is `MEMORY_RECENCY_DAYS`.
- `REQ-003`: Scores for existing inputs are bit-identical.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/scoring.py` | Add the two constants, define the branch bonus as `_CONTEXT_MATCH_BOOST + 0.05`, and replace `_RECENCY_DAYS` with the imported default. | One constant bounds two factors and a default is duplicated. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/memory/scoring.py` `recurrence = min(event.recurrence * _RECURRENCE_BOOST, _RECENCY_MAX_BOOST)`, `_RECENCY_DAYS = 7.0`, `context = _CONTEXT_MATCH_BOOST + 0.05` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/memory_defaults.py` | Owns `MEMORY_RECENCY_DAYS`. | `REQ-002` |
| `tests/agent/memory/test_memory_retriever.py` | Scoring tests that must pass unchanged. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `rg -n "_RECENCY_DAYS = |\+ 0\.05" scripts/agent/memory/scoring.py` shows the addition only in the constant definition.
- `AC-2` (`REQ-003`): The scoring and retriever tests pass unchanged.

## Tests
- `REQ-003`: Existing tests; no new test for a naming change.

## Documentation Impact
N/A: no document names the constants; the `recency_boost` docstring that the generated reference quotes is unchanged.

## Assumptions
- The branch constant must be written as the sum: `0.1 + 0.05` is not bit-equal to the literal `0.15`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/scoring.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A: one source file. The only importers use `score` and `recency_boost`, whose signatures do not change.

## Implementation steps
1. **Phase 1: Constants**
   - [ ] Add the constants and use the shared default (`REQ-001`, `REQ-002`, `REQ-003`; `scripts/agent/memory/scoring.py`)
2. **Phase 2: Verification**
   - [ ] Run the validation plan; `deploy.sh` rsyncs the file, and deploying is the user's decision after commit and push (`REQ-003`; `scripts/agent/memory/scoring.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/test_memory_retriever.py` | Unit | `uv run pytest tests/agent/memory/test_memory_retriever.py` | All pass | 67 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: Writing the branch bonus as `0.15` changes scores in the last bit. → **Mitigation**: Define it as the sum.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Name the constants | Completed | — | 20261223-153807 |  |
| 2 | Run validation and deployment check | Completed | — | 20261223-153807 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-152538_1_scripts_agent_memory_scoring.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003121_memref007_memory-scoring-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-015152
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/memory/scoring.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/agent/memory/scoring.py` | 1, 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `scripts/agent/memory/scoring.py` | 1, 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-003 | Issue Constraints | `scripts/agent/memory/scoring.py` | 1, 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-152538 -->
