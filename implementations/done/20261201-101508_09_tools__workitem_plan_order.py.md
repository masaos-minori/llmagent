## Goal
Update the docstring of `tools/_workitem_plan_order.py` so it says the module is used by the viewer, now that the stage tool no longer uses it (`REQ-005`: the helper's description matches its users).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the first docstring paragraph of the module.
- Out of scope: any code, signature, or behavior of the module.

## Assumptions
- After the seq 04 procedure, only `tools/view_workitem.py` imports this module (checked in Step 3a: before the removal the stage tool's `cmd_list_order` was the other user).
- The module stays a separate file instead of moving back into the viewer: the viewer is 22774 B and the helpers 4816 B (27590 B together) against the 24576 B gate, so inlining would exceed it.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Rewrite only the sentence that names the stage tool; keep the description of what the functions do.

## Alternatives considered
- Inline the helpers into `tools/view_workitem.py`: rejected, the module size gate would fail.

## Implementation
### Target file
`tools/_workitem_plan_order.py`

### Procedure
1. Replace "Shared by `manage_workitem_stage.py` and `view_workitem.py`." by a sentence stating that `view_workitem.py order` uses it.
2. Adjust the following sentence about callers so that it no longer says "the two tools" (file discovery stays with the caller, the viewer, which resolves paths from `--root`).

### Method
- Keep the description of `resolve_plan_file` and of the ordering rule unchanged.

### Details
- Run the module's tests afterwards: the behavior is untouched.

## Compatibility considerations
N/A: docstring only.

## Security considerations
N/A: docstring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format tools/_workitem_plan_order.py`, `uv run ruff check tools/_workitem_plan_order.py`, `uv run mypy tools/_workitem_plan_order.py`.
- `uv run pytest tests/tools/test_workitem_plan_order.py -q` passes.
- `uv run python tools/check_docstrings.py`.

## Completion criteria
- The docstring names the viewer as the user and no longer names the stage tool; the module's tests pass.

## Out of Scope
- Any change to the helper code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-112643 | 20261201-112643 | Files: tools/_workitem_plan_order.py Docstring now names the viewer as the user |
| 2 | Run the module tests and the docstring checker per Validation plan | Completed | 20261201-112643 | 20261201-112643 | ruff, mypy, check_docstrings pass; 15 module tests pass. End-of-batch full suite (Unit B and seq 09, 10 together): 17077 passed (19 fewer than before = the removed tests), 4 skipped, 2 failed (tests/mcp_servers/git test_check_repo_path_equivalence, tests/eventbus test_health_ok 503); both directories pass whole in isolation (661 passed), none import a file this change edited; classified unrelated load-dependent failures (run 724 s), recorded and continued; diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-005` (helper description matches its users)
- **Source issue**: issues/20261201-090710_wkitem003_retire-stage-list-show.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-100952_wkitem003_retire-stage-list-show.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-101508
- **Related target files**: `tools/_workitem_plan_order.py`
