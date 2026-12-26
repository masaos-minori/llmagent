## Goal
- Make `tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py` mypy-clean with type-only edits so the four `tests/mcp_servers` sub-directories can move from the measured backlog into the mypy gate.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria (`REQ-001`, `REQ-002`, `REQ-005`) define done; this document only operationalizes the Plan's Phase 1 item for this file.
- Type-only constraint: no behavior change; fixes use annotations, narrowing, or `cast`.

## Design decisions
- Fix each error at its use site. Remove the malformed `type: ignore` comment after fixing its underlying `no-any-return` type (`rules/coding.md` Suppression governance).

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py`
### Procedure
- Run `uv run mypy --no-namespace-packages tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py`, remove the malformed suppression after fixing its underlying type, then fix the remaining error, and re-run the file until mypy reports no error.
### Method
- Type-only edits: annotations, narrowing, casts; no assertion or runtime-behavior change.
### Details
- - The four `tests/mcp_servers` sub-directories reported 207 errors across the 39 Plan test files at cycle time (`mdq` 166, `rag_pipeline` 21, `web_search` 16, `shell` 4; mypy run 2026-12-25, up from 138 at plan time).

## Alternatives considered
N/A: the type-only fix shape is fixed by the source Plan's frozen Requirement text.

## Compatibility considerations
N/A: test-only type edits; pytest behavior unchanged.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py`: no error.
- `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py -q`: same pass count as before the change.

## Completion criteria
- The file is mypy-clean with no unused or malformed suppression comments and its pytest results are unchanged.

## Out of Scope
- The gate-place and scope-quoting edits (the Plan's gate-extension rows); changes to other test directories; production typing changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-091554 | 20261226-091554 |  |
| 2 | Verify pinned test behavior unchanged (Validation plan) | Completed | 20261226-091554 | 20261226-091554 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-091554 | 20261226-091554 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 85 warnings in 353.60s (0:05:53) (no new tests in this batch); tests/mcp_servers mdq, web_search, rag_pipeline and shell pytest 1862 passed, equal to the HEAD worktree baseline 1862 passed (type-only edits); the four sub-directories mypy 207 -> 0 errors across the 39 test files; primary mypy Success (1021 files, the four sub-directories now in the gate scope); drift, skill-size, taxonomy and docs gates Pass; mutation proof: reverting the file to its pre-fix state reports 1 mypy errors in its sub-directory; the applied fix (bogus literal-required type: ignore removed so warn_unused_ignores stays satisfied) leaves 0 errors |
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005` (source Plan)
- **Source issue**: issues/20261225-203646_tmmcp001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-214738_tmmcp001_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-000344
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_removed_config_keys_rejected.py`
