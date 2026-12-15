## Goal
`REQ-004`: remove the baseline row of the deleted module.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Apply after procedure 02 deletes the module.
- Overlap judgment (Plan Assumptions): compatible with the other Plans.

## Design decisions
- Delete exactly one line; no other row changes.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (fold the test file into `tests/agent/test_startup.py`, keep the module).

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure
Edit one line of `tools/check_docstrings_baseline.txt`.

### Method
Delete the row `agent/startup_prompt_setup.py<TAB>missing separator` (tab-separated, between the `startup_mcp_starter.py` and `startup_reporter.py` rows). Then run `uv run python tools/run_validation_gates.py`; remove any further row for the deleted module that the gate names (Plan UNK-01).

### Details
Keep the file's sort order and trailing newline.

## Compatibility considerations
Data file for a checker; no runtime effect.

## Security considerations
N/A: baseline data file.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py` (the docstring-baseline gate).

## Completion criteria
- No row names `startup_prompt_setup.py`; the gate passes.

## Out of Scope
Changes to other rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the row and run the gate (Method above) | Completed | — | — | REQ-004 the single row agent/startup_prompt_setup.py + tab + missing separator deleted between the startup_mcp_starter.py and startup_reporter.py rows; sort order and trailing newline kept; the gate named no further row, closing Plan UNK-01. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | docstring baseline gate run_validation_gates.py green with the file staged (git add -N for the untracked-file limitation). |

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
- **Requirement ID**: `REQ-004` (baseline row removed)
- **Source issue**: issues/20261214-092815_startuprev009_merge-startup-prompt-setup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174918_startuprev009_merge-startup-prompt-setup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-192011
- **Related target files**: `tools/check_docstrings_baseline.txt`
