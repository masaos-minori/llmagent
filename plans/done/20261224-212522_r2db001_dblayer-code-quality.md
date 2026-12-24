## Goal
- DB maintenance code uses pathlib, with smaller functions.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: none.
- **Dependencies**: N/A: none

## Background
Sites were measured with ruff and an AST line count; see the source Issue.

## Problem
Long functions, idiom gaps, and dropped exception causes listed in the source Issue.

## Reason for Change
The owner asked to split long functions, apply Python idiom and type hints, make error handling explicit, and merge small files.

## Implementation Intent
Extract private helpers, chain causes, apply idiom, name constants; keep behavior.

## Requirements
- `REQ-001`: Each listed site is resolved or recorded as intentionally unchanged, with no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/helper.py` | Refactor helper.py | Apply the flatter idiom. Narrow `Any` where a concrete type exists. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/db` | Verified |
| `scripts/db/rag_consistency.py` | Refactor rag_consistency.py | Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/db` | Verified |
| `scripts/db/recovery.py` | Refactor recovery.py | Split the long function. Use pathlib. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/db` | Verified |
| `scripts/db/recovery_drill.py` | Refactor recovery_drill.py | Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/db` | Verified |
| `scripts/db/session_consistency.py` | Refactor session_consistency.py | Split the long function. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/db` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/helper.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests/db` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests/db`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Implementation result: all listed changes applied.
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/helper.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/db/rag_consistency.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/db/recovery.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/db/recovery_drill.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/db/session_consistency.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: none.

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor helper.py (`scripts/db/helper.py`; REQ-001)
   - [x] Refactor rag_consistency.py (`scripts/db/rag_consistency.py`; REQ-001)
   - [x] Refactor recovery.py (`scripts/db/recovery.py`; REQ-001)
   - [x] Refactor recovery_drill.py (`scripts/db/recovery_drill.py`; REQ-001)
   - [x] Refactor session_consistency.py (`scripts/db/session_consistency.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/db -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD fb87250b3 |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A refactor changes behavior → **Mitigation**: keep messages, exception types, and ordering; run the existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refactor | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Deployment and verification | Completed | 2026-12-24 | 2026-12-24 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261224-212523_01_scripts_db_helper.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212523_02_scripts_db_rag_consistency.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212523_03_scripts_db_recovery.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212523_04_scripts_db_recovery_drill.py.md | 1 | Procedure | Completed | — | — |
| 20261224-212523_05_scripts_db_session_consistency.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205529_r2db001_dblayer-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-212522
- **Evidence revision**: 2c736be90b5f022f54f5176e8a211eb8f2cb78db
- **Related target files**: `scripts/db/helper.py`, `scripts/db/rag_consistency.py`, `scripts/db/recovery.py`, `scripts/db/recovery_drill.py`, `scripts/db/session_consistency.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/db/helper.py` | 1 | AC-1 | `tests/db` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/rag_consistency.py` | 1 | AC-1 | `tests/db` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/recovery.py` | 1 | AC-1 | `tests/db` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/recovery_drill.py` | 1 | AC-1 | `tests/db` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/session_consistency.py` | 1 | AC-1 | `tests/db` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-212523 -->
