## Goal
Update `tools/TOOL_DESCRIPTIONS.md` so it no longer documents the stage tool's `list` and `show`, and its `_workitem_plan_order.py` row names the viewer as the user (`REQ-005`: tool documentation matches `tools/`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `list` bullet (including `list --plan <plan path> --order`) and the `show` bullet under "Status updates and queries" of the `manage_workitem_stage.py` subcommand reference, and the `_workitem_plan_order.py` `Shared base` row.
- Runs after seq 04 and seq 09, so the text describes the code as it is.

## Assumptions
- The index row of `manage_workitem_stage.py` ("See the subcommand reference below") needs no change; the `_workitem_fields.py` row's "Used by" list stays correct because the stage tool still reads Freeze status and release-unit fields elsewhere (checked in Step 3a).
- Locate each place by tool name or bullet text, not by line number: the Frozen Plans adrr011 and adrr012 also edit other rows of this file (overlap judged compatible in the Plan).

## Design decisions
- Describe behavior and contracts only (`skills/DESIGN.md` Avoid implementation-reference duplication).

## Alternatives considered
N/A: documentation rows required by the sync checker.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Delete the `list` bullet and the `show` bullet of the subcommand reference; keep `detect-stale` and the bullets above it.
2. In the `_workitem_plan_order.py` row replace the statement that it is shared by `manage_workitem_stage.py` and `view_workitem.py` by a statement that `view_workitem.py order` uses it, and that each caller keeps its own file discovery.

### Method
- Keep the table column structure of the row unchanged.

### Details
- Run `uv run python tools/check_tool_descriptions_sync.py` afterwards.

## Compatibility considerations
N/A: documentation only; `tools/find_tool.py` reads these rows.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.
- `uv run python tools/find_tool.py manage_workitem_stage` still finds the tool; its subcommand reference has no `list` or `show` bullet.
- `uv run python tools/run_validation_gates.py` over the diff.

## Completion criteria
- No `list` or `show` entry remains for the stage tool, the helper row names the viewer, and the sync check passes.

## Out of Scope
- Any row of another tool, including the `view_workitem.py` rows (already current from wkitem002).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-112643 | 20261201-112643 | Files: tools/TOOL_DESCRIPTIONS.md list and show bullets removed; helper row updated |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261201-112643 | 20261201-112643 | check_tool_descriptions_sync pass; find_tool lists the stage tool. End-of-batch full suite (Unit B and seq 09, 10 together): 17077 passed (19 fewer than before = the removed tests), 4 skipped, 2 failed (tests/mcp_servers/git test_check_repo_path_equivalence, tests/eventbus test_health_ok 503); both directories pass whole in isolation (661 passed), none import a file this change edited; classified unrelated load-dependent failures (run 724 s), recorded and continued; diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-005` (tool documentation matches `tools/`)
- **Source issue**: issues/20261201-090710_wkitem003_retire-stage-list-show.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-100952_wkitem003_retire-stage-list-show.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-101508
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
