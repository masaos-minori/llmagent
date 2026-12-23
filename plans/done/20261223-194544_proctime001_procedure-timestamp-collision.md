## Goal
- A procedure pass is judged only on its own Plan's documents, and two Plans never record the same pass timestamp.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Issue and Plan filename timestamps, the procedure template, renaming existing documents.
- **Dependencies**: N/A: none.

## Background
The generators record one `YYYYMMDD-HHMMSS` pass timestamp per Plan and use it as the filename prefix of its documents.

## Problem
Two Plans generated within one second share a prefix, and each acceptance check then reports the other's documents as `target is not a Plan row`.

## Reason for Change
A scripted run over several Plans hits this every time and needs a manual rename.

## Implementation Intent
Make ownership explicit through the `Source plan` field and stop allocating a prefix another Plan holds.

## Requirements
- `REQ-001`: The documents judged for a pass are those whose `Source plan` names the Plan; `plans/` and `plans/done/` of one file name are the same Plan.
- `REQ-002`: A newly recorded pass timestamp is not one that another Plan's marker or procedure document uses.
- `REQ-003`: A Plan that already has a marker keeps it, and existing documents stay valid.
- `REQ-004`: The tool inventory states the rule.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_workitem_pass_timestamp.py` | Create the helper that lists the timestamps other Plans hold and picks the next free one. | `tools/generate_workitem.py` is 31767 B of a 32768 B limit. | REQ-002; AC-1 | `tools/generate_workitem.py` `find_or_record_pass_timestamp`; `tools/check_module_size.py` limit (checked in Step 2) | `tests/tools/test_generate_workitem.py` | Verified |
| `tools/generate_workitem.py` | Modify `find_or_record_pass_timestamp` to take the free value from the helper. | It records the clock value unchecked. | REQ-002, REQ-003; AC-1, AC-3 | `tools/generate_workitem.py` `find_or_record_pass_timestamp`, callers in `generate_repeated_procedures.py` and `generate_procedures_from_spec.py` (checked in Step 2) | `tests/tools/test_generate_workitem.py` | Verified |
| `tools/append_plan_work_items.py` | Modify `parse_generated_docs` to keep only documents of the given Plan. | It globs on the prefix alone. | REQ-001; AC-2 | `tools/append_plan_work_items.py` `parse_generated_docs`, `main` (checked in Step 2) | `tests/tools/test_append_plan_work_items.py` | Verified |
| `tests/tools/test_generate_workitem.py` | Modify by adding the fixed-clock two-Plan test. | No test generates two Plans in one second. | REQ-002, REQ-003; AC-1, AC-3 | `tests/tools/test_generate_workitem.py` pass-timestamp tests (checked in Step 2) | itself | Verified |
| `tests/tools/test_append_plan_work_items.py` | Modify by adding the shared-prefix test. | No test mixes two Plans under one prefix. | REQ-001; AC-2 | `tests/tools/test_append_plan_work_items.py` (checked in Step 2) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the rows of `generate_workitem.py` and `append_plan_work_items.py`. | The rows describe prefix-only selection. | REQ-004; AC-4 | `tools/TOOL_DESCRIPTIONS.md` rows of both tools (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-193209_proctime001_procedure-timestamp-collision.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-002`): With a fixed clock, generating procedures for two Plans yields two different prefixes and both acceptance checks pass.
- `AC-2` (`REQ-001`): Two Plans' documents under one prefix produce no finding about the other Plan.
- `AC-3` (`REQ-003`): A rerun for one Plan keeps its recorded timestamp.
- `AC-4` (`REQ-004`): `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`: documents of two Plans with one prefix, one of them under `plans/done/`.
- `REQ-002`, `REQ-003`: two Plans with the same generated timestamp; second call returns the recorded marker.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp001 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp011 (`tests/tools/test_generate_workitem.py`, `tools/TOOL_DESCRIPTIONS.md`, `tools/generate_workitem.py`): sequencing: it comes after this Plan.
- Shared with Plan wfimp012 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp013 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_workitem_pass_timestamp.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tools/generate_workitem.py` | Modify | Medium | 4 | High (100% single author) | not applicable (not rsynced) |
| `tools/append_plan_work_items.py` | Modify | Low | 8 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_generate_workitem.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_append_plan_work_items.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 145 | High (100% single author) | not applicable (not rsynced) |

## Design
Allocation: collect the marker values of `plans/*.md` and `plans/done/*.md` and the filename prefixes under `implementations/` and `implementations/done/`; while the candidate is taken by another Plan, add one second. The value stays a valid timestamp and the filename format is unchanged. Selection: compare the basename of each document's `Source plan` with the Plan's basename. `finalize_procedures.py` needs no change: it passes prefixes of documents it already filtered to the Plan. Its `find_procedures` selects procedures by the base name of `Source plan` (checked in Step 2).

## Implementation steps
1. **Phase 1: Add the helper, use it in the allocator, and add its tests**
   - [ ] Add the helper, use it in the allocator, and add its tests (REQ-002, REQ-003; `tools/_workitem_pass_timestamp.py`, `tools/generate_workitem.py`, `tests/tools/test_generate_workitem.py`)
2. **Phase 2: Filter documents by Source plan and add the test**
   - [ ] Filter documents by Source plan and add the test (REQ-001; `tools/append_plan_work_items.py`, `tests/tools/test_append_plan_work_items.py`)
3. **Phase 3: Update the inventory rows**
   - [ ] Update the inventory rows (REQ-004; `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/_workitem_pass_timestamp.py` | Unit | `uv run pytest tests/tools/test_generate_workitem.py tests/tools/test_append_plan_work_items.py tests/tools/test_finalize_procedures.py -q` | pass | 5 passed (`test_append_plan_work_items.py`), 58 passed (`test_generate_workitem.py`) |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: Two processes allocate at the same moment and both see the value as free. → **Mitigation**: out of scope for a single-user checkout; the Source plan filter still keeps each acceptance check correct.
- **Risk**: A document without a `Source plan` line is silently dropped. → **Mitigation**: report it as a finding instead of skipping it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helper, use it in the allocator, and add its tests | Completed | — | 20261223-212326 |  |
| 2 | Filter documents by Source plan and add the test | Completed | — | 20261223-212326 |  |
| 3 | Update the inventory rows | Completed | — | 20261223-212326 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-212106_01_tools__workitem_pass_timestamp.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-212106_02_tools_generate_workitem.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-212106_03_tools_append_plan_work_items.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-212106_04_tests_tools_test_generate_workitem.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-212106_05_tests_tools_test_append_plan_work_items.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-212106_06_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-193209_proctime001_procedure-timestamp-collision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194544
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `tools/_workitem_pass_timestamp.py`, `tools/generate_workitem.py`, `tools/append_plan_work_items.py`, `tests/tools/test_generate_workitem.py`, `tests/tools/test_append_plan_work_items.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes | `tools/_workitem_pass_timestamp.py` | 1 | AC-1 | `tests/tools/test_generate_workitem.py` | Explicit in issue |
| REQ-002 | Required Changes | `tools/generate_workitem.py` | 1 | AC-1, AC-3 | `tests/tools/test_generate_workitem.py` | Explicit in issue |
| REQ-003 | Constraints | `tools/generate_workitem.py` | 1 | AC-1, AC-3 | `tests/tools/test_generate_workitem.py` | Explicit in issue |
| REQ-001 | Required Changes | `tools/append_plan_work_items.py` | 2 | AC-2 | `tests/tools/test_append_plan_work_items.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/tools/test_generate_workitem.py` | 1 | AC-1, AC-3 | `tests/tools/test_generate_workitem.py` | Explicit in issue |
| REQ-003 | Constraints | `tests/tools/test_generate_workitem.py` | 1 | AC-1, AC-3 | `tests/tools/test_generate_workitem.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/tools/test_append_plan_work_items.py` | 2 | AC-2 | `tests/tools/test_append_plan_work_items.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-4 | tool description sync check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-212106 -->
