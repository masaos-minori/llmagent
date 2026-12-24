## Goal
- Memory code chains causes, uses flat conditions, and merges a single-importer helper.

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
| `scripts/agent/memory/embedding_client.py` | Refactor embedding_client.py | Merge the nested condition. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/memory/extract.py` | Refactor extract.py | Use `extend`; name the log-shape thresholds. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/memory/mapper.py` | Refactor mapper.py | Chain the `KeyError` cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/memory/scoring.py` | Refactor scoring.py | Merge the two identical branches. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/memory/write_ops.py` | Refactor write_ops.py | Combine the nested `with` statements. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/memory/retriever.py` | Refactor retriever.py | Absorb `retrieval_helpers.py`, its only importer. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/memory/retrieval_helpers.py` | Refactor retrieval_helpers.py | Delete after the merge. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/embedding_client.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests/agent` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests/agent`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/embedding_client.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/memory/extract.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/memory/mapper.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/memory/scoring.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/memory/write_ops.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/memory/retriever.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/memory/retrieval_helpers.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: none.

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor embedding_client.py (`scripts/agent/memory/embedding_client.py`; REQ-001)
   - [x] Refactor extract.py (`scripts/agent/memory/extract.py`; REQ-001)
   - [x] Refactor mapper.py (`scripts/agent/memory/mapper.py`; REQ-001)
   - [x] Refactor scoring.py (`scripts/agent/memory/scoring.py`; REQ-001)
   - [x] Refactor write_ops.py (`scripts/agent/memory/write_ops.py`; REQ-001)
   - [x] Refactor retriever.py (`scripts/agent/memory/retriever.py`; REQ-001)
   - [x] Refactor retrieval_helpers.py (`scripts/agent/memory/retrieval_helpers.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/agent -q` | No new failure | Passing at HEAD before the change |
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
| 20261224-211112_01_scripts_agent_memory_embedding_client.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211112_02_scripts_agent_memory_extract.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211112_03_scripts_agent_memory_mapper.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211112_04_scripts_agent_memory_scoring.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211112_05_scripts_agent_memory_write_ops.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211112_06_scripts_agent_memory_retriever.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211112_07_scripts_agent_memory_retrieval_helpers.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205523_r2mem001_memory-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-211110
- **Evidence revision**: fb87250b3e514dd4ab7751a9de2abe7707bad9a9
- **Related target files**: `scripts/agent/memory/embedding_client.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/mapper.py`, `scripts/agent/memory/scoring.py`, `scripts/agent/memory/write_ops.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/retrieval_helpers.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/memory/embedding_client.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/extract.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/mapper.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/scoring.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/write_ops.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/retriever.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/retrieval_helpers.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-211112 -->
