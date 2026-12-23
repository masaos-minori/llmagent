## Goal
- Create the route rules module: read the route fields and check the `direct` entry condition.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/_workitem_route.py`.
- Out of scope: `check_workitem_structure.py` wiring (row 2), `close-plan` (row 3).

## Assumptions
- No other tool reads a route field; `freeze_status` in `tools/_workitem_fields.py` is the single-line field pattern model.
- Imports only `tools._workitem_fields` and `tools._workitem_markdown` (leaf readers), so no import cycle.
- Record: the user decided on 2026-12-23 to skip the trial (former REQ-005) and to hold the per-file items in an optional `### Direct route details` section; the Plan was amended accordingly. This document was written after the change was applied, so it records what was done and why.

## Design decisions
- Private `_` module keeps `check_workitem_structure.py` (18.8 KB) and `manage_workitem_stage.py` (27 KB) below their 32768 B cap.
- Absent route = procedure route, so existing Plans stay valid.

## Alternatives considered
Infer the route from a missing procedure: rejected, not testable before implementation.

## Implementation
### Target file
`tools/_workitem_route.py`

### Procedure
Create the module with `task_path`, `implementation_route`, `is_direct`, `route_problems`, `find_route_findings`.

### Method
New file; `Write` of the whole module.

### Details
- `route_problems(text)` returns one message per broken condition: task path not `A`, not `Frozen`, more than `MAX_DIRECT_ROWS` (3) target rows (read through `target_rows`), a `Blocking? = True` Unknown (the `Unknowns` table), a missing `### Direct route details` section, a path without a bullet, a bullet lacking `location:`, `method:`, or `validation:`, an unknown route value.
- `find_route_findings(doc_path, root)` wraps them as `direct-route` findings.

## Compatibility considerations
N/A: additive change; a Plan without the route field behaves as before.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff check`, `ruff format --check`, `uv run mypy tools/_workitem_route.py`: pass.
- Covered through `tests/tools/test_check_workitem_structure.py` (row 2 companion).

## Completion criteria
- `AC-1` (`REQ-001`): each condition has a finding; a valid Plan and a procedure-route Plan have none.
- Lint and type checks pass.

## Out of Scope
- `check_workitem_structure.py` wiring (row 2), `close-plan` (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Related target files**: `tools/_workitem_route.py`
