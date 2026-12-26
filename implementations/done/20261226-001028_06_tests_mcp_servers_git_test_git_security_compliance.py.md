## Goal
- Make `tests/mcp_servers/git/test_git_security_compliance.py` mypy-clean with type-only edits so the remaining `tests/mcp_servers` slice can move from the measured backlog into the mypy gate.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria (`REQ-001`, `REQ-002`, `REQ-005`) define done; this document only operationalizes the Plan's Phase 1 item for this file.
- Type-only constraint: no behavior change; fixes use annotations, narrowing, or `cast`.

## Design decisions
- Fix each error at its use site; delete the file's malformed `type: ignore` comments after fixing the underlying type, keeping a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed (`rules/coding.md` Suppression governance).

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_compliance.py`
### Procedure
- Run `uv run mypy --no-namespace-packages tests/mcp_servers/git/test_git_security_compliance.py`, fix each reported error in place, delete the malformed `type: ignore` comments, and re-run the file until mypy reports no error.
### Method
- Type-only edits: annotations, narrowing, casts; no assertion or runtime-behavior change.
### Details
- the remaining `tests/mcp_servers` slice reported 27 errors across the five Plan test files at cycle time, including 6 `Invalid "type: ignore" comment` syntax errors (mypy run, 2026-12-25).

## Alternatives considered
N/A: the type-only fix shape is fixed by the source Plan's frozen Requirement text.

## Compatibility considerations
N/A: test-only type edits; pytest behavior unchanged.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/mcp_servers/git/test_git_security_compliance.py`: no error.
- `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q`: same pass count as before the change.

## Completion criteria
- The file is mypy-clean with no malformed suppression comments and its pytest results are unchanged.

## Out of Scope
- The gate-place and scope-quoting edits (the Plan's gate-extension rows); changes to other test directories; production typing changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-110928 | 20261226-110928 |  |
| 2 | Verify pinned test behavior unchanged (Validation plan) | Completed | 20261226-110928 | 20261226-110928 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-110928 | 20261226-110928 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1198.53s (0:19:58) (no new tests in this batch); tests/mcp_servers pytest 5126 collected with 5120 passed and 6 skipped, equal to the HEAD baseline 5120 passed 6 skipped (type-only edits plus the package marker); tests/mcp_servers mypy 205 -> 0 errors across the 33 error-reporting test files; primary mypy Success (1144 files, tests/mcp_servers now a single gate entry); drift, skill-size, suppression and docs gates Pass; mutation proof: reverting the file to its pre-fix state reports 13 mypy errors in its sub-directory; the applied fix (setattr replaces the eight _open_repo method assignments, the detached config is checked before its write, three details_json reads cast and the module counter restore goes through setattr) leaves 0 errors |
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3`
- **Source issue**: issues/20261225-203646_tmmcp003_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-220946_tmmcp003_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001028
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
