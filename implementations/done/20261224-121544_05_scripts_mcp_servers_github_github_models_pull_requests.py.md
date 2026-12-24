## Goal
- Modify: declare `__all__` including `IssueInfo and PullRequestInfo`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/mcp_servers/github/github_models_pull_requests.py`.

## Assumptions
- `IssueInfo and PullRequestInfo` attr-defined error (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/mcp_servers/github/github_models_pull_requests.py`
### Procedure
- Modify: declare `__all__` including `IssueInfo and PullRequestInfo`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The 27 `attr-defined` errors are gone and the default mypy run stays clean.
- Design (from the Plan): Add `__all__` to the nine modules, listing every public name the module already provides to other modules plus the re-exported names. `__all__` changes only star imports; no module under `scripts/` star-imports these.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- Strict mypy shows no `attr-defined`; default mypy, ruff, lint-imports, and the full suite pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-125951 | 20261224-125951 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-125951 | 20261224-125951 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-125951 | 20261224-125951 |  |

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
- **Source issue**: issues/20261224-115027_barrel001_declare-reexports-with-all.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-120238_barrel001_declare-reexports-with-all.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-121544
- **Related target files**: `scripts/mcp_servers/github/github_models_pull_requests.py`
