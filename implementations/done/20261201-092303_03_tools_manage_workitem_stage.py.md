## Goal
Make `tools/manage_workitem_stage.py` import the phase-order helpers from the shared module and delete its local copies, with `list --plan --order` output unchanged (`REQ-001`: one shared helper, stage tool keeps its output; `REQ-006`: existing behavior and tests unchanged).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the phase-order block of `tools/manage_workitem_stage.py` (`_PHASE_LINE_RE`, `_NO_PHASE`, `_plan_phase_map`, `_phase_of_targets`, `_normalize_plan_path`, `_resolve_plan_file`, `_procedure_is_gated`, `_source_plan_path`) and the body of `cmd_list_order`.
- Out of scope: `cmd_list`, `cmd_show`, the close and status commands, and removing any command (the sibling retirement issue).

## Assumptions
- The helpers named in Scope are referenced only inside `tools/manage_workitem_stage.py`: `scan_change_consumers.py --seed _plan_phase_map` found two candidates, both in that file, and the import candidates in tests import other public names (Plan Design, checked in Step 3 of the Plan cycle).
- `_source_plan_path` is also used by `cmd_list` to build the release-unit group key, so that use switches to `source_plan_path` from the new module in the same change.
- `_get_workitem_files` and `_get_status_from_file` stay in this file: `cmd_detect_stale` and `cmd_list` use them.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Replace each private helper by an import of its public counterpart from `tools/_workitem_plan_order.py`; do not leave aliases for the old private names.
- `cmd_list_order` keeps its directory scan and printing; only the sorting and phase logic move behind `order_procedures`.

## Alternatives considered
N/A: a mechanical move specified by the Plan; keeping local copies would duplicate the logic the viewer now uses.

## Implementation
### Target file
`tools/manage_workitem_stage.py`

### Procedure
1. Add the import of the helpers from `tools._workitem_plan_order`.
2. Delete the eight private names listed in Scope.
3. Rewrite `cmd_list_order` to read the Plan through `resolve_plan_file`, read the procedure files from `implementations/`, call `order_procedures`, and print with the same lines, markers, and stderr warning as now.
4. Update the `cmd_list` release-unit grouping to call `source_plan_path`.
5. Remove imports left unused (`related_target_files`, `source_plan` if no other use remains).

### Method
- Keep the output text byte-identical: `Plan: {arg}`, `  Phase N` or `  Phase (unmatched)`, `    {path} [{status}]` with ` [gated]` appended, `No procedures found for plan {arg}`, and the stderr line `WARNING: no Plan step cites {path}`.
- Keep the exit codes: 1 when the Plan is not found, 0 otherwise.
- Pass the current directory as the root so the lookup is unchanged.

### Details
- After the edit run `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`; the file is baselined above the gate and must not grow.

## Compatibility considerations
No caller outside this file used the removed private names. The stage tool's CLI, output, and exit codes do not change. `tools/close_procedures_batch.py`, `tools/complete_doc_procedure.py`, and `tools/compute_plan_dependency_order.py` import other public names of this module and are unaffected.

## Security considerations
N/A: no new input, network, or subprocess use.

## Rollback considerations
N/A: revert the commit; the new module stays unused.

## Validation plan
- `uv run pytest tests/tools/test_manage_workitem_stage.py tests/tools/test_manage_workitem_stage_new.py tests/tools/test_close_procedures_batch.py tests/tools/test_workitem_status_update.py -v` passes unchanged.
- Before and after the edit, save the output of `uv run python tools/manage_workitem_stage.py list --plan plans/20261201-091248_wkitem002_workitem-viewer-filters.md --order` and compare byte for byte.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy tools/manage_workitem_stage.py`, `uv run bandit tools/manage_workitem_stage.py`.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.

## Completion criteria
- No local copy of the eight names remains in `tools/manage_workitem_stage.py`, and a search for them in `tools/` and `tests/` finds none outside the new module and its tests.
- The existing tests pass unchanged and the live-Plan output comparison is identical.
- Lint, type, security, and module size checks pass.

## Out of Scope
- Removing or changing `list` or `show`; changing any other subcommand.
- Editing tests of the stage tool.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-094004 | 20261201-094047 | Files: tools/manage_workitem_stage.py Stale check clean; 8 private names removed, helpers imported |
| 2 | Run the existing stage-tool tests unchanged and the before/after output comparison per Validation plan | Completed | 20261201-094047 | 20261201-094047 | No test edit: the existing tests are the check No test edit; 198 existing stage-tool, batch-close, status-update and helper tests pass; live-Plan output identical to HEAD version (stdout and stderr) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-094047 | 20261201-095156 | ruff, mypy, bandit, module size (28672 B -> 26018 B) pass; awaiting end-of-batch full suite End-of-batch full suite 17098 passed, 4 skipped (-n logical, repo_scan deselected); diff-cover: no lines with coverage information (no scripts/ change), N/A |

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
- **Requirement ID**: `REQ-001` (shared helper, output unchanged), `REQ-006` (existing behavior unchanged)
- **Source issue**: issues/20261201-090709_wkitem002_workitem-viewer-filters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-091248_wkitem002_workitem-viewer-filters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-092303
- **Related target files**: `tools/manage_workitem_stage.py`
