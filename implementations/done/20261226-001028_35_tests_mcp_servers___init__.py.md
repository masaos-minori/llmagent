## Goal
- Create the empty `tests/mcp_servers/__init__.py` package marker so the remaining `tests/mcp_servers` slice can move from the measured backlog into the mypy gate.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria (`REQ-002`, `REQ-003`) define done; this document only operationalizes the Plan's Phase 2 marker item.
- Marker-only change: an empty file; no test behavior change expected.

## Design decisions
- Fix each error at its use site. Create an empty marker file (no code beyond what a package marker needs) so the parent path replaces the six sub-directory entries without duplicate-module collisions.

## Implementation
### Target file
`tests/mcp_servers/__init__.py` (new)
### Procedure
Create `tests/mcp_servers/__init__.py` as an empty package marker, then run `uv run mypy --no-namespace-packages tests/mcp_servers` and confirm no duplicate-module error is reported.
### Method
- New empty file; no code beyond the package marker.
### Details
- - `tests/mcp_servers/__init__.py` does not exist at cycle time (file listing, 2026-12-26); without it, a single `tests/mcp_servers` mypy run stops on duplicate `conftest` and fixture module names.

## Alternatives considered
N/A: the type-only fix shape is fixed by the source Plan's frozen Requirement text.

## Compatibility considerations
N/A: test-only type edits; pytest behavior unchanged.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/mcp_servers`: no duplicate-module error once the slice's test-file fixes land.
- `uv run pytest tests/mcp_servers -q`: same collection and pass counts as before the change.

## Completion criteria
- The marker exists, the parent-scope mypy run no longer stops on duplicate modules, and pytest collection is unchanged.

## Out of Scope
- The gate-place and scope-quoting edits (the Plan's gate-extension rows); changes to other test directories; production typing changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-110928 | 20261226-110928 |  |
| 2 | Verify pinned test behavior unchanged (Validation plan) | Completed | 20261226-110928 | 20261226-110928 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-110928 | 20261226-110928 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1198.53s (0:19:58) (no new tests in this batch); tests/mcp_servers pytest 5126 collected with 5120 passed and 6 skipped, equal to the HEAD baseline 5120 passed 6 skipped (type-only edits plus the package marker); tests/mcp_servers mypy 205 -> 0 errors across the 33 error-reporting test files; primary mypy Success (1144 files, tests/mcp_servers now a single gate entry); drift, skill-size, suppression and docs gates Pass; package marker proof: a mypy run over tests/eventbus and tests/mcp_servers at HEAD reports Duplicate module named conftest (also at tests/eventbus/conftest.py); with the marker the same scope reports Success and pytest collects the unchanged 5126 tests |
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
- **Requirement ID**: `REQ-002`, `REQ-003` (source Plan)
- **Source issue**: issues/20261225-203646_tmmcp003_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-220946_tmmcp003_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001028
- **Related target files**: `tests/mcp_servers/__init__.py`
