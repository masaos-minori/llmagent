## Goal
Delete the `list` and `show` subcommands from `tools/manage_workitem_stage.py` with the helpers and imports only they use, leaving the transition commands unchanged (`REQ-003`: the read commands are gone, no wrapper, names other modules import stay; `REQ-006`: the remaining commands' behavior and exit codes do not change).

## Scope
**Release unit**: stage-read-removal

- In scope: `cmd_list_order`, `cmd_list`, `cmd_show`, the `list` and `show` branches of `main`, the `list` and `show` lines of the module docstring (subcommand list and usage examples), and the imports left unused.
- Out of scope: every other command, `_get_workitem_files`, `_get_status_from_file`, and any file other than this one.
- The stage tool's tests of the removed commands fail until the seq 07 and seq 08 procedures remove them (same unit).

## Assumptions
- Names that stay because other code uses them: `MoveResult` and `move_to_done` (`tools/close_procedures_batch.py`, `tools/complete_doc_procedure.py`), `parse_execution_status_rows` (`tools/close_procedures_batch.py`, `tools/compute_plan_dependency_order.py`), `EXECUTION_STATUS_HEADING` (used by `cmd_close_implementation`), `build_parser`, the remaining `cmd_*`, and `_get_workitem_files` and `_get_status_from_file` (used by `cmd_detect_stale`) (checked in Step 3a with `scan_change_consumers.py`).
- The imports that only the removed code uses are those from `tools._workitem_plan_order` (all six names), `release_unit` from `tools._workitem_fields`, and `build_data_row_line`, `build_table_header_line`, `build_table_separator_line`, and `parse_execution_status_table` from `tools._workitem_status_table`; `ruff check --fix` confirms which are unused, and `status_summary` and `freeze_status` stay.
- The file is 26018 B now and about 22174 B without the three functions, so it drops under the 24576 B gate (Plan UNK-02); the baseline entry is handled by seq 06.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Delete the code outright; no wrapper, alias, or deprecation message. A removed subcommand fails with the argparse usage error (exit 2).
- `tools/_workitem_plan_order.py` is not edited here; it stays as the viewer's helper module (seq 09 updates its docstring).

## Alternatives considered
N/A: removal specified by the Plan; a deprecation wrapper is excluded by the Issue.

## Implementation
### Target file
`tools/manage_workitem_stage.py`

### Procedure
1. Delete `cmd_list_order`, `cmd_list`, and `cmd_show`, which are contiguous after `cmd_detect_stale`.
2. Delete the `elif args.subcommand == "list"` and `"show"` branches of `main`.
3. Delete the `list` and `show` entries of the Subcommands list in the module docstring and the three `list` and `show` usage example lines.
4. Run `uv run ruff check tools/manage_workitem_stage.py --fix` and confirm it removes only the imports named under Assumptions; fix any leftover by hand.

### Method
- Keep `cmd_detect_stale`, `_get_workitem_files`, `_get_status_from_file`, and `main` otherwise intact.
- After the edit `uv run python tools/manage_workitem_stage.py list` and `... show plan x.md` exit 2 with the argparse usage error, and `--help` does not list them.

### Details
- Search `tools/` and `tests/` for each deleted name with `rg` and confirm no remaining reference except the two stage test modules that seq 07 and seq 08 edit.

## Compatibility considerations
The `list` and `show` subcommands are removed on purpose (no alias). No other module imported them; the three tools that import from this module use only names that stay. Removing the commands changes the CLI contract for any external caller (Plan assumption: none).

## Security considerations
N/A: code removal; no new input, network, or subprocess use.

## Rollback considerations
Revert the commit, together with seq 05 to seq 08 (the same unit).

## Validation plan
- `uv run ruff format tools/manage_workitem_stage.py`, `uv run ruff check tools/manage_workitem_stage.py --fix`, `uv run mypy tools/manage_workitem_stage.py`, `uv run bandit tools/manage_workitem_stage.py`.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` (after seq 06).
- `uv run pytest tests/tools -q` (after seq 07 and seq 08).
- `uv run python tools/manage_workitem_stage.py list` exits 2; `--help` has no `list` or `show`.

## Completion criteria
- None of the deleted functions or branches remains, and no remaining module imports a removed symbol.
- `list` and `show` exit 2; the remaining subcommands' tests pass unchanged.
- ruff, mypy, and bandit are clean for the file.

## Out of Scope
- The parser (seq 05), the baseline (seq 06), tests (seq 07, 08), documentation (seq 10).
- Changing `close-*`, `set-status`, `set-step-status`, `detect-stale`, or `detect-unexecuted-archive`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-112643 | 20261201-112643 | Files: tools/manage_workitem_stage.py list_order, list, show, dispatch, docstring lines and 11 unused imports removed; 28672 B -> 21198 B |
| 2 | Run the remaining stage-tool tests unchanged per Validation plan (after seq 07 and seq 08) | Completed | 20261201-112643 | 20261201-112643 | No test edit in this procedure No test edit here; remaining stage-tool tests pass (281 passed over 5 modules) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-112643 | 20261201-112643 | ruff, mypy, bandit pass; list and show exit 2. End-of-batch full suite (Unit B and seq 09, 10 together): 17077 passed (19 fewer than before = the removed tests), 4 skipped, 2 failed (tests/mcp_servers/git test_check_repo_path_equivalence, tests/eventbus test_health_ok 503); both directories pass whole in isolation (661 passed), none import a file this change edited; classified unrelated load-dependent failures (run 724 s), recorded and continued; diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-003` (read commands removed), `REQ-006` (remaining commands unchanged)
- **Source issue**: issues/20261201-090710_wkitem003_retire-stage-list-show.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-100952_wkitem003_retire-stage-list-show.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-101508
- **Related target files**: `tools/manage_workitem_stage.py`
