## Goal
- Read a backticked dot-leading root file name as an Implementation step citation.

## Priority
High

## Scope
- **In-Scope**: The citation pattern of the two readers and one test per reader.
- **Out-of-Scope**: Plan and procedure formats; archived Plans; other path patterns, including the slash requirement of `check_evidence_freshness.py`; the append tool's other checks.
- **Dependencies**: N/A: none

## Background
The layerdoc001 Plan, whose first target is `.importlinter`, could not be closed by the tools and was closed by hand.

## Problem
`PATH_RE` and `_PATH_RE` require a slash or a character before the extension dot, so `.importlinter` and `.gitignore` are not citations. `finish_plan_procedures.py` then reports `no phase cites this row` and the traceability table has no step.

## Reason for Change
A valid Plan cannot be closed.

## Implementation Intent
Add one alternative for a dot-leading name to each pattern and keep the existing alternatives unchanged.

## Requirements
- `REQ-001`: `append_plan_work_items.py` reads a backticked dot-leading file name as a citation.
- `REQ-002`: `generate_requirement_traceability.py` reads a backticked dot-leading file name as a citation.
- `REQ-003`: Citations that were read before are read the same way.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/append_plan_work_items.py` | Modify `PATH_RE` and its comment. | It does not match `.importlinter`. | REQ-001, REQ-003 / AC-1, AC-3 | `tools/append_plan_work_items.py` `PATH_RE` = a slash or a non-empty stem before the extension (checked in Step 3) | `tests/tools/test_append_plan_work_items.py` | Verified |
| `tests/tools/test_append_plan_work_items.py` | Add a dot-leading citation test. | Regression coverage for REQ-001. | REQ-001 / AC-1 | `tests/tools/test_append_plan_work_items.py` `test_a_repository_root_file_citation_maps_the_row_to_its_phase` covers `pyproject.toml` only (checked in Step 3) | itself | Verified |
| `tools/generate_requirement_traceability.py` | Modify `_PATH_RE` and its comment. | It does not match `.importlinter`. | REQ-002, REQ-003 / AC-2, AC-3 | `tools/generate_requirement_traceability.py` `_PATH_RE` (checked in Step 3) | `tests/tools/test_generate_requirement_traceability.py` | Verified |
| `tests/tools/test_generate_requirement_traceability.py` | Add a dot-leading citation test. | Regression coverage for REQ-002. | REQ-002 / AC-2 | `tests/tools/test_generate_requirement_traceability.py` `test_a_root_level_file_cited_in_a_phase_is_mapped` covers no dot-leading name (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/generate_procedures_from_spec.py` | Imports `parse_phase_citations`. | REQ-001 |
| `tools/generate_workitem.py` | Imports `parse_phase_citations`. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): a phase citing `.importlinter` maps that row to the phase in `parse_phase_citations`.
- `AC-2` (`REQ-002`): a traceability run over a Plan with a `.importlinter` target row gives it its phase number.
- `AC-3` (`REQ-003`): `uv run pytest tests/tools/test_append_plan_work_items.py tests/tools/test_generate_requirement_traceability.py` passes, including the existing non-citation test.

## Tests
Unit tests in the two listed test files (REQ-001, REQ-002, REQ-003).

## Documentation Impact
N/A: no documented behavior changes.

## Assumptions
- Consumers look citations up by exact target-row path, so an extra key cannot change a verdict unless it equals a target row.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/append_plan_work_items.py` | Modify | Low | 8 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_append_plan_work_items.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tools/generate_requirement_traceability.py` | Modify | Low | 6 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_generate_requirement_traceability.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |

## Design
Add the alternative `\.[A-Za-z0-9_-]+` (a whole backticked token starting with a dot) to both patterns. The existing alternatives stay. The hyphen and underscore cover names such as `.git-blame-ignore-revs`. A bare extension such as `.py` in prose also matches; this is harmless because every consumer (`append_plan_work_items.py`, `generate_workitem.py`, `generate_procedures_from_spec.py`, `generate_requirement_traceability.py`) looks up target-row paths only. The two patterns stay separate: sharing them would touch a third module. Fallout check: module size not affected (a few bytes); skill size not affected: no instruction file; pinned counts not affected; tool inventory and generated blocks not affected: no tool added or removed.

## Implementation steps
1. **Phase 1: Append tool and its test**
   - [ ] Add the failing test, then change the pattern (REQ-001, REQ-003; `tools/append_plan_work_items.py`, `tests/tools/test_append_plan_work_items.py`).
2. **Phase 2: Traceability tool and its test**
   - [ ] Add the failing test, then change the pattern (REQ-002, REQ-003; `tools/generate_requirement_traceability.py`, `tests/tools/test_generate_requirement_traceability.py`).
3. **Phase 3: Verify**
   - [ ] Run both test files, lint, types, and the validation gates (REQ-003; `tools/append_plan_work_items.py`, `tools/generate_requirement_traceability.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/append_plan_work_items.py`, `tools/generate_requirement_traceability.py` | Unit | `uv run pytest tests/tools/test_append_plan_work_items.py tests/tools/test_generate_requirement_traceability.py` | Pass | 35 passed |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | No gates selected on a clean tree |

## Risks
- **Risk**: A broader pattern reads ordinary text as a citation → **Mitigation**: Require the whole backticked token to be a dot followed by name characters; consumers look up target rows only.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Append tool and its test | Completed | — | 20261224-165506 |  |
| 2 | Traceability tool and its test | Completed | — | 20261224-165506 |  |
| 3 | Verify | Completed | — | 20261224-165506 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|---|---|---|---|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---|---|---|---|---|---|
| implementations/20261224-164543_01_tools_append_plan_work_items.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261224-164543_03_tools_generate_requirement_traceability.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-160944_wfpath001_dotfile-step-citation-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-164521
- **Evidence revision**: fbdae581c1cdbb17598e882975416e6f846ed40c
- **Related target files**: `tools/append_plan_work_items.py`, `tests/tools/test_append_plan_work_items.py`, `tools/generate_requirement_traceability.py`, `tests/tools/test_generate_requirement_traceability.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/append_plan_work_items.py` | 1, 3 | AC-1, AC-3 | `tests/tools/test_append_plan_work_items.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `tools/append_plan_work_items.py` | 1, 3 | AC-1, AC-3 | `tests/tools/test_append_plan_work_items.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/tools/test_append_plan_work_items.py` | 1 | AC-1 | `tests/tools/test_append_plan_work_items.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tools/generate_requirement_traceability.py` | 2, 3 | AC-2, AC-3 | `tests/tools/test_generate_requirement_traceability.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `tools/generate_requirement_traceability.py` | 2, 3 | AC-2, AC-3 | `tests/tools/test_generate_requirement_traceability.py` | Explicit in issue |
| REQ-002 | Required Changes | `tests/tools/test_generate_requirement_traceability.py` | 2 | AC-2 | `tests/tools/test_generate_requirement_traceability.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-164543 -->
