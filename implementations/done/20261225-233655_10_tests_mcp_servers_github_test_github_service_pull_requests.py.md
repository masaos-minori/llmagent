## Goal
- Create `tests/mcp_servers/github/test_github_service_pull_requests.py` as a same-named companion test module that directly imports its `scripts/` counterpart (the module named `test_github_service_pull_requests.py` without the `test_` prefix) and pins that module's public boundary, so renames and local behavior changes are caught at the module itself.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan `Implementation steps` phase item that cites this row.
- The `scripts/` counterpart is read-only: a suspected defect is reported as a finding, not fixed.

## Design decisions
- Taxonomy marker: `characterization` by default; `contract` only where the Plan's marker policy finds a requirement source stating the behavior (Plan Phase decision, checked in Plan Step 3).
- Pin each public top-level function/class with its signature and one representative behavior; existing parent tests stay unchanged.

## Alternatives considered
N/A: the companion-module shape is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`tests/mcp_servers/github/test_github_service_pull_requests.py` (new)
### Procedure
- Create the module: import the `scripts/` counterpart, enumerate its public top-level functions and classes, and add one test per construct pinning its signature and a representative behavior, as named by the Plan phase item citing this row.
### Method
- New-file-only change: no edits to `scripts/` modules or to existing test modules.
### Details
- No module with this stem exists under `tests/` today (verified stem scan, Plan Step 2); the counterpart's statements are currently exercised only indirectly through parent tests.

## Compatibility considerations
N/A: test-only addition; no production behavior, contract, or CI gate change.

## Security considerations
N/A: test-only addition; no credential handling or production behavior change.

## Rollback considerations
N/A: delete the new file (revert the commit).

## Validation plan
- `uv run pytest tests/mcp_servers/github/test_github_service_pull_requests.py -q` after creation: collects and passes.
- The domain-suite run named in the citing Plan phase item stays green.
- `uv run python tools/check_test_taxonomy.py` reports no new finding for the module.

## Completion criteria
- The module exists, passes green in its domain suite, and pins the public boundary named by the citing Plan phase item.

## Out of Scope
- Any change to the `scripts/` counterpart or to parent test modules; coverage-measurement changes (owned by the toolcov002 Issue).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-040510 | 20261226-040510 |  |
| 2 | Verify pinned boundary unchanged (Validation plan) | Completed | 20261226-040510 | 20261226-040510 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-040510 | 20261226-040510 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-007` / `AC-1`
- **Source issue**: issues/20261225-194708_testgap001_companion-tests-indirect-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-203132_testgap001_companion-tests-indirect-coverage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-233655
- **Related target files**: `tests/mcp_servers/github/test_github_service_pull_requests.py`
