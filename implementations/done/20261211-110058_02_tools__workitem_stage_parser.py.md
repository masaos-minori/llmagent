## Goal
Let `close-plan` accept `--force` and `--reason` (`REQ-001`: the override of the new gate).

## Scope
**Release unit**: close-plan-gate

## Assumptions
- `close-issue` already defines the same two flags (lines 109-114); `close-plan` uses the same shape and help text, with the override described as for unrecorded procedures.
- `_add_commit_mode_args(plan_parser)` stays as is.

## Design decisions
- Add the flags directly to `plan_parser`; no mutually exclusive group (the `close-implementation` group exists for `--superseded`, which `close-plan` lacks).
- Size 7365 bytes; the change adds about ten lines.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/_workitem_stage_parser.py`

### Procedure
1. In the `close-plan` block (after `plan_parser.add_argument("plan_path", ...)`), add `--force` (`store_true`, help: override the unrecorded-procedures block, requires `--reason`) and `--reason`.
2. Leave `_add_commit_mode_args(plan_parser)` after them.

### Method
- Copy the `issue_parser` pair of arguments and adjust the help strings.

### Details
- No new symbols. The attribute names `force` and `reason` are read by `cmd_close_plan` (seq 04).

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_manage_workitem_stage.py -q -k close_plan` (after seq 04); `uv run ruff format` and `uv run ruff check`, `uv run mypy tools/_workitem_stage_parser.py`, `uv run bandit tools/_workitem_stage_parser.py`.

## Completion criteria
- `build_parser().parse_args(["close-plan", "p.md", "--force", "--reason", "x"])` yields `force` true and `reason` `x`; existing parser tests pass (`REQ-001`).

## Out of Scope
- Any change to the other subparsers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `--force` and `--reason` to the `close-plan` subparser | Completed | 20261211-113801 | 20261211-113801 | Files: tools/_workitem_stage_parser.py Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 2 | Run the stage tests | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 3 | Run ruff, mypy, and bandit on the file | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261211-104218_toolwf001_close-plan-work-items.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105248_toolwf001_close-plan-work-items.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-110058
- **Related target files**: `tools/_workitem_stage_parser.py`
