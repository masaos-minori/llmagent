## Goal
- List commits not yet deployed, security fixes first.

## Scope
**Release unit**: N/A: not part of a release unit
- In: `tools/list_pending_deploy.py` and its companion test file. Out: every other file.

## Assumptions
- Requirements: REQ-004.

- Plan claims were checked against the repository on 2026-12-26; corrections are recorded in the Plan.
- Overlapping Frozen Plans change different sections of the shared files (compatible); the Plan order is the fix order.

## Design decisions
- Read `commit` and `dirty` from the revision file (default `/opt/llm/DEPLOYED_REV`); list the range to `HEAD` limited to `scripts`, `config`, `deploy`; mark a `Security-Fix` trailer. An absent, unreadable, or unknown revision prints `unknown` and exits 0; a git failure exits 2.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tools/list_pending_deploy.py` (new)
### Procedure
- Create the tool `tools/list_pending_deploy.py` (new).
### Method
- Edit in place, following the surrounding style.
### Details
- Read `commit` and `dirty` from the revision file (default `/opt/llm/DEPLOYED_REV`); list the range to `HEAD` limited to `scripts`, `config`, `deploy`; mark a `Security-Fix` trailer. An absent, unreadable, or unknown revision prints `unknown` and exits 0; a git failure exits 2.

### Companion test files
- `tests/tools/test_list_pending_deploy.py` (new)
  - Procedure: Test marked-first order, path filter, missing file, bad JSON, and unknown commit on a temporary repository.
  - Validation: run `uv run pytest tests/tools/test_list_pending_deploy.py -q`

## Compatibility considerations
N/A: existing Plans and callers stay valid.

## Security considerations
N/A: repository tooling and instructions only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_list_pending_deploy.py -q`

## Completion criteria
- List commits not yet deployed, security fixes first.

## Out of Scope
- Behavior not named by REQ-004.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-124427 | 20261226-124427 | Implemented and verified by the gates and tests of this cycle |
| 2 | Add or update tests per Validation plan | Completed | 20261226-124427 | 20261226-124427 | Implemented and verified by the gates and tests of this cycle |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-124427 | 20261226-124427 | Implemented and verified by the gates and tests of this cycle |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261226-074452_planclose001_close-status-and-deploy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075402_planclose001_close-status-and-deploy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-123710
- **Related target files**: `tools/list_pending_deploy.py`, `tests/tools/test_list_pending_deploy.py`
