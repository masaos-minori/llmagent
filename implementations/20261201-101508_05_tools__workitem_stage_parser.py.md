## Goal
Delete the `list` and `show` subparsers from `tools/_workitem_stage_parser.py` so the CLI no longer accepts the removed commands (`REQ-003`: the parser no longer defines `list` and `show`).

## Scope
**Release unit**: stage-read-removal

- In scope: the `list` subparser (`--kind`, `--status`, `--plan`, `--order`) and the `show` subparser (`kind`, `path`) at the end of `build_parser`.
- Out of scope: every other subparser and `_valid_status_type`.

## Assumptions
- `_valid_status_type` stays because the `set-status` row-update arguments also use it (checked in Step 3a: it is referenced in the shared row-update helper, not only in the `list` subparser).
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Remove the two blocks and their `# list:` and `# show:` comments; keep `return parser`.

## Alternatives considered
N/A: removal specified by the Plan.

## Implementation
### Target file
`tools/_workitem_stage_parser.py`

### Procedure
1. Delete the `# list: list workitems by status/kind` block (the `subparsers.add_parser("list", ...)` call and its four `add_argument` calls).
2. Delete the `# show: display Execution Status table` block (the `subparsers.add_parser("show", ...)` call and its two `add_argument` calls).

### Method
- After the edit `build_parser()` knows the close, set-status, set-step-status, detect-stale, and detect-unexecuted-archive subcommands only.

### Details
- Run `uv run ruff check tools/_workitem_stage_parser.py --fix` to drop any import the removed blocks alone used.

## Compatibility considerations
`list` and `show` are removed on purpose; argparse then reports an invalid choice and exits 2.

## Security considerations
N/A: code removal.

## Rollback considerations
Revert the commit, together with seq 04, 06, 07, and 08 (the same unit).

## Validation plan
- `uv run ruff format tools/_workitem_stage_parser.py`, `uv run ruff check tools/_workitem_stage_parser.py`, `uv run mypy tools/_workitem_stage_parser.py`, `uv run bandit tools/_workitem_stage_parser.py`.
- `uv run python tools/manage_workitem_stage.py --help` lists no `list` or `show`.
- `uv run pytest tests/tools -q` (after seq 07 and seq 08).

## Completion criteria
- Neither subparser is defined and `--help` does not list them.
- ruff, mypy, and bandit are clean; `_valid_status_type` is still used by `set-status`.

## Out of Scope
- The command functions (seq 04) and any other subparser.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Run the remaining stage-tool tests unchanged per Validation plan (after seq 07 and seq 08) | Pending | — | — | No test edit in this procedure |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-003` (the parser no longer defines the removed commands)
- **Source issue**: issues/20261201-090710_wkitem003_retire-stage-list-show.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-100952_wkitem003_retire-stage-list-show.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-101508
- **Related target files**: `tools/_workitem_stage_parser.py`
