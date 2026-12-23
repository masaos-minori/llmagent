## Goal
- The unused `shared/events.py` module is gone.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply after the frozen plans that share files: mcpboot004 (check_docstrings_baseline.txt); mcpcall003 (shared_02_02_types_and_protocols-tool-and-execution-dto.md); mcpcall005 (shared_02_02_types_and_protocols-tool-and-execution-dto.md).

## Background
- `rg` for the module and its two event types finds only the module, documents, a checker baseline, and its test; the docstring says it has no consumers.

## Problem
Dead module.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the module, its test, its baseline line, and its document text.

## Requirements
- `REQ-001`: The module, test, and baseline line are deleted.
- `REQ-002`: The shared documents no longer mention the event types.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/events.py` | Delete: the module. | No production importer. | REQ-001; AC-1 | `rg 'ArtifactEvent/RetryEvent' scripts` (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/shared/test_events.py` | Delete: its test. | Tests a removed module. | REQ-001; AC-1 | `from shared.events import ArtifactEvent` (checked in Step 2) | `tests/shared/test_events.py` | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: delete the `shared/events.py` line. | The file no longer exists. | REQ-001; AC-1 | baseline entry (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify: delete section 8. | It documents the removed types. | REQ-002; AC-2 | `ArtifactEvent` section (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/40_shared/shared_02_03_types_and_protocols-reference.md` | Modify: drop `ArtifactEvent` from the TypedDict example. | The type is removed. | REQ-002; AC-2 | Choosing a Type Kind (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/40_shared/shared_00_document-guide.md` | Modify: delete the `ArtifactEvent` guidance item and renumber. | The type is removed. | REQ-002; AC-2 | Guidance for Safe AI Use (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.importlinter` | Layering unchanged | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'shared\.events|shared/events' scripts tests tools` returns nothing.
- `AC-2` (`REQ-002`): `rg 'ArtifactEvent|RetryEvent' docs/40_shared` returns nothing.

## Tests
- Full suite.

## Documentation Impact
Three shared documents.

## Assumptions
- No external consumer imports the module.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/events.py` | Delete | Low | N/A | N/A | rsynced |
| `tests/shared/test_events.py` | Delete | Low | N/A | N/A | rsynced |
| `tools/check_docstrings_baseline.txt` | Modify | Low | N/A | N/A | not applicable |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/40_shared/shared_02_03_types_and_protocols-reference.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/40_shared/shared_00_document-guide.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Pure deletion.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/shared/events.py`, `tests/shared/test_events.py`, `tools/check_docstrings_baseline.txt`)
2. **Phase 2: Documentation**
   - [ ] Bring the documents in step (REQ-002; `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_02_03_types_and_protocols-reference.md`, `docs/40_shared/shared_00_document-guide.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: the documents would name removed or moved code if the phases landed separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest  | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A broken section cross-reference → **Mitigation**: Search for the section anchor before deleting.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-024846 |  |
| 2 | Documentation | Completed | — | 20261224-024846 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004535_01_scripts_shared_events.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004535_02_tests_shared_test_events.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004535_03_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004535_04_docs_40_shared_shared_02_02_types_and_protocols-tool-and-execution-dto.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004535_05_docs_40_shared_shared_02_03_types_and_protocols-reference.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-004535_06_docs_40_shared_shared_00_document-guide.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000305_shared001_delete-unused-events-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003133
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/shared/events.py`, `tests/shared/test_events.py`, `tools/check_docstrings_baseline.txt`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/40_shared/shared_02_03_types_and_protocols-reference.md`, `docs/40_shared/shared_00_document-guide.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/events.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_events.py` | 1 | AC-1 | `tests/shared/test_events.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tools/check_docstrings_baseline.txt` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_02_03_types_and_protocols-reference.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/40_shared/shared_00_document-guide.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004535 -->
