## Goal
- `check_workitem_traceability.py --file` reads only the documents its findings for the named files depend on.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Finding categories, the gating rule, `--plan-coverage`, `check_workitem_structure.py`.
- **Dependencies**: N/A: none.

## Background
The archive holds about 14,600 procedures and 3,800 Plans.

## Problem
`main` parses every work-item document before it filters to `--file`, so one procedure check took 7.3 s.

## Reason for Change
`plan-to-implementation-procedure` runs the check once per procedure, and the archive keeps growing.

## Implementation Intent
Add a scoped discovery used only with `--file`; leave the finding functions unchanged.

## Requirements
- `REQ-001`: `--file` loads the named documents and only the reference documents their categories need.
- `REQ-002`: The findings, their order, and the exit code for the named files equal those of a full scan.
- `REQ-003`: The run without `--file` is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_workitem_traceability.py` | Modify `main` to build a scoped document list when `--file` is given. | Discovery precedes filtering. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `tools/check_workitem_traceability.py` `discover_documents`, `main`, `collect_findings` (checked in Step 3) | `tests/tools/test_check_workitem_traceability.py` | Verified |
| `tests/tools/test_check_workitem_traceability.py` | Modify by adding scoped-discovery tests. | Equality with the full scan needs a regression test. | REQ-001, REQ-002; AC-1 | `tests/tools/test_check_workitem_traceability.py` `--file` tests (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-174400_wfeff001_traceability-file-scope.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-002`): For a fixture with a missing-source-file finding, a clean procedure, an active Issue, and an active Plan, `--file` output equals the full scan filtered to that file.
- `AC-2` (`REQ-001`): `--file` on a procedure under `implementations/done` takes under 3 s on the same host.
- `AC-3` (`REQ-003`): The run without `--file` prints the same findings before and after.

## Tests
- `REQ-002`: one scoped/full comparison per branch: procedure, active Issue, active Plan, done document, path outside the three directories.
- `REQ-001`: a spy asserts that a procedure check reads one document.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Timings are from this host on 2026-12-23 and serve as comparison values, not limits for other hosts.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_workitem_traceability.py` | Modify | Low | 3 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_workitem_traceability.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |

## Design
A procedure needs only itself (`missing-source-file`, `target-file-mismatch`, parse error). An active Issue also needs `plans/` and `plans/done/` for `no-plan-yet`; an active Plan needs `implementations/` and `implementations/done/` for `no-procedure-yet`; `stale-target-heuristic` reads only Issue documents. No check needs sibling procedures. Keep the `_WORK_ITEM_DIRS` then file-name order so the output order is unchanged.

## Implementation steps
1. **Phase 1: Add the scoped discovery and use it for `--file`**
   - [ ] Add the scoped discovery and use it for `--file` (REQ-001, REQ-002, REQ-003; `tools/check_workitem_traceability.py`)
2. **Phase 2: Add the equality and scope tests**
   - [ ] Add the equality and scope tests (REQ-001, REQ-002; `tests/tools/test_check_workitem_traceability.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/check_workitem_traceability.py` | Unit | `uv run pytest tests/tools/test_check_workitem_traceability.py -q` | pass | 51 tests passed |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: A category added later reads another document kind and the scoped run misses it. → **Mitigation**: the equality tests cover every category; likelihood low.
- **Risk**: Active Plan or Issue checks stay slower than a procedure check. → **Mitigation**: they read only the one directory pair they need.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the scoped discovery and use it for `--file` | Completed | — | 20261223-190306 |  |
| 2 | Add the equality and scope tests | Completed | — | 20261223-190306 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-185611_01_tools_check_workitem_traceability.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-174400_wfeff001_traceability-file-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-182646
- **Evidence revision**: a76b9a9883723d84d634c8e42a3e492f8d0a9ada
- **Related target files**: `tools/check_workitem_traceability.py`, `tests/tools/test_check_workitem_traceability.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/check_workitem_traceability.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_check_workitem_traceability.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tools/check_workitem_traceability.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_check_workitem_traceability.py` | Explicit in issue |
| REQ-003 | Required Changes | `tools/check_workitem_traceability.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_check_workitem_traceability.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/tools/test_check_workitem_traceability.py` | 2 | AC-1 | `tests/tools/test_check_workitem_traceability.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/tools/test_check_workitem_traceability.py` | 2 | AC-1 | `tests/tools/test_check_workitem_traceability.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-185611 -->
