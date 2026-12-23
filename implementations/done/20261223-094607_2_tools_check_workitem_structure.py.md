## Goal
- Report a `direct` Plan that breaks the entry condition, in both the single-file and the scan path.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/check_workitem_structure.py` and its companion tests.
- Out of scope: `manage_workitem_stage.py`, the template.

## Assumptions
- `collect_single_file_findings` and `collect_findings` both run the plan-only checks and must stay equal (a test asserts it).
- Record: the user decided on 2026-12-23 to skip the trial (former REQ-005) and to hold the per-file items in an optional `### Direct route details` section; the Plan was amended accordingly. This document was written after the change was applied, so it records what was done and why.

## Design decisions
- Call `find_route_findings` right after `find_plan_citation_findings` in both functions.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`tools/check_workitem_structure.py`

### Procedure
Import `find_route_findings` from `tools._workitem_route` and add one `findings.extend(...)` call in each of the two plan branches.

### Method
Edit anchored on the two `find_plan_citation_findings(doc_path, ROOT_DIR)` calls.

### Details
- Import placed with the other `tools._workitem_*` imports, alphabetical.
- No other behavior changes.

### Companion test files
- `tests/tools/test_check_workitem_structure.py`
  - Procedure: Add `_direct_plan` fixture builder and tests: one valid case, two off-route cases, and one case per broken condition (task path, freeze, row count, blocking Unknown, missing section, missing entry, missing field, unknown route); each asserts the single and scan results are equal.
  - Validation: `uv run pytest tests/tools/test_check_workitem_structure.py`.

## Compatibility considerations
N/A: additive change; a Plan without the route field behaves as before.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_workitem_structure.py`: all pass.
- `uv run mypy tools/check_workitem_structure.py`, `ruff check`, `ruff format --check`.

## Completion criteria
- `AC-1` (`REQ-001`): a broken `direct` Plan yields a `direct-route` finding from `--file` and from the scan; tests pass.

## Out of Scope
- `manage_workitem_stage.py`, the template.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — | Companion tests listed below |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261222-225611_wfflow001_skip-procedure-small-tasks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231318_wfflow001_skip-procedure-small-tasks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094607
- **Related target files**: `tools/check_workitem_structure.py`, `tests/tools/test_check_workitem_structure.py`
