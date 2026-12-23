## Goal
- Work-item documents in the change set no longer make `select_cycle_tests.py` run the full suite.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: The testmon logic, the marker filter, gate selection.
- **Dependencies**: N/A: none.

## Background
`classify_path` returns `blind-input set` for every `.md` path, and a code cycle always changes its own procedure document.

## Problem
Every code cycle escalates its targeted run to the filtered full suite, which the once-per-unit run then repeats.

## Reason for Change
Test execution is the longest step of a cycle.

## Implementation Intent
Ignore `issues/`, `plans/`, and `implementations/` paths in the scope decision, and report `no test required` when nothing else changed.

## Requirements
- `REQ-001`: Paths under `issues/`, `plans/`, and `implementations/`, including `done/`, do not affect the chosen scope.
- `REQ-002`: A change set holding only such paths runs nothing and reports `no test required`, not a passed run.
- `REQ-003`: Every other `.md` file still escalates, and a clean tree behaves as before.
- `REQ-004`: The two documents and the inventory state the new rule.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/select_cycle_tests.py` | Modify `classify_path`, `decide`, and the run path for a no-test decision. | Reclassification alone falls into the empty-selection guard, which runs the full suite. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `tools/select_cycle_tests.py` `BLIND_SUFFIXES`, `classify_path`, `decide`, `detect_empty_selection` (checked in Step 2) | `tests/tools/test_select_cycle_tests.py` | Verified |
| `tests/tools/test_select_cycle_tests.py` | Modify by adding the work-item cases. | The new rule needs tests. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `tests/tools/test_select_cycle_tests.py` (checked in Step 2) | itself | Verified |
| `skills/code-implementation/workflow-edge.md` | Modify the `Cycle scope` table. | It states the blind-input set. | REQ-004; AC-4 | `skills/code-implementation/workflow-edge.md` Escalation row (checked in Step 2) | N/A: documentation | Verified |
| `rules/toolchain.md` | Modify the section 6 paragraph on the escalation. | It says the tool escalates for any invisible path. | REQ-004; AC-4 | `rules/toolchain.md` section 6 (checked in Step 2) | N/A: documentation | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the `select_cycle_tests.py` row. | It lists the rules of the tool. | REQ-004; AC-4 | `tools/TOOL_DESCRIPTIONS.md` `select_cycle_tests.py` row (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192355_wfimp001_cycle-tests-workitem-dirs.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A change set of one procedure document and one `scripts/` Python file selects by the Python file.
- `AC-2` (`REQ-002`): A change set of only work-item documents starts no pytest process and exits 0 with a `no test required` reason, also with a stale trace database.
- `AC-3` (`REQ-003`): A `docs/*.md` change still escalates, and an empty change set takes the same branch as before.
- `AC-4` (`REQ-004`): The table, section 6, and the inventory row name the ignored directories.

## Tests
- `REQ-001`, `REQ-003`: parametrized classification and decision cases with a fake runner.
- `REQ-002`: assert the runner is never called.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan proctime001 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp003 (`rules/toolchain.md`): sequencing: it comes after this Plan.
- Shared with Plan wfimp004 (`rules/toolchain.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp008 (`rules/toolchain.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp011 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp012 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp013 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/select_cycle_tests.py` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_select_cycle_tests.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `skills/code-implementation/workflow-edge.md` | Modify | Low | 8 | High (100% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low | 16 | High (98% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 145 | High (100% single author) | not applicable (not rsynced) |

## Design
`decide` first removes work-item paths from the change set. If the set was non-empty and becomes empty, return a new scope with no argv; `main` prints the reason and returns 0 without calling the runner. This is checked before the freshness rule. A mixed set continues with the remaining paths. Tests that read `plans/` from the repository carry `repo_scan`, which the delegated filter deselects.

## Implementation steps
1. **Phase 1: Add the rule, the no-test decision, and the tests**
   - [ ] Add the rule, the no-test decision, and the tests (REQ-001, REQ-002, REQ-003; `tools/select_cycle_tests.py`, `tests/tools/test_select_cycle_tests.py`)
2. **Phase 2: Update the three descriptions**
   - [ ] Update the three descriptions (REQ-004; `skills/code-implementation/workflow-edge.md`, `rules/toolchain.md`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/select_cycle_tests.py` | Unit | `uv run pytest tests/tools/test_select_cycle_tests.py -q` | pass | 21 passed |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: A test not marked `repo_scan` later reads a work-item directory and is skipped. → **Mitigation**: the once-per-unit full run still executes it.
- **Risk**: `no test required` is read as a pass. → **Mitigation**: the reason line says nothing was executed, and the edge file states it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the rule, the no-test decision, and the tests | Completed | — | 20261223-212453 |  |
| 2 | Update the three descriptions | Completed | — | 20261223-212453 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-212414_01_tools_select_cycle_tests.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-212414_02_tests_tools_test_select_cycle_tests.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-212414_03_skills_code-implementation_workflow-edge.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-212414_04_rules_toolchain.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-212414_05_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192355_wfimp001_cycle-tests-workitem-dirs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194556
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `tools/select_cycle_tests.py`, `tests/tools/test_select_cycle_tests.py`, `skills/code-implementation/workflow-edge.md`, `rules/toolchain.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Acceptance Criteria | `tools/select_cycle_tests.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_select_cycle_tests.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tools/select_cycle_tests.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_select_cycle_tests.py` | Derived from confirmed evidence |
| REQ-003 | Constraints | `tools/select_cycle_tests.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_select_cycle_tests.py` | Explicit in issue |
| REQ-001 | Acceptance Criteria | `tests/tools/test_select_cycle_tests.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_select_cycle_tests.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/tools/test_select_cycle_tests.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_select_cycle_tests.py` | Derived from confirmed evidence |
| REQ-003 | Constraints | `tests/tools/test_select_cycle_tests.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_select_cycle_tests.py` | Explicit in issue |
| REQ-004 | Documentation Impact | `skills/code-implementation/workflow-edge.md` | 2 | AC-4 | reference check | Explicit in issue |
| REQ-004 | Documentation Impact | `rules/toolchain.md` | 2 | AC-4 | reference check | Explicit in issue |
| REQ-004 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-4 | reference check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-212414 -->
