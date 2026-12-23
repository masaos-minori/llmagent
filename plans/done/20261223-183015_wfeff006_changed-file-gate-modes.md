## Goal
- The fast gate run scopes `check_test_taxonomy` and the archived-status check to changed files.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Gate selection rules, `check_mock_patch_targets`, checkers under 2 s.
- **Dependencies**: N/A: none. `tools/TOOL_DESCRIPTIONS.md` is also a row of the wfeff004 and wfeff005 Plans; the edits are in different table rows.

## Background
`check_mock_patch_targets` saves only 1.9 s end to end and cannot be scoped safely when a source module changes.

## Problem
Both read every file on every matching change: 5.1 s and 4.4 s standalone.

## Reason for Change
Measured fast-gate time is 12.0 s for a 30-file change and 6.3 s without the two.

## Implementation Intent
Give each of the two checkers a changed-file option and keep the full commands in full mode, hooks, and CI.

## Requirements
- `REQ-001`: `check_test_taxonomy.py --changed PATH...` scans only the named test modules, and everything when `pyproject.toml`, the checker, or its baseline is named.
- `REQ-002`: `check_workitem_structure.py --archived-status --file PATH...` judges only the named archived documents with the same baselines.
- `REQ-003`: Fast mode uses the scoped commands; full mode, hooks, and CI keep the full scan.
- `REQ-004`: The gate time before and after is recorded and the documents state the commands.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_test_taxonomy.py` | Modify the argument parser and `main` for `--changed`. | It always scans all of `tests/`. | REQ-001; AC-1, AC-2 | `tools/check_test_taxonomy.py` `scan_modules`, `find_findings` (checked in Step 3) | `tests/tools/test_check_test_taxonomy.py` | Verified |
| `tools/check_workitem_structure.py` | Modify the `--archived-status` branch to honour `--file`. | The branch ignores it. | REQ-002; AC-1, AC-2 | `tools/check_workitem_structure.py` `main`, `find_archived_status_findings`; `tools/_workitem_archived_check.py` (checked in Step 3) | `tests/tools/test_check_workitem_structure.py` | Verified |
| `tools/_validation_gate_defs.py` | Modify the two gates and add an optional full-mode command to `Gate`. | A gate has one command for both modes. | REQ-003; AC-3 | `tools/_validation_gate_defs.py` `Gate`, `check_test_taxonomy`, `check_archived_status` (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tools/run_validation_gates.py` | Modify command selection to use the full-mode command in full mode. | It runs `gate.command` in both modes. | REQ-003; AC-3 | `tools/run_validation_gates.py` `_expand_changed_files`, `_run_gates` (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tests/tools/test_check_test_taxonomy.py` | Modify by adding scoped cases. | The option needs tests. | REQ-001; AC-1, AC-2 | `tests/tools/test_check_test_taxonomy.py` (checked in Step 3) | itself | Verified |
| `tests/tools/test_check_workitem_structure.py` | Modify by adding scoped archive cases. | The option needs tests. | REQ-002; AC-1, AC-2 | `tests/tools/test_check_workitem_structure.py` (checked in Step 3) | itself | Verified |
| `tests/tools/test_run_validation_gates.py` | Modify by adding fast and full command cases. | Mode selection needs tests. | REQ-003; AC-3 | `tests/tools/test_run_validation_gates.py` (checked in Step 3) | itself | Verified |
| `rules/tool-gates.md` | Modify the two checker rows. | The commands change. | REQ-004; AC-4 | `rules/tool-gates.md` "When to run which tool" (checked in Step 3) | N/A: instruction file | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the two checker rows. | The options must be documented. | REQ-004; AC-4 | `tools/TOOL_DESCRIPTIONS.md` `check_workitem_structure.py` row (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-174405_wfeff006_changed-file-gate-modes.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A fixture with a finding in a changed file is reported in scoped mode.
- `AC-2` (`REQ-002`): For a named file, scoped findings equal the full findings for that file.
- `AC-3` (`REQ-003`): Full mode runs the unscoped commands.
- `AC-4` (`REQ-004`): The fast-gate time before (12.0 s) and after is recorded and `run_validation_gates.py` passes.

## Tests
- `REQ-001`: changed test file, changed `pyproject.toml`, deleted file, non-test file under `tests/`.
- `REQ-002`: finding in a named file, finding only in another file, baselined file.
- `REQ-003`: fast and full command selection.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Timings are from this host on 2026-12-23 and serve as comparison values, not limits for other hosts.
- Overlap judged compatible: the wfeff004, wfeff005 and wfeff008 Plans edit other rows or paragraphs of `tools/TOOL_DESCRIPTIONS.md`.
- Additional file found during implementation (2026-12-23, this Plan already archived, so `amend_plan.py` refuses it): `tools/_workitem_archived_check.py` gained an `only` parameter, because filtering in `main` alone would not reduce reads. The two gates also gained patterns for their verdict inputs, `plans/done/*.md`, and the taxonomy checker and baseline.
- Measured on 2026-12-23 (4 threads, 122 changed files without the full-scan triggers): gate wall time 14.6 s before, 9.5 s after.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_test_taxonomy.py` | Modify | Medium | 3 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_workitem_structure.py` | Modify | Medium | 7 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_defs.py` | Modify | Medium | 10 | High (100% single author) | not applicable (not rsynced) |
| `tools/run_validation_gates.py` | Modify | Medium | 10 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_test_taxonomy.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_workitem_structure.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_run_validation_gates.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `rules/tool-gates.md` | Modify | Low | 22 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 141 | High (100% single author) | not applicable (not rsynced) |

## Design
Taxonomy findings are per module, and baseline entries are judged only for scanned modules, so a named-module scan reports the same findings for those modules. A deleted path in the changed list is ignored. The archived gate triggers only on `implementations/done/*.md`; the hook still covers both `done/` directories. The expected saving is up to 5.7 s; stop and report if the measured saving is under 3 s, as the Issue requires.

## Implementation steps
1. **Phase 1: Add the two options**
   - [ ] Add the two options (REQ-001, REQ-002; `tools/check_test_taxonomy.py`, `tools/check_workitem_structure.py`)
2. **Phase 2: Wire the gates**
   - [ ] Wire the gates (REQ-003; `tools/_validation_gate_defs.py`, `tools/run_validation_gates.py`)
3. **Phase 3: Add the tests**
   - [ ] Add the tests (REQ-001, REQ-002, REQ-003; `tests/tools/test_check_test_taxonomy.py`, `tests/tools/test_check_workitem_structure.py`, `tests/tools/test_run_validation_gates.py`)
4. **Phase 4: Record the timing and update the rows**
   - [ ] Record the timing and update the rows (REQ-004; `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/check_test_taxonomy.py` | Unit | `uv run pytest tests/tools/test_check_test_taxonomy.py tests/tools/test_check_workitem_structure.py tests/tools/test_run_validation_gates.py -q` | pass | 12.0 s gate run; 30, 119 and 145 tests passed |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: A scoped run hides a violation elsewhere that a full run reports. → **Mitigation**: full mode, hooks, and CI are unchanged; likelihood low.
- **Risk**: A changed input outside the named set affects a module's verdict. → **Mitigation**: the listed inputs force a full scan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two options | Completed | — | 20261223-191613 |  |
| 2 | Wire the gates | Completed | — | 20261223-191613 |  |
| 3 | Add the tests | Completed | — | 20261223-191613 |  |
| 4 | Record the timing and update the rows | Completed | — | 20261223-191613 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-185616_01_tools_check_test_taxonomy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-185616_02_tools_check_workitem_structure.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-185616_03_tools__validation_gate_defs.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-185616_04_tools_run_validation_gates.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-185616_07_tests_tools_test_run_validation_gates.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-185616_08_rules_tool-gates.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-185616_09_tools_TOOL_DESCRIPTIONS.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-174405_wfeff006_changed-file-gate-modes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-183015
- **Evidence revision**: a76b9a9883723d84d634c8e42a3e492f8d0a9ada
- **Related target files**: `tools/check_test_taxonomy.py`, `tools/check_workitem_structure.py`, `tools/_validation_gate_defs.py`, `tools/run_validation_gates.py`, `tests/tools/test_check_test_taxonomy.py`, `tests/tools/test_check_workitem_structure.py`, `tests/tools/test_run_validation_gates.py`, `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/check_test_taxonomy.py` | 1 | AC-1, AC-2 | `tests/tools/test_check_test_taxonomy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tools/check_workitem_structure.py` | 1 | AC-1, AC-2 | `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tools/_validation_gate_defs.py` | 2 | AC-3 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Required Changes | `tools/run_validation_gates.py` | 2 | AC-3 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/tools/test_check_test_taxonomy.py` | 3 | AC-1, AC-2 | `tests/tools/test_check_test_taxonomy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/tools/test_check_workitem_structure.py` | 3 | AC-1, AC-2 | `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/tools/test_run_validation_gates.py` | 3 | AC-3 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-004 | Required Changes | `rules/tool-gates.md` | 4 | AC-4 | recorded timing | Explicit in issue |
| REQ-004 | Required Changes | `tools/TOOL_DESCRIPTIONS.md` | 4 | AC-4 | recorded timing | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-185616 -->
