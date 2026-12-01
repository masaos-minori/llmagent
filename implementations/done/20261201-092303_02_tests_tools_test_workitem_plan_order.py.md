## Goal
Add unit tests for the shared Plan phase-order helpers (`REQ-001`: the helper's behavior is pinned; `REQ-007`: new behavior has tests).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test module only, covering the module created by the seq 01 procedure.
- The existing `test_list_order_*` tests of `tests/tools/test_manage_workitem_stage.py` stay unchanged and keep covering the stage tool's output.

## Assumptions
- The helper functions and their signatures are those specified in the seq 01 procedure (`plan_phase_map` (new), `phase_of_targets` (new), `normalize_plan_path`, `resolve_plan_file`, `procedure_is_gated` (new), `source_plan_path`, `order_procedures`, `NO_PHASE`); they are new in seq 01 and exist when this procedure runs.
- Plan and procedure texts are built inline with `tmp_path`, following the style of `_order_plan_text` and `_order_procedure_text` in `tests/tools/test_manage_workitem_stage.py` (those helpers are not imported; they are private to that module).

## Design decisions
- Test the pure functions directly with small strings; use `tmp_path` only for `resolve_plan_file`.
- One test per rule, named for the behavior, so a failure points at one helper.

## Alternatives considered
N/A: a test module for a new helper; no realistic alternative beyond testing it only through the stage tool, which would leave the viewer's use uncovered.

## Implementation
### Target file
`tests/tools/test_workitem_plan_order.py` (new)

### Procedure
1. Create the test module with a docstring naming the module under test.
2. Add the tests listed under Method, each building its input inline.
3. Import the helpers with `from tools import _workitem_plan_order as plan_order`.

### Method
- `plan_phase_map` (new): a Plan with two numbered steps and sub-bullets returns two entries whose text includes the sub-bullets; a Plan without `## Implementation steps` returns an empty list.
- `phase_of_targets` (new): the first citing phase wins when two phases cite the target; a target cited by no phase gives `NO_PHASE`; a path that only contains the target as a substring of a longer path does not match.
- `normalize_plan_path` and `resolve_plan_file`: `plans/done/x.md` and `plans/x.md` normalize to one key; the lookup finds a Plan in `plans/` and in `plans/done/` under a `tmp_path` root, and returns `None` for a missing Plan.
- `procedure_is_gated` (new): true when a row's Notes start with `Gated:`, false otherwise.
- `source_plan_path`: normalizes a `plans/done/` value; returns `None` when the line is absent or `N/A`.
- `order_procedures`: procedures of the Plan sort by phase then `seq`; a procedure of another Plan is excluded; an uncited procedure sorts last with `NO_PHASE`; a file name without a `seq` pattern gets 0.

### Details
- The target-cell format is the `Related target files` line of a procedure (`- **Related target files**: tools/one.py`), as in the stage tool's fixtures.
- Use `pytest.mark.parametrize` only where two cases differ in one value.

## Compatibility considerations
N/A: new test module; no existing test is edited.

## Security considerations
N/A: tests build files under `tmp_path` only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format tests/tools/test_workitem_plan_order.py` and `uv run ruff check tests/tools/test_workitem_plan_order.py`.
- `uv run pytest tests/tools/test_workitem_plan_order.py -v`.
- Confirm each test fails when the corresponding helper behavior is broken (one mutation per helper while writing it, not kept).

## Completion criteria
- Every case under Method has a passing test.
- The module passes ruff and the taxonomy gate `uv run python tools/check_test_taxonomy.py` (add the marker the gate requires for a new test module if it reports one).

## Out of Scope
- Changing `tests/tools/test_manage_workitem_stage.py` or `tests/tools/test_view_workitem.py`.
- Testing the viewer's `order` subcommand (seq 05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-093928 | 20261201-093950 | Files: tests/tools/test_workitem_plan_order.py Stale check clean (sibling-resolved names) |
| 2 | Run the new tests and the test-taxonomy gate per Validation plan | Completed | 20261201-093950 | 20261201-093950 | 15 passed (default order and -p no:randomly); taxonomy gate run |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-093950 | 20261201-095156 | ruff, mypy pass; awaiting end-of-batch full suite End-of-batch full suite 17098 passed, 4 skipped (-n logical, repo_scan deselected); diff-cover: no lines with coverage information (no scripts/ change), N/A |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (helper behavior pinned), `REQ-007` (new behavior has tests)
- **Source issue**: issues/20261201-090709_wkitem002_workitem-viewer-filters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-091248_wkitem002_workitem-viewer-filters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-092303
- **Related target files**: `tests/tools/test_workitem_plan_order.py`
