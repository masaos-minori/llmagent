## Goal
The baseline no longer lists the three fixed modules (REQ-003).

## Scope
**Release unit**: docstrings and baseline
- In scope: `tools/check_docstrings_baseline.txt`.
- Out of scope: Other baseline rows.

## Assumptions
- srvref004 is implemented, so `__init__.py` already has the lazy alias; only its docstring changes here.
- A new description has no second em-dash, which the checker would report as `empty description`.

## Design decisions
- Drop the layout and endpoint blocks and keep a one-line description per module, so no list can drift again.

## Alternatives considered
N/A: correcting the lists was rejected because `ls` and the route decorators already state them.

## Implementation
### Target file
`tools/check_docstrings_baseline.txt`

### Procedure
Remove the rows `mcp_servers/github/__init__.py`, `mcp_servers/github/github_server.py`, and `mcp_servers/github/github_tools.py` (each `empty description`).

### Method
Edit the file.

### Details
Remove exactly those three lines; other rows (including `github_models.py`) stay. Use the checker, not a hand count, to confirm: a stale row fails it.

## Compatibility considerations
Tool data file only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py`: no new violation.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-4`: `tools/check_docstrings.py` passes with the rows removed.

## Out of Scope
- Other baseline rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-160141 | 20261223-160141 | Implemented; checker passes |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-160141 | 20261223-160141 | Implemented; checker passes |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-004350_srvref005_github-stale-docstrings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021250_srvref005_github-stale-docstrings.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-160004
- **Related target files**: `tools/check_docstrings_baseline.txt`
